#!/usr/bin/env python3
# pylint: disable=missing-class-docstring, missing-function-docstring, missing-module-docstring
"""Delete collection versions from selected Automation Hub repositories.

Flow: list repositories -> multi-select -> optional include/exclude globs
(``namespace.collection``) -> optional version window (since/before dates OR
keep-last N) -> summary -> confirm
-> remove content from each repository.

Removal is **repository-scoped**: each selected repository gets a new
repository version without the matched collection versions (Pulp
``POST <repo>/modify/`` with ``remove_content_units``). Other repositories
that contain the same collection version are not touched. This is different
from the Galaxy v3 ``DELETE .../versions/<ver>/`` endpoint, which removes a
version from *every* repository.

Usage:
    AAP_HOSTNAME=https://aap.example.com AAP_TOKEN=... \\
        ./utils/delete_hub_collections.py

    # Non-interactive selection (still prompts for confirmation)
    ./utils/delete_hub_collections.py -r community -r staging \\
        --include 'community.*' --exclude 'community.general' --since 2026-12-01

    # Only versions synced during November 2026
    ./utils/delete_hub_collections.py -r community --since 2026-11-01 --before 2026-12-01

    # Prune: keep the 3 highest versions of each collection, delete the rest
    ./utils/delete_hub_collections.py -r community --include 'community.*' --keep-last 3

    # Inputs from a config file (see delete_hub_collections.ex.toml)
    ./utils/delete_hub_collections.py --config my_cleanup.toml --dry-run

    # Check host, credentials, Galaxy prefix and repository access only
    ./utils/delete_hub_collections.py --test-connection

Config file (--config): format chosen by extension, parsed with the
    standard library only --
    .toml   tomllib (Python 3.11+); see delete_hub_collections.ex.toml
    .json   json; same keys as the TOML example
    Sets any input below. Precedence: command line > config file > env vars
    > defaults. Secrets (token/password) are not accepted in the file --
    keep them in env vars. When a config file is used, filters that it does
    not set are left empty rather than prompted for (set
    ``prompt_filters = true`` to prompt). Repositories that it does not set
    are still prompted for.

Env vars (same as the config-as-code process, see README.md):
    AAP_HOSTNAME          required  Gateway (or standalone Hub) URL, with or
                                     without scheme (e.g. https://aap.example.com)
    AAP_TOKEN             optional  Bearer token (preferred)
    AAP_USERNAME          optional  Basic auth username, used if no AAP_TOKEN
    AAP_PASSWORD          optional  Basic auth password, used if no AAP_TOKEN
    AAP_VALIDATE_CERTS    optional  "false" to skip TLS verification
                                     (default: true)
    GALAXY_API_PREFIX     optional  Galaxy API path prefix (default: /api/galaxy/)
    TASK_TIMEOUT          optional  Max seconds to wait for each Pulp task
                                     (default: 600)
    POLL_INTERVAL         optional  Seconds between task polls (default: 3)
    PAGE_SIZE             optional  Starting page size for content listing
                                     (default: 100; halved automatically on
                                     gateway timeouts, down to 10)

Version window: pick ONE per run -- a date window (``since`` and/or
``before``) or ``keep_last``. Mixing them is an error. A window set on the
command line replaces any window in the config file.

keep_last semantics: for each collection in focus (after include/exclude),
independently in each selected repository, the N highest versions by
semantic version order are kept and all older versions are deleted.
By default pre-releases (e.g. 2.0.0-rc1) are ignored: they neither count
toward N nor get deleted. With ``--pre`` / ``pre = true`` they are treated
like any other version (ranked below their release, e.g. 2.0.0-rc1 < 2.0.0),
so they count toward N and older ones are deleted. ``pre`` only applies to
keep_last.

Date semantics: dates are compared against each collection version content
unit's ``pulp_created`` timestamp (when Hub first downloaded/uploaded that
version). ``since`` matches on or after local midnight of its date
(inclusive); ``before`` matches strictly before local midnight of its date
(exclusive), so ``--since 2026-11-01 --before 2026-12-01`` is all of
November. Both accept the same loose date formats. If the same version already
existed in Hub (e.g. synced into another repository earlier), the original
creation time is what counts.

Note: if a selected repository has a remote whose requirements still cover a
removed collection, the next sync will bring it back. Removed content stays
on disk until orphan cleanup runs (see --orphan-cleanup).

Only the Python standard library is used -- no third-party dependencies.
"""
from __future__ import annotations

import argparse
import base64
import calendar
import datetime as dt
import fnmatch
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

MODIFY_BATCH = 1000
MIN_PAGE_SIZE = 10
GATEWAY_RETRY_CODES = (502, 503, 504)
MAX_RETRIES = 6


class Color:
    BLUE = "\033[0;34m"
    GREEN = "\033[0;32m"
    YELLOW = "\033[1;33m"
    RED = "\033[0;31m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def log_ok(msg: str) -> None:
    print(f"{Color.GREEN}  done: {msg}{Color.RESET}")


def log_info(msg: str) -> None:
    print(f"  {msg}")


def log_warn(msg: str) -> None:
    print(f"{Color.YELLOW}  warn: {msg}{Color.RESET}")


def log_fail(msg: str) -> None:
    print(f"{Color.RED}  fail: {msg}{Color.RESET}", file=sys.stderr)


def heading(msg: str) -> None:
    print(f"\n{Color.BLUE}==>{Color.RESET} {Color.BOLD}{msg}{Color.RESET}")


class ApiError(RuntimeError):
    """Raised when the Hub API returns a non-2xx response or a task fails."""

    def __init__(self, msg: str, status: int | None = None):
        super().__init__(msg)
        self.status = status

    @property
    def transient(self) -> bool:
        return self.status in GATEWAY_RETRY_CODES


# --------------------------------------------------------------------------- #
# API client
# --------------------------------------------------------------------------- #
class HubClient:
    """Minimal JSON/REST client for the Galaxy/Pulp API behind the Gateway."""

    def __init__(self, base_url: str, prefix: str, auth_header: str, validate_certs: bool,
                 page_size: int = 100):
        self.base_url = base_url.rstrip("/")
        self.page_size = page_size
        self.prefix = "/" + prefix.strip("/") + "/"
        self.pulp = f"{self.prefix}pulp/api/v3/"
        self.auth_header = auth_header
        self._ssl_context = None
        if not validate_certs:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            self._ssl_context = ctx

    def _url(self, path: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            return path
        return f"{self.base_url}{path}"

    def _request(self, method: str, path: str, body: dict | None = None):
        url = self._url(path)
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", self.auth_header)
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, context=self._ssl_context) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            if e.code in GATEWAY_RETRY_CODES:
                raw = re.sub(r"<[^>]+>|\s+", " ", raw).strip()  # collapse nginx HTML
            raise ApiError(f"API {method} {path} returned HTTP {e.code}\n{raw[:2000]}", e.code) from None
        except urllib.error.URLError as e:
            raise ApiError(f"Request failed for {method} {path}: {e.reason}") from None

    def get(self, path: str, params: dict | None = None):
        if params:
            sep = "&" if "?" in path else "?"
            path = f"{path}{sep}{urllib.parse.urlencode(params)}"
        return self._request("GET", path)

    def post(self, path: str, body: dict | None = None):
        return self._request("POST", path, body)

    def get_retry(self, path: str, params: dict | None = None):
        """GET with exponential backoff on gateway errors (502/503/504)."""
        for attempt in range(MAX_RETRIES + 1):
            try:
                return self.get(path, params)
            except ApiError as e:
                if not e.transient or attempt == MAX_RETRIES:
                    raise
                delay = min(2 ** attempt, 30)
                log_warn(f"HTTP {e.status}; retrying in {delay}s ({attempt + 1}/{MAX_RETRIES})")
                time.sleep(delay)
        raise AssertionError("unreachable")

    def list_all(self, path: str, params: dict | None = None, page_size: int | None = None,
                 progress: str | None = None) -> list[dict]:
        """Page through a Pulp list endpoint with limit/offset.

        Paginates by offset rather than following ``next`` because ``next``
        may carry an internal hostname when Hub sits behind the Gateway.

        Content queries on large repositories can exceed the Gateway's proxy
        timeout (nginx 502/504). On a gateway error the page size is halved
        and the same offset retried; once at MIN_PAGE_SIZE, retries back off.
        """
        params = dict(params or {})
        limit = page_size or self.page_size
        results: list[dict] = []
        offset = 0
        attempts = 0
        while True:
            params["limit"] = limit
            params["offset"] = offset
            try:
                page = self.get(path, params)
            except ApiError as e:
                if not e.transient:
                    raise
                if limit > MIN_PAGE_SIZE:
                    limit = max(MIN_PAGE_SIZE, limit // 2)
                    log_warn(f"HTTP {e.status} at offset {offset}; reducing page size to {limit}")
                    time.sleep(1)
                    continue
                attempts += 1
                if attempts > MAX_RETRIES:
                    raise
                delay = min(2 ** attempts, 30)
                log_warn(f"HTTP {e.status} at offset {offset}; retrying in {delay}s ({attempts}/{MAX_RETRIES})")
                time.sleep(delay)
                continue
            attempts = 0
            batch = page.get("results", [])
            results.extend(batch)
            offset += len(batch)
            count = page.get("count", 0)
            if progress and count > limit:
                print(f"\r  {progress}: fetched {offset}/{count}", end="", flush=True)
            if not batch or offset >= count:
                if progress and count > limit:
                    print("\r\033[K", end="", flush=True)
                return results

    def wait_for_task(self, task_href: str, timeout: int, interval: int) -> dict:
        deadline = time.monotonic() + timeout
        while True:
            task = self.get_retry(task_href)
            state = task.get("state")
            if state == "completed":
                return task
            if state in ("failed", "canceled", "skipped"):
                err = task.get("error") or {}
                raise ApiError(f"Task {task_href} {state}: {err.get('description', err)}")
            if time.monotonic() > deadline:
                raise ApiError(f"Timed out after {timeout}s waiting for task {task_href} (state={state})")
            time.sleep(interval)


def normalize_base_url(host: str) -> str:
    host = host.rstrip("/")
    if not host.startswith("http://") and not host.startswith("https://"):
        host = f"https://{host}"
    return host


def build_auth_header() -> str:
    token = os.environ.get("AAP_TOKEN")
    if token:
        return f"Bearer {token}"
    user = os.environ.get("AAP_USERNAME")
    password = os.environ.get("AAP_PASSWORD")
    if user and password:
        creds = base64.b64encode(f"{user}:{password}".encode()).decode()
        return f"Basic {creds}"
    raise SystemExit("Set AAP_TOKEN (or AAP_USERNAME and AAP_PASSWORD).")


# --------------------------------------------------------------------------- #
# Date reconciliation
# --------------------------------------------------------------------------- #
_MONTHS: dict[str, int] = {}
for _i in range(1, 13):
    _MONTHS[calendar.month_name[_i].lower()] = _i
    _MONTHS[calendar.month_abbr[_i].lower()] = _i
_MONTHS["sept"] = 9


def _expand_year(year: int) -> int:
    if year < 100:
        return 2000 + year
    return year


def _make_date(y: int, m: int, d: int) -> dt.date | None:
    try:
        return dt.date(_expand_year(y), m, d)
    except ValueError:
        return None


def parse_since(text: str, today: dt.date | None = None) -> tuple[dt.date, list[str]]:
    """Parse a loosely formatted date.

    Returns ``(date, notes)``; ``notes`` explains any assumption made (empty
    when the input was already strict YYYY-MM-DD). Raises ValueError when the
    input can't be reconciled.

    Accepts, for example: ``2026-12-01``, ``2026-12-1``, ``2026/12/01``,
    ``2026.12.01``, ``20261201``, ``12/1/2026``, ``12-01-26``, ``31/12/2026``,
    ``Dec 1 2026``, ``1 December 2026``, ``December 1st, 2026``, ``Dec 1``
    (current year), ``today``, ``yesterday``, ``7d`` / ``2w`` / ``3 days ago``.
    """
    today = today or dt.date.today()
    raw = text
    s = text.strip().lower()
    notes: list[str] = []
    if not s:
        raise ValueError("empty date")

    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        d = _make_date(*map(int, s.split("-")))
        if d is None:
            raise ValueError(f"'{raw}' is not a valid calendar date")
        return d, notes

    # Relative forms
    if s == "today":
        return today, [f"'{raw}' -> today"]
    if s == "yesterday":
        return today - dt.timedelta(days=1), [f"'{raw}' -> yesterday"]
    m = re.fullmatch(r"(\d+)\s*(d|day|days|w|wk|week|weeks)(\s+ago)?", s)
    if m:
        n = int(m.group(1))
        days = n * 7 if m.group(2).startswith("w") else n
        return today - dt.timedelta(days=days), [f"'{raw}' -> {days} day(s) ago"]

    # Strip ordinals, commas, time-of-day suffixes ("2026-12-01T10:00", "12/1/2026 3pm")
    s = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", s)
    s = re.sub(r"[t\s]+\d{1,2}:\d{2}.*$", "", s)
    s = s.replace(",", " ").strip()

    # Compact YYYYMMDD
    if re.fullmatch(r"\d{8}", s):
        d = _make_date(int(s[:4]), int(s[4:6]), int(s[6:]))
        if d:
            return d, [f"'{raw}' read as YYYYMMDD"]
        raise ValueError(f"'{raw}' is not a valid YYYYMMDD date")

    # Numeric with any separator(s)
    parts = [p for p in re.split(r"[\s/\-._]+", s) if p]
    if parts and all(p.isdigit() for p in parts):
        if len(parts) == 3:
            a, b, c = (int(p) for p in parts)
            if len(parts[0]) == 4:  # Y M D
                d = _make_date(a, b, c)
                if d:
                    return d, [f"'{raw}' read as year-month-day"]
                d = _make_date(a, c, b)  # Y D M (rare)
                if d:
                    return d, [f"'{raw}' read as year-day-month (month > 12 otherwise)"]
            else:  # M D Y  or  D M Y
                if a > 12 and b <= 12:
                    d = _make_date(c, b, a)
                    if d:
                        return d, [f"'{raw}' read as day/month/year"]
                d = _make_date(c, a, b)
                if d:
                    note = f"'{raw}' read as month/day/year"
                    if a <= 12 and b <= 12 and a != b:
                        note += " (ambiguous; US order assumed)"
                    if len(parts[2]) == 2:
                        note += f", year -> {d.year}"
                    return d, [note]
        elif len(parts) == 2:  # M D (current year)
            a, b = (int(p) for p in parts)
            d = _make_date(today.year, a, b) or _make_date(today.year, b, a)
            if d:
                return d, [f"'{raw}' read as {d:%B} {d.day} of the current year"]
        raise ValueError(f"could not reconcile '{raw}' as a date")

    # Month names: "dec 1 2026", "1 dec 2026", "2026 dec 1", "december 2026" (-> 1st)
    month = None
    nums: list[str] = []
    for p in parts:
        key = p.rstrip(".")
        if key in _MONTHS and month is None:
            month = _MONTHS[key]
        elif p.isdigit():
            nums.append(p)
        else:
            raise ValueError(f"could not reconcile '{raw}' as a date (unknown token '{p}')")
    if month is not None:
        year = next((int(n) for n in nums if len(n) == 4), None)
        rest = [int(n) for n in nums if len(n) != 4]
        if year is None and len(rest) == 2:
            day, year = rest[0], rest[1]
        elif year is None and len(rest) == 1:
            day, year = rest[0], today.year
            notes.append("no year given; current year assumed")
        elif year is not None and len(rest) == 1:
            day = rest[0]
        elif year is not None and not rest:
            day = 1
            notes.append("no day given; 1st of the month assumed")
        else:
            raise ValueError(f"could not reconcile '{raw}' as a date")
        d = _make_date(year, month, day)
        if d:
            return d, [f"'{raw}' read as {d:%B} {d.day}, {d.year}"] + notes
    raise ValueError(f"could not reconcile '{raw}' as a date")


# --------------------------------------------------------------------------- #
# Interactive prompts
# --------------------------------------------------------------------------- #
def ask(prompt: str, default: str = "") -> str:
    try:
        return input(prompt).strip() or default
    except EOFError:
        return default


def parse_selection(text: str, count: int) -> list[int]:
    """Parse '1,3,5-7' / 'all' into zero-based indexes."""
    text = text.strip().lower()
    if text in ("all", "*"):
        return list(range(count))
    picked: list[int] = []
    for token in re.split(r"[,\s]+", text):
        if not token:
            continue
        m = re.fullmatch(r"(\d+)-(\d+)", token)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if lo > hi:
                lo, hi = hi, lo
            rng = range(lo, hi + 1)
        elif token.isdigit():
            rng = range(int(token), int(token) + 1)
        else:
            raise ValueError(f"invalid selection '{token}'")
        for n in rng:
            if not 1 <= n <= count:
                raise ValueError(f"{n} is out of range 1-{count}")
            if n - 1 not in picked:
                picked.append(n - 1)
    if not picked:
        raise ValueError("nothing selected")
    return picked


def prompt_repositories(repos: list[dict]) -> list[dict]:
    heading("Repositories")
    width = len(str(len(repos)))
    for i, r in enumerate(repos, 1):
        remote = " (remote)" if r.get("remote") else ""
        desc = f" - {r['description']}" if r.get("description") else ""
        print(f"  [{i:>{width}}] {r['name']}{remote}{desc}")
    while True:
        text = ask("\nSelect repositories (e.g. 1,3,5-7 or 'all'): ")
        try:
            return [repos[i] for i in parse_selection(text, len(repos))]
        except ValueError as e:
            log_warn(str(e))


def split_patterns(values: list[str] | None) -> list[str]:
    out: list[str] = []
    for v in values or []:
        out.extend(p.strip() for p in re.split(r"[,\s]+", v) if p.strip())
    return out


def prompt_patterns(label: str, example: str) -> list[str]:
    text = ask(f"{label} globs, comma-separated (e.g. {example}) [none]: ")
    return split_patterns([text]) if text else []


def prompt_date(label: str, question: str, allow_future: bool,
                after: dt.date | None = None) -> dt.date | None:
    while True:
        text = ask(f"{question} (YYYY-MM-DD) [any date]: ")
        if not text:
            return None
        try:
            d = resolve_date(text, label, interactive=True, allow_future=allow_future)
            check_range(after, d)
            return d
        except ValueError as e:
            log_warn(str(e))


def prompt_window_mode() -> str:
    while True:
        text = ask("Version window: (a)ny version, (d)ate range, or (k)eep only the latest versions (default a): ", "a")
        choice = text.lower()[:1]
        if choice in ("a", "d", "k"):
            return {"a": "any", "d": "dates", "k": "keep"}[choice]
        log_warn("enter a, d or k")


def prompt_keep_last() -> int:
    while True:
        text = ask("Keep how many of the highest versions per collection? ")
        if text.isdigit() and int(text) >= 1:
            return int(text)
        log_warn("enter a whole number >= 1")


def check_range(since: dt.date | None, before: dt.date | None) -> None:
    if since and before and before <= since:
        raise ValueError(f"before ({before.isoformat()}) must be later than since "
                         f"({since.isoformat()}); the range would match nothing")


def resolve_date(text: str, label: str, interactive: bool, allow_future: bool = False) -> dt.date:
    d, notes = parse_since(text)
    for n in notes:
        log_info(f"{label}: {n} -> {d.isoformat()}")
    if d > dt.date.today() and not allow_future:
        raise ValueError(f"{label} {d.isoformat()} is in the future")
    if notes and interactive:
        if ask(f"  Use {d.isoformat()}? [Y/n]: ", "y").lower() not in ("y", "yes"):
            raise ValueError("date not accepted; try again")
    return d


# --------------------------------------------------------------------------- #
# Matching
# --------------------------------------------------------------------------- #
def matches(fqcn: str, include: list[str], exclude: list[str]) -> bool:
    fqcn = fqcn.lower()
    if include and not any(fnmatch.fnmatchcase(fqcn, p.lower()) for p in include):
        return False
    return not any(fnmatch.fnmatchcase(fqcn, p.lower()) for p in exclude)


def parse_ts(value: str) -> dt.datetime:
    # Pulp returns e.g. 2026-12-01T14:03:22.123456Z
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


_SEMVER = re.compile(r"^v?(\d+(?:\.\d+)*)(?:-([0-9A-Za-z.\-]+))?(?:\+[0-9A-Za-z.\-]+)?$")


def _ident_key(part: str):
    return (0, int(part), "") if part.isdigit() else (1, 0, part)


def is_prerelease(v: str) -> bool:
    key = version_key(v)
    return key[0] == 0 and key[2] == 0


def version_key(v: str):
    """Semantic version sort key (stdlib only).

    Release > its pre-releases; numeric pre-release identifiers compare
    numerically and rank below alphanumeric ones; build metadata is ignored.
    Non-semver strings fall back to a natural sort after all valid versions.
    """
    m = _SEMVER.match(v.strip())
    if not m:
        return (1, tuple(_ident_key(p) for p in re.split(r"[.\-+]", v)), 0, ())
    core = tuple(int(n) for n in m.group(1).split("."))
    core += (0,) * (3 - len(core))  # 1.2 == 1.2.0
    pre = m.group(2)
    if pre is None:
        return (0, core, 1, ())
    return (0, core, 0, tuple(_ident_key(p) for p in pre.split(".")))


def collect_targets(client: HubClient, repo: dict, include: list[str], exclude: list[str],
                    since: dt.datetime | None, before: dt.datetime | None,
                    keep_last: int | None, pre: bool = False
                    ) -> tuple[list[dict], dict[str, dict[str, list[str]]]]:
    """Return (rows to delete, {fqcn: {"keep": [...], "skipped_pre": [...]}})."""
    version_href = repo.get("latest_version_href")
    if not version_href:
        return [], {}
    rows = client.list_all(
        f"{client.pulp}content/ansible/collection_versions/",
        {
            "repository_version": version_href,
            "fields": "pulp_href,namespace,name,version,pulp_created",
        },
        progress=repo["name"],
    )
    out = []
    for row in rows:
        fqcn = f"{row['namespace']}.{row['name']}"
        if not matches(fqcn, include, exclude):
            continue
        if since or before:
            created = parse_ts(row["pulp_created"])
            if since and created < since:
                continue
            if before and created >= before:
                continue
        row["fqcn"] = fqcn
        out.append(row)
    out.sort(key=lambda r: (r["fqcn"], version_key(r["version"])))
    kept: dict[str, dict[str, list[str]]] = {}
    if keep_last:
        grouped: dict[str, list[dict]] = defaultdict(list)
        for row in out:
            grouped[row["fqcn"]].append(row)  # already ascending by version
        out = []
        for fqcn, versions in grouped.items():
            skipped = []
            if not pre:
                skipped = [r["version"] for r in versions if is_prerelease(r["version"])]
                versions = [r for r in versions if not is_prerelease(r["version"])]
            out.extend(versions[:-keep_last])
            kept[fqcn] = {"keep": [r["version"] for r in versions[-keep_last:]], "skipped_pre": skipped}
    return out, kept


# --------------------------------------------------------------------------- #
# Summary / delete
# --------------------------------------------------------------------------- #
def print_summary(plan: list[tuple[dict, list[dict], dict]], include, exclude,
                  since_date, before_date, keep_last, pre: bool, show_all: bool, orphan_cleanup: bool) -> int:
    heading("Delete summary")
    log_info(f"include : {', '.join(include) if include else '(all collections)'}")
    log_info(f"exclude : {', '.join(exclude) if exclude else '(none)'}")
    if keep_last:
        log_info(f"window  : keep the {keep_last} highest version(s) of each collection, per repository")
        log_info("          pre-releases " + (f"included (count toward the {keep_last} kept, older ones deleted)" if pre
                                              else "ignored (not counted, never deleted; use --pre to include)"))
    elif since_date or before_date:
        log_info(f"since   : {since_date.isoformat() + ' 00:00 local, inclusive' if since_date else '(any date)'}")
        log_info(f"before  : {before_date.isoformat() + ' 00:00 local, exclusive' if before_date else '(any date)'}")
        log_info("          (compared against each version's pulp_created)")
    else:
        log_info("window  : (none; every matching version)")
    total = 0
    for repo, rows, kept in plan:
        total += len(rows)
        grouped: dict[str, list[str]] = defaultdict(list)
        for r in rows:
            grouped[r["fqcn"]].append(r["version"])
        print(f"\n  {Color.BOLD}{repo['name']}{Color.RESET}: "
              f"{len(rows)} version(s) across {len(grouped)} collection(s)")
        if repo.get("remote") and rows:
            log_warn("this repository has a remote; a future sync may re-add removed content")
        items = sorted(grouped.items())
        limit = len(items) if show_all else 25
        for fqcn, versions in items[:limit]:
            shown = versions if show_all or len(versions) <= 8 else versions[:4] + ["..."] + versions[-3:]
            keep_note = ""
            if fqcn in kept:
                notes = [f"keep {', '.join(kept[fqcn]['keep'])}"] if kept[fqcn]["keep"] else []
                if kept[fqcn]["skipped_pre"]:
                    notes.append(f"pre-releases untouched: {', '.join(kept[fqcn]['skipped_pre'])}")
                keep_note = f"  {Color.GREEN}({'; '.join(notes)}){Color.RESET}"
            print(f"    - {fqcn}: {', '.join(shown)}{keep_note}")
        if len(items) > limit:
            print(f"    ... and {len(items) - limit} more collection(s) (use --show-all)")
    print(f"\n  {Color.BOLD}Total: {total} collection version(s) "
          f"from {sum(1 for _, r, _ in plan if r)} repository(ies){Color.RESET}")
    if orphan_cleanup and total:
        log_info("orphan cleanup will run afterwards (frees disk for content no longer in any repo version)")
    return total


def remove_from_repo(client: HubClient, repo: dict, rows: list[dict], timeout: int, interval: int) -> None:
    hrefs = [r["pulp_href"] for r in rows]
    for start in range(0, len(hrefs), MODIFY_BATCH):
        batch = hrefs[start:start + MODIFY_BATCH]
        resp = client.post(f"{repo['pulp_href']}modify/", {"remove_content_units": batch})
        client.wait_for_task(resp["task"], timeout, interval)
        log_ok(f"{repo['name']}: removed {start + len(batch)}/{len(hrefs)}")


# --------------------------------------------------------------------------- #
# Config file
# --------------------------------------------------------------------------- #
CONFIG_KEYS = {
    # connection (fallback env var in parentheses)
    "hostname": str,            # (AAP_HOSTNAME)
    "validate_certs": bool,     # (AAP_VALIDATE_CERTS)
    "galaxy_api_prefix": str,   # (GALAXY_API_PREFIX)
    "page_size": int,           # (PAGE_SIZE)
    "task_timeout": int,        # (TASK_TIMEOUT)
    "poll_interval": int,       # (POLL_INTERVAL)
    # selection
    "repositories": (list, str),
    "include": (list, str),
    "exclude": (list, str),
    "since": (str, dt.date, int),
    "before": (str, dt.date, int),
    "keep_last": int,
    "pre": bool,
    # behavior
    "prompt_filters": bool,
    "show_all": bool,
    "orphan_cleanup": bool,
    "dry_run": bool,
}
SECRET_KEYS = {"token", "password", "aap_token", "aap_password"}


def _parse_config_file(path: str) -> dict:
    """Parse by extension using only the standard library: .toml (tomllib,
    Python 3.11+) or .json."""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".toml":
            try:
                import tomllib  # pylint: disable=import-outside-toplevel
            except ImportError:
                raise SystemExit("TOML config requires Python 3.11+ (tomllib)") from None
            with open(path, "rb") as fh:
                try:
                    return tomllib.load(fh)
                except tomllib.TOMLDecodeError as e:
                    raise SystemExit(f"invalid TOML in {path}: {e}") from None
        if ext == ".json":
            with open(path, encoding="utf-8") as fh:
                try:
                    return json.load(fh)
                except json.JSONDecodeError as e:
                    raise SystemExit(f"invalid JSON in {path}: {e}") from None
    except OSError as e:
        raise SystemExit(f"cannot read config {path}: {e.strerror}") from None
    raise SystemExit(f"{path}: unsupported config extension (use .toml or .json)")


def load_config(path: str) -> dict:
    cfg = _parse_config_file(path)
    if not isinstance(cfg, dict):
        raise SystemExit(f"{path}: top level must be a mapping")

    errors = []
    for key, value in cfg.items():
        if key.lower() in SECRET_KEYS:
            errors.append(f"'{key}': secrets are not read from the config file; use env vars")
        elif key not in CONFIG_KEYS:
            errors.append(f"'{key}': unknown key (valid: {', '.join(CONFIG_KEYS)})")
        elif value is not None and not isinstance(value, CONFIG_KEYS[key]):
            errors.append(f"'{key}': unexpected type {type(value).__name__}")
        elif isinstance(value, list) and not all(isinstance(v, str) for v in value):
            errors.append(f"'{key}': list items must be strings")
    if "keep_last" in cfg and cfg["keep_last"] is not None:
        if isinstance(cfg["keep_last"], bool) or cfg["keep_last"] < 1:
            errors.append("'keep_last': must be an integer >= 1")
        if cfg.get("since") is not None or cfg.get("before") is not None:
            errors.append("'keep_last' cannot be combined with 'since'/'before' (one window per run)")
    if cfg.get("pre") and (cfg.get("since") is not None or cfg.get("before") is not None):
        errors.append("'pre' only applies to 'keep_last', not 'since'/'before'")
    if errors:
        raise SystemExit(f"{path}:\n  " + "\n  ".join(errors))
    # TOML turns a bare 2026-12-01 into a date; JSON may carry 20261201 as an int
    for key in ("since", "before"):
        if cfg.get(key) is not None:
            value = cfg[key]
            cfg[key] = value.isoformat() if isinstance(value, dt.date) else str(value)
    return {k: v for k, v in cfg.items() if v is not None}


def as_list(value) -> list[str]:
    if value is None:
        return []
    return split_patterns(value if isinstance(value, list) else [value])


def env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() not in ("false", "0", "no", "off")


# --------------------------------------------------------------------------- #
# Connection test
# --------------------------------------------------------------------------- #
def test_connection(client: HubClient, wanted_repos: list[str]) -> int:
    heading(f"Testing connection to {client.base_url}")
    ok = True

    # 1. Reachability + Galaxy prefix (status does not require auth)
    try:
        status = client.get_retry(f"{client.pulp}status/")
        versions = {v.get("component"): v.get("version") for v in status.get("versions", [])}
        detail = ", ".join(f"{c} {versions[c]}" for c in ("galaxy", "core", "ansible") if versions.get(c))
        log_ok(f"Hub reachable at {client.pulp}" + (f" ({detail})" if detail else ""))
    except ApiError as e:
        log_fail(f"status check failed: {e}")
        if e.status == 404:
            log_info("check GALAXY_API_PREFIX / galaxy_api_prefix (Gateway default: /api/galaxy/)")
        return 1

    # 2. Authentication + repository read access
    try:
        page = client.get_retry(f"{client.pulp}repositories/ansible/ansible/",
                                {"limit": 1, "fields": "name"})
        log_ok(f"authenticated; {page.get('count', 0)} collection repository(ies) visible")
    except ApiError as e:
        log_fail(f"repository list failed: {e}")
        if e.status in (401, 403):
            log_info("check AAP_TOKEN (or AAP_USERNAME/AAP_PASSWORD) and Hub permissions")
        return 1

    # 3. Who am I (best effort; endpoint differs between Hub versions)
    try:
        me = client.get(f"{client.prefix}_ui/v1/me/")
        if me and me.get("username"):
            log_info(f"user: {me['username']}")
    except ApiError:
        pass

    # 4. Requested repositories exist
    if wanted_repos and wanted_repos != ["all"]:
        for name in wanted_repos:
            page = client.get_retry(f"{client.pulp}repositories/ansible/ansible/",
                                    {"name": name, "fields": "name"})
            if page.get("count"):
                log_ok(f"repository '{name}' found")
            else:
                ok = False
                log_fail(f"repository '{name}' not found")

    if ok:
        log_ok("connection test passed; no changes made")
        return 0
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Delete collection versions from selected Automation Hub repositories.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Options not given on the command line or in --config are prompted for interactively.",
    )
    parser.add_argument("-c", "--config", help="Input file, .toml or .json (see delete_hub_collections.ex.toml)")
    parser.add_argument("--test-connection", action="store_true",
                        help="Verify host, credentials, Galaxy API prefix and repository access, then exit")
    parser.add_argument("-r", "--repository", action="append",
                        help="Repository name (repeatable or comma-separated, or 'all'); skips the selection prompt")
    parser.add_argument("-i", "--include", action="append",
                        help="namespace.collection glob(s) to limit to, e.g. 'community.*'")
    parser.add_argument("-x", "--exclude", action="append",
                        help="namespace.collection glob(s) to exclude, e.g. 'ansible.posix'")
    parser.add_argument("-s", "--since", help="Only versions synced on/after this date (YYYY-MM-DD; loose formats accepted)")
    parser.add_argument("-b", "--before", help="Only versions synced before this date, exclusive (same formats as --since)")
    parser.add_argument("-k", "--keep-last", type=int, metavar="N",
                        help="Keep the N highest versions of each collection (per repository) and delete the rest; "
                             "cannot be combined with --since/--before")
    parser.add_argument("--pre", action="store_true",
                        help="With --keep-last: count pre-releases toward N and delete older ones "
                             "(default: pre-releases are ignored and never deleted)")
    filters = parser.add_mutually_exclusive_group()
    filters.add_argument("--no-prompt-filters", dest="prompt_filters", action="store_false", default=None,
                         help="Do not prompt for include/exclude/window when not given")
    filters.add_argument("--prompt-filters", dest="prompt_filters", action="store_true",
                         help="Prompt for include/exclude/window when not given (default without --config)")
    parser.add_argument("--show-all", action="store_true", help="List every matched version in the summary")
    parser.add_argument("--orphan-cleanup", action="store_true",
                        help="Run Pulp orphan cleanup after removal to reclaim disk space")
    parser.add_argument("--dry-run", action="store_true", help="Print the summary and exit without deleting")
    args = parser.parse_args()

    cfg = load_config(args.config) if args.config else {}

    host = cfg.get("hostname") or os.environ.get("AAP_HOSTNAME")
    if not host:
        raise SystemExit("Set AAP_HOSTNAME (or hostname in --config).")
    client = HubClient(
        normalize_base_url(host),
        cfg.get("galaxy_api_prefix") or os.environ.get("GALAXY_API_PREFIX", "/api/galaxy/"),
        build_auth_header(),
        cfg["validate_certs"] if "validate_certs" in cfg else env_bool("AAP_VALIDATE_CERTS", True),
        max(MIN_PAGE_SIZE, cfg.get("page_size") or int(os.environ.get("PAGE_SIZE", "100"))),
    )
    timeout = cfg.get("task_timeout") or int(os.environ.get("TASK_TIMEOUT", "600"))
    interval = cfg.get("poll_interval") or int(os.environ.get("POLL_INTERVAL", "3"))

    # CLI > config file
    wanted_repos = split_patterns(args.repository) if args.repository else as_list(cfg.get("repositories"))
    include = split_patterns(args.include) if args.include else as_list(cfg.get("include"))
    exclude = split_patterns(args.exclude) if args.exclude else as_list(cfg.get("exclude"))
    # Version window: one set per run. A window given on the CLI replaces the
    # config file's window entirely (so CLI --keep-last overrides config since).
    if args.keep_last is not None and (args.since or args.before):
        parser.error("--keep-last cannot be combined with --since/--before (one window per run)")
    if args.keep_last is not None and args.keep_last < 1:
        parser.error("--keep-last must be >= 1")
    if args.pre and (args.since or args.before):
        parser.error("--pre only applies to --keep-last, not --since/--before")
    if args.since or args.before or args.keep_last is not None:
        since_text, before_text, keep_last = args.since, args.before, args.keep_last
        pre = args.pre
    else:
        since_text, before_text, keep_last = cfg.get("since"), cfg.get("before"), cfg.get("keep_last")
        pre = args.pre or cfg.get("pre", False)
    show_all = args.show_all or cfg.get("show_all", False)
    orphan_cleanup = args.orphan_cleanup or cfg.get("orphan_cleanup", False)
    dry_run = args.dry_run or cfg.get("dry_run", False)
    if args.prompt_filters is not None:
        interactive_filters = args.prompt_filters
    else:
        interactive_filters = cfg.get("prompt_filters", not args.config)
    if args.config:
        log_info(f"config: {args.config}")

    if args.test_connection:
        try:
            return test_connection(client, wanted_repos)
        except ApiError as e:
            log_fail(str(e))
            return 1

    try:
        repos = client.list_all(f"{client.pulp}repositories/ansible/ansible/",
                                {"ordering": "name",
                                 "fields": "pulp_href,name,description,remote,latest_version_href"})
    except ApiError as e:
        log_fail(str(e))
        return 1
    if not repos:
        log_fail("no collection repositories found")
        return 1

    # 1. Repositories
    if wanted_repos and any(w.lower() == "all" for w in wanted_repos):
        selected = repos
    elif wanted_repos:
        wanted = wanted_repos
        by_name = {r["name"]: r for r in repos}
        missing = [w for w in wanted if w not in by_name]
        if missing:
            log_fail(f"unknown repository(ies): {', '.join(missing)}")
            log_info(f"available: {', '.join(by_name)}")
            return 1
        selected = [by_name[w] for w in wanted]
    else:
        selected = prompt_repositories(repos)

    # 2. Include / exclude
    window_given = bool(since_text or before_text or keep_last)
    if interactive_filters and not (include and exclude and window_given):
        heading("Filters (press Enter to skip)")
    if not include and interactive_filters:
        include = prompt_patterns("Limit to", "community.*, ansible.posix")
    if not exclude and interactive_filters:
        exclude = prompt_patterns("Exclude", "community.general, cisco.*")

    # 3. Version window: since/before dates OR keep-last N
    since_date: dt.date | None = None
    before_date: dt.date | None = None
    tty = sys.stdin.isatty()
    try:
        if window_given:
            if since_text:
                since_date = resolve_date(since_text, "since", interactive=tty)
            if before_text:
                before_date = resolve_date(before_text, "before", interactive=tty, allow_future=True)
                check_range(since_date, before_date)
        elif interactive_filters:
            mode = prompt_window_mode()
            if mode == "dates":
                since_date = prompt_date("since", "Only delete versions synced since", allow_future=False)
                before_date = prompt_date("before", "Only delete versions synced before",
                                          allow_future=True, after=since_date)
            elif mode == "keep":
                keep_last = prompt_keep_last()
                if not pre:
                    pre = ask(f"Count pre-releases among the {keep_last} kept version(s)? (yes/no, default no): ",
                              "no").lower() in ("y", "yes")
    except ValueError as e:
        log_fail(str(e))
        return 1
    if pre and not keep_last:
        log_fail("--pre / pre only applies to keep-last; no keep-last window was chosen")
        return 1

    def local_midnight(d: dt.date | None) -> dt.datetime | None:
        return dt.datetime.combine(d, dt.time.min).astimezone() if d else None

    # 4. Gather + summarize
    heading("Scanning repositories")
    plan: list[tuple[dict, list[dict], dict]] = []
    try:
        for repo in selected:
            rows, kept = collect_targets(client, repo, include, exclude,
                                         local_midnight(since_date), local_midnight(before_date), keep_last, pre)
            log_info(f"{repo['name']}: {len(rows)} matching version(s)")
            plan.append((repo, rows, kept))
    except ApiError as e:
        log_fail(str(e))
        return 1

    total = print_summary(plan, include, exclude, since_date, before_date, keep_last, pre, show_all, orphan_cleanup)
    if total == 0:
        log_info("nothing to delete")
        return 0
    if dry_run:
        log_info("dry run; no changes made")
        return 0

    # 5. Confirm
    answer = ask(f"\nType 'delete' to remove {total} collection version(s): ")
    if answer.lower() != "delete":
        log_info("aborted; no changes made")
        return 1

    # 6. Delete
    heading("Removing content")
    failures = 0
    for repo, rows, _ in plan:
        if not rows:
            continue
        try:
            remove_from_repo(client, repo, rows, timeout, interval)
        except ApiError as e:
            failures += 1
            log_fail(f"{repo['name']}: {e}")

    if orphan_cleanup and failures < len([p for p in plan if p[1]]):
        heading("Orphan cleanup")
        try:
            resp = client.post(f"{client.pulp}orphans/cleanup/", {"orphan_protection_time": 0})
            client.wait_for_task(resp["task"], timeout, interval)
            log_ok("orphaned content removed")
        except ApiError as e:
            failures += 1
            log_fail(str(e))

    if failures:
        log_fail(f"completed with {failures} failure(s)")
        return 1
    log_ok(f"removed {total} collection version(s)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\naborted")
        sys.exit(130)
