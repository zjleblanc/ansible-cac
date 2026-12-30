# Changelog

## 2026-12-30 — Run Factotum Scan nightly instead of every few hours

Retargets the Linux Factotum Scan schedule from a multi-hour interval to a single nightly run at 10pm America/Chicago.

### Changed
- `Linux // Factotum Scan // Nightly` (was `… // Every 3 Hours`): `FREQ=DAILY` at 22:00 America/Chicago instead of `INTERVAL=6;FREQ=HOURLY`.

## 2026-12-29 — Rename hashi domain to security

Renames the HashiCorp/Zero Trust domain folder to `security` so Vault, Terraform/HCP, and Zero Trust demos share one domain under a `Security` label, with specialty `Hashi` / `Zero Trust` labels only where they apply. AAP object names are unchanged.

### Domains

- [security](config/security/README.md) — HashiCorp Terraform/HCP, Vault, and Zero Trust (renamed from `hashi`).

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Label | Security | Domain label for security-domain resources | common | [🕵️](config/common/labels.yml#L32-L33) |
| | Zero Trust | Specialty label for Zero Trust demos | common | [🕵️](config/common/labels.yml#L34-L35) |

### Changed
- Renamed `config/hashi/` → `config/security/` and wildcard suffixes `_hashi` → `_security`; `domains=security` selects the folder.
- Labelable security resources now carry `Security`; keep `Hashi` only for Vault/Terraform/HCP work; add `Zero Trust` on Zero Trust work (`Vault // OIDC // Demo` gets all three).
- Dropped `Hashi` from `Demo // Using ansible-vault` (ansible-vault, not HashiCorp Vault).
- Updated `pb_aap_config.yml`, domain indexes, mkdocs, and agent skills for the rename.

## 2026-12-29 — Add keep-last version window to Hub collection delete utility

Adds a `--keep-last N` / `keep_last` window that keeps the N highest versions of each in-focus collection per repository and deletes the rest. The version window is now one set per run: a date range (`since` / `before`) or `keep_last`, never both.

### Changed
- `utils/delete_hub_collections.py`: `--keep-last` / `-k` (and config `keep_last`) with semantic version ordering; pre-releases are ignored by default (not counted toward N, never deleted) unless `--pre` / `pre` is set; rejects mixing keep-last with since/before; a CLI window replaces the config window; interactive prompt offers any / date range / keep last N; summary lists versions kept per collection.
- `utils/delete_hub_collections.ex.toml`: document the two mutually exclusive window options (date range vs `keep_last` + `pre`).

## 2026-12-29 — Add before-date window to Hub collection delete utility

Adds an exclusive `--before` / `before` date so operators can target a closed sync window (for example all of November via `--since 2026-11-01 --before 2026-12-01`).

### Changed
- `utils/delete_hub_collections.py`: `--before` / `-b` (and config `before`) filters versions with `pulp_created` strictly before local midnight; validates that before is later than since; prompts and summary cover both ends of the window.
- `utils/delete_hub_collections.ex.toml`: document optional `before` alongside `since`.

## 2026-12-29 — Add Automation Hub collection delete utility

Adds a standalone script to bulk-remove collection versions from chosen Automation Hub repositories, with glob include/exclude filters and an optional "synced since" date, showing a summary before confirmation. Removals are repository-scoped (Pulp `modify/`), unlike Galaxy v3 version DELETE.

### Added
- `utils/delete_hub_collections.py`: Python (stdlib-only) CLI that lists Hub collection repositories, multi-selects targets, applies optional `namespace.collection` include/exclude globs and a since date, then removes matching versions per repository. Supports `--dry-run`, `--show-all`, `--orphan-cleanup`, `--test-connection`, and `--config` (`.toml` / `.json`). Content listing retries and shrinks page size on Gateway 502/503/504 timeouts.
- `utils/delete_hub_collections.ex.toml`: example input file covering every supported key.

### Changed
- `.gitignore`: ignore `utils/*.local.toml` for local Hub cleanup configs.

## 2026-12-16 — Set Christmas light schedules for Dec 2026–Jan 2027

Retargets the seasonal Christmas light on/off schedules to run from 1 December 2026 through 31 January 2027 (America/Chicago).

### Changed
- `Turn on Christmas Lights` / `Turn off Christmas Lights`: `DTSTART` → 2026-12-01; add `UNTIL` 2027-01-31.

## 2026-12-14 — Add TP-Link Kasa cloud credentials for smart devices

Adds a TP-Link Kasa/Tapo cloud credential type that injects `KASA_USERNAME` / `KASA_PASSWORD`, plus a credential instance wired to all apps Kasa job templates so newer cloud-auth devices can run without per-task credentials.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential | TP-Link Kasa | TP-Link Kasa/Tapo cloud account for smart device authentication | apps | [🕵️](config/apps/credentials.yml#L51-L57) |
| Credential type | TP-Link Kasa Cloud | TP-Link Kasa/Tapo cloud account used to authenticate with newer smart devices | apps | [🕵️](config/apps/credential_types.yml#L95-L114) |

### Secrets

| Component | Variable | Credential |
|-----------|----------|------------|
| Controller | controller_credential_kasa_password | [TP-Link Kasa](config/apps/credentials.yml#L51-L57) |
| | controller_credential_kasa_username | [TP-Link Kasa](config/apps/credentials.yml#L51-L57) |

### Changed
- Attached `TP-Link Kasa` to all six apps Kasa job templates.

## 2026-12-11 — Refresh apps Kasa schedules and drop Dynamic DNS

Simplifies outdoor and Christmas light schedule names, refreshes the Christmas Kasa device list and morning off time, and removes the disabled Dynamic DNS schedule from apps.

### Changed
- Renamed outdoor and Christmas light schedules to drop clock-time suffixes from the names.
- Christmas on/off `kasa_devices` → Front Yard Lights, Window Tree, and Front Yard Slot (on schedule leaves Front Yard Slot disabled).
- `Turn off Christmas Lights`: morning off hour → 7:00 America/Chicago.

### Removed
- `Dynamic DNS Updates [15m]`

## 2026-12-10 — Retarget Controller Credential for container networking

Points the shared Controller API credential at the container host alias and renames its vault token variable so in-cluster jobs can reach AAP without the public gateway hostname.

### Changed
- `Controller Credential`: `host` → `https://host.containers.internal`; oauth token var → `controller_credential_aap_token`.
- Renamed vault placeholder `controller_credential_aap25_token` to `controller_credential_aap_token` in the redacted secrets template.

## 2026-12-10 — Run Factotum Scan every 6 hours

Widens the Factotum Scan schedule from every 3 hours to every 6 hours.

### Changed
- `Linux // Factotum Scan // Every 3 Hours`: schedule interval → 6 hours.

## 2026-12-08 — Run Factotum Scan every 3 hours

Replaces the daily morning Factotum Scan schedule with a 3-hour interval so the collector stays fresher between runs.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Schedule | Linux // Factotum Scan // Every 3 Hours | Run Factotum Scan every 3 hours | linux | [🕵️](config/linux/schedules.yml#L5-L8) |

### Removed
- `Linux // Factotum Scan // Daily 6am`

## 2026-12-08 — Move Factotum Scan onto dedicated Factotum project

Points Linux Factotum Scan at its own SCM project (`zjleblanc/ansible-factotum`) instead of the shared Autodotes repo.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Project | Factotum | Factotum collector and related Linux automation | linux | [🕵️](config/linux/projects.yml#L20-L29) |

### Changed
- `Linux // Factotum Scan`: `project` → `Factotum`; `playbook` → `collector/pb_factotum_collector.yml`.

## 2026-12-08 — Add Factotum Scan with Vault-backed Git commit signing

Schedules a daily Linux Factotum collector that can push signed Git commits, sourcing the GPG private key from Vault via a shared commit-signing credential type.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential | Git Commit Signer | GPG private key and git author identity for signing automated commits | common | [🕵️](config/common/credentials.yml#L136-L142) |
| Credential input source | Vault OIDC Lookup → Git Commit Signer (gpg_private_key) | Feeds the GPG private key from Vault into Git Commit Signer | common | [🕵️](config/common/credential_input_sources.yml#L18-L24) |
| Credential type | Git Commit Signing | GPG private key and git author identity for signing automated commits. Optional GitHub deploy key… | common | [🕵️](config/common/credential_types.yml#L286-L329) |
| Job template | Linux // Factotum Scan | Runs Factotum collector against Autodotes Lab with signed Git commits | linux | [🕵️](config/linux/job_templates.yml#L220-L230) |
| Schedule | Linux // Factotum Scan // Daily 6am | Run Factotum Scan every morning at 6:00 America/Chicago | linux | [🕵️](config/linux/schedules.yml#L5-L8) |

## 2026-12-08 — Retarget AAP PAH credentials for gateway and container reachability

Updates AAP-domain Private Automation Hub and EE build credential hosts so EE workflows hit Hub through the gateway hostname and in-cluster jobs resolve Hub via the container host alias.

### Changed
- `Execution Environment Builds`: `ee_ah_host` → `ansible.autodotes.com`.
- `Private Automation Hub [hubber]` and `Private Automation Hub [builder]`: `pah_host` → `host.containers.internal`.
- Removed stale `CONTINUE HERE` placeholder in [`config/aap/credentials.yml`](config/aap/credentials.yml).

## 2026-12-01 — Share Vault OIDC Lookup and source AWS Sandbox from Vault

Promotes the official Vault OIDC Lookup credential into `common` as a shared external secret source, wires AWS Sandbox access keys through credential input sources, and renames the hashi-domain demo lookup so Zero Trust OIDC demos stay domain-local.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential | Vault OIDC Lookup | Vault lookup for OIDC integration | common | [🕵️](config/common/credentials.yml#L197-L205) |
| Credential input source | Vault OIDC Lookup → AWS Sandbox Credential (password) | Feeds the AWS secret access key from Vault into AWS Sandbox Credential | common | [🕵️](config/common/credential_input_sources.yml#L11-L17) |
| | Vault OIDC Lookup → AWS Sandbox Credential (username) | Feeds the AWS access key ID from Vault into AWS Sandbox Credential | common | [🕵️](config/common/credential_input_sources.yml#L4-L10) |

### Changed
- Renamed hashi `Vault OIDC Lookup` to `Vault OIDC Lookup [Demo]` and retargeted its Allow/Deny input sources.
- `AWS Sandbox Credential`: dropped static username/password inputs in favor of Vault-backed input sources.
- Documented common credential input sources and the shared Vault OIDC Lookup in the common and hashi READMEs.

## 2026-11-30 — Retarget OPA query paths to the aap policy package

Points Controller OPA policy enforcement at the `aap` package instead of `autodotes_policy` so failure-notification and database-maintenance demos resolve against the current policy layout.

### Changed
- `AO // Failure Notification`: `opa_query_path` → `aap/job_failure_notification`.
- `Policy Enforcement // Database Maintenance Demo`: `opa_namespace` and `opa_query_path` → `aap` / `aap/demo_database_maintenance`.

## 2026-11-19 — Codify HCP Terraform Event-Driven Ansible resources

Exports the live HCP Terraform JWT event-stream stack from the platform into CaC so Terraform Cloud webhooks can drive EDA demos with JWKS-validated tokens.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| EDA credential | HCP JWT Validator | app.terraform.io tokens | aiops | [🕵️](config/aiops/eda_credentials.yml#L95-L103) |
| EDA event stream | HCP Terraform Event Stream | JWT-authenticated webhook for HCP Terraform events | aiops | [🕵️](config/aiops/eda_event_streams.yml#L24-L27) |
| EDA rulebook activation | HCP Terraform Events | Processes HCP Terraform events via hcp_tf_event_stream.yml | aiops | [🕵️](config/aiops/eda_rulebook_activations.yml#L82-L94) |

## 2026-11-18 — Grant lab team use of the default decision environment

Gives the lab team the Decision Environment Use role on the Default Decision Environment so AIOps rulebook activations can run there.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Role team assignment | Decision Environment Use | Grants the lab team use of the Default Decision Environment. | aiops | [🕵️](config/aiops/role_team_assignments.yml#L4-L9) |

### Changed
- `config/aiops/README.md`: document the role team assignment file and apply command.

## 2026-11-13 — Hide empty Mermaid edge labels on the docs site

Mermaid 11 draws an edge-label group for every edge and leaves unlabeled ones at the SVG origin. Theme CSS on the README lifecycle flowchart then paints that empty label as a box in the top-left corner. Docs init now drops those empty groups from the SVG Material inserts.

### Fixed
- `docs/mkdocs/assets/mermaid-init.js`: after `mermaid.render()`, remove edge-label groups whose text is empty so unlabeled edges such as `MCP <--> Tools` no longer show a stray box.

## 2026-11-13 — Render Mermaid diagrams on the docs site

Enables Mermaid fences in MkDocs Material so diagrams in markdown (including the README lifecycle flowchart) render on GitHub Pages. The docs workflow downloads a pinned Mermaid 11 bundle at build time and serves it from the site origin instead of loading a CDN in the browser.

### Changed
- `mkdocs.yml`: mermaid custom fence via `pymdownx.superfences`; loads local `mermaid.min.js` and `mermaid-init.js`.
- `docs/mkdocs/assets/mermaid-init.js`: forces `securityLevel: "loose"` so HTML labels and theme CSS survive Material’s Mermaid init.
- `.github/workflows/docs.yml`: fetches Mermaid 11.17.2 before `mkdocs build`; redeploys when the workflow file changes.
- `.gitignore`: ignores the downloaded `docs/mkdocs/assets/mermaid.min.js`.
- `.ansible-lint`: excludes `mkdocs.yml` so the Mermaid `!!python/name` fence tag does not fail lint.

## 2026-11-10 — Add a Hub API parser for Galaxy and Pulp exports

Adds `hub-parser` so Hub collection remotes, collection repositories, and EE registries can be exported straight from the Galaxy and Pulp APIs. There is no Hub MCP server. Collection namespaces stay out of config because collection sync creates them, and Hub users, groups, roles, and local EE push repositories stay out because dispatch does not apply them.

### Changed
- `cac-parser` sends Hub/Galaxy/Pulp objects to `hub-parser` and EDA objects to `eda-parser`.
- Docs nav and `AGENTS.md` link the new skill (overview, API reference, resource map, key order).

## 2026-11-09 — Point Private Automation Hub at Galaxy and Red Hat content

Defines collection remotes for Galaxy community content and Red Hat certified and validated content, plus the local repositories those remotes sync into. Repository sync stays with `PAH // Sync Repositories`. Collection namespaces are left to those syncs. The EE registry now points at registry.redhat.io, and the demo Hub users, groups, roles, and Quay EE repository are dropped.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Hub collection remote | rh-certified | Red Hat certified Automation Hub collection remote. | hub | [🕵️](config/hub/collection_remotes.yml#L53-L115) |
| | validated | Red Hat validated Automation Hub collection remote. | hub | [🕵️](config/hub/collection_remotes.yml#L116-L129) |
| Hub collection repository | community | Community content repository | hub | [🕵️](config/hub/collection_repositories.yml#L4-L8) |
| | published | Certified content repository | hub | [🕵️](config/hub/collection_repositories.yml#L19-L22) |
| | rejected | Rejected pipeline repository hidden from search. | hub | [🕵️](config/hub/collection_repositories.yml#L29-L34) |
| | rh-certified | Red Hat certified content repository | hub | [🕵️](config/hub/collection_repositories.yml#L9-L13) |
| | staging | Staging pipeline repository hidden from search. | hub | [🕵️](config/hub/collection_repositories.yml#L23-L28) |
| | validated | Validated collections | hub | [🕵️](config/hub/collection_repositories.yml#L14-L18) |

### Secrets

| Component | Variable | Description |
|-----------|----------|-------------|
| Hub | `hub_var_redhat_automation_hub_token` | Offline token for the rh-certified and validated collection remotes. |
| | `hub_var_redhat_registry_password` | registry.redhat.io password for the EE registry. |
| | `hub_var_redhat_registry_username` | registry.redhat.io username for the EE registry. |

### Changed
- `config/hub/collection_remotes.yml`: renamed the Galaxy remote from `post_install` to `community` and expanded its requirements.
- `config/hub/ee_registries.yml`: replaced `quay_zleblanc` with `registry.redhat.io`, using hub vault username and password.
- Hub README and cac-parser docs: collection repositories are in scope; namespaces are not defined because sync creates them; `ah_*` groups, roles, and users are not dispatched.

### Removed
- Hub EE repository `ee-default` (`config/hub/ee_repositories.yml`).
- Hub groups `astros` and `pitching_staff`, role `coach`, and users `altuve`, `biggio`, and `verlander`.

## 2026-11-09 — Add domain-scoped vault files and `<domain>_var_*` convention

Lets each domain keep an optional ansible-vault encrypted `vault.yml` that the CaC playbook loads only when that domain is selected, using `<domain>_var_<name>` keys. Business Support Case Tracker/Analyzer now pull account lists and notification targets from those vars instead of hardcoding them in config.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Schedule | BPA // Support Case Tracker // Weekly | Weekly tracker run driven by domain vault notification and account vars. | business | [🕵️](config/business/schedules.yml#L12-L18) |

### Secrets

| Component | Variable | Description |
|-----------|----------|-------------|
| Business | `business_var_support_case_accounts` | Account name/id list for Support Case Tracker and Analyzer. |
| | `business_var_tracker_notifications` | Per-recipient notification targets for Support Case Tracker. |

### Changed
- `pb_aap_config.yml`: discovers and loads optional `config/<domain>/vault.yml` (and `config/common/vault.yml`) after global secrets; ignores `vault.yml` / `vault.redacted.yml` in domain dir includes.
- `config/business/job_templates.yml`: Support Case Analyzer and Tracker `extra_vars` reference `business_var_*` vault keys.
- Documented domain vault loading, `<domain>_var_*` naming, and mock-only redacted placeholders in README, AGENTS.md, and ignore-secrets rule; gitignored `**/vault.yml`.

### Removed
- `BPA // Support Case Tracker // Weekly (me)` and `BPA // Support Case Tracker // Weekly (TERR5)` schedules (replaced by the single vault-driven weekly schedule).
- `controller_credential_terr05_email_to` placeholder from `vars/controller_secrets.redacted.yml` (moved to domain vault vars).

## 2026-10-28 — Add weekly schedules for Support Case Tracker

Adds two new weekly schedules for the Support Case Tracker automation in the business domain—one for the current user with secure logging enabled, and another for Territory 5 (aseifert@redhat.com) with a filtered account list.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Schedule | BPA // Support Case Tracker // Weekly (me) | Weekly tracker run for me (secure logging enabled). | business | [🕵️](config/business/schedules.yml#L13-L19) |
| Schedule | BPA // Support Case Tracker // Weekly (TERR5) | Weekly tracker run for TERR5 (Seifert accounts). | business | [🕵️](config/business/schedules.yml#L20-L37) |

### Secrets

| Component | Variable | Description |
|-----------|----------|-------------|
| Controller | `controller_credential_terr05_email_to` | Recipient email for the Territory 5 Support Case Tracker schedule. |

### Changed
- `config/business/job_templates.yml`: enabled `ask_variables_on_launch` for `BPA // Support Case Tracker` so schedule `extra_data` overrides are honored by Controller.

## 2026-10-21 — Add AIOps failure demos and fix secret variable collision

Add two new AIOps job templates for simulating and notifying on random failures, intended for EDA remediation demos. Also fixes a platform-level bug where secrets starting with `controller_settings_` collided with the wildcard variable merger.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Job template | AO // Failure Notification | Simulate and notify on random failures for EDA remediation demos. | aiops | [🕵️](config/aiops/job_templates.yml#L165-L175) |
| | AO // Random Failure | Simulate a random job failure to trigger remediation workflows. | aiops | [🕵️](config/aiops/job_templates.yml#L176-L188) |

### Secrets

| Component | Variable | Description |
|-----------|----------|-------------|
| Controller | `controller_setting_log_aggregator_password` | Renamed singular prefix to avoid collision with settings wildcard merger. |
| Controller | `controller_setting_opa_auth_token` | Renamed singular prefix to avoid collision with settings wildcard merger. |

### Fixed
- `config/aiops/eda_credential_types.yml`: wrapped the DataDog Service Access Token injector in `!unsafe` to prevent early evaluation by Ansible during CaC apply.

## 2026-10-19 — Add Splunk logging settings to Controller

Configure Controller to forward system and job logs to Splunk via HEC integration.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Controller settings | logging | Splunk HEC logging configuration for system, activity, and job events. | common | [🕵️](config/common/settings.yml#L12-L26) |

### Secrets

| Component | Variable | Credential |
|-----------|----------|------------|
| Controller | controller_settings_log_aggregator_password | [logging settings](config/common/settings.yml#L12-L26) |

## 2026-10-15 — Add new Datadog EDA resources from platform discovery

Discovers and codifies three new Datadog-related EDA resources from the live platform (`ansible.autodotes.com`) along with a missing decision environment dependency, enabling pull-based event ingestion for environments with outbound-only connectivity.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential type | DataDog Service Access Token | Custom EDA credential type for Datadog service account tokens | aiops | [🕵️](config/aiops/eda_credential_types.yml#L4-L16) |
| Credential | eda-dd-poll-token | DataDog service account token using the new custom type | aiops | [🕵️](config/aiops/eda_credentials.yml#L89-L94) |
| Decision Environment | Autodotes Decision Environment | Decision environment for Datadog polling activations | aiops | [🕵️](config/aiops/eda_decision_environments.yml#L12-L18) |
| Rulebook activation | DataDog Events (pull) | Pull-based Datadog events processing via datadog_event_poll.yml | aiops | [🕵️](config/aiops/eda_rulebook_activations.yml#L67-L82) |

### Added
- `config/aiops/eda_credential_types.yml`: new file containing the `DataDog Service Access Token` custom EDA credential type.
- `vars/eda_secrets.redacted.yml`: added `eda_credential_dd_poll_token` placeholder.

### Changed
- `config/aiops/eda_credentials.yml`: added `eda-dd-poll-token` credential using the new custom type.
- `config/aiops/eda_decision_environments.yml`: added `Autodotes Decision Environment` pointing to `quay.io/zleblanc/de-default:9668b7bc`.
- `config/aiops/eda_rulebook_activations.yml`: added `DataDog Events (pull)` activation targeting the polling rulebook and the new DE/credential.
- `config/aiops/README.md`: updated the domain resource table to include the new credential types file.

## 2026-10-12 — Update Support Analyzer LLM endpoint URL

Updates the `llm_api_base_url` for the `Support Analyzer (zleblanc)` credential to point to the new MAAS RHDP production endpoint.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential | Support Analyzer (zleblanc) | API tokens, LLM endpoint, and Google Sheets settings for ansible-support-analyzer | business | [🕵️](config/business/credentials.yml#L22-L37) |

### Changed
- `config/business/credentials.yml`: updated `llm_api_base_url` for `Support Analyzer (zleblanc)` to the new production endpoint.

## 2026-10-07 — Add Policy as Code settings and improve cac-parser live fetching

Manages the Controller's Policy as Code global settings (OPA integration) in the common domain using patch-safe semantics, and updates the cac-parser skill to prioritize live MCP fetching for resource payloads.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Controller Setting | policyascode | Managed OPA integration settings (host, port, SSL, auth token) using patch-only semantics | common | [🕵️](config/common/settings.yml#L5-L12) |

### Secrets

| Component | Variable | Description |
|-----------|----------|-------------|
| Controller | `controller_settings_opa_auth_token` | Auth token for the native Controller Policy as Code (OPA) integration |

### Changed
- `config/common/README.md`: added `settings.yml` to the common resource table.
- `vars/controller_secrets.redacted.yml`: renamed `controller_credential_opa_token` to `controller_credential_opa_auth_token` and added the new `controller_settings_opa_auth_token` placeholder.
- `config/apps/credentials.yml`: updated `OPA (local)` to use the renamed token variable and enabled cert validation.
- `.cursor/skills/cac-parser/SKILL.md`: updated workflow to prefer live MCP fetching for resource payloads.
- `.cursor/skills/cac-parser/resource-map.md`: added `controller_settings` family and OPA placement guidance.
- `.cursor/skills/cac-parser/key_ordering.md`: added canonical key order for `controller_settings`.

## 2026-10-04 — Consolidate Support Analyzer into Business Process project and add Support Case Tracker

Merges the standalone Support Analyzer project into the Business Process repository, updates the analyzer/tracker job templates to point to the new project and playbooks, and adds the Support Case Tracker automation.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential | Gmail SMTP | SMTP credential for sending notification emails via Gmail | common | [🕵️](config/common/credentials.yml#L139-L147) |
| | Support Tracker | API token and Google Sheets settings for BPA // Support Case Tracker | business | [🕵️](config/business/credentials.yml#L38-L47) |
| Credential type | Ansible Support Tracker | Support Case API token and Google Sheets credentials for support tracker | business | [🕵️](config/business/credential_types.yml#L111-L154) |
| Job template | BPA // Support Case Tracker | Track active Red Hat support cases and email change summaries | business | [🕵️](config/business/job_templates.yml#L67-L114) |

### Changed
- `config/business/job_templates.yml`: updated `BPA // Support Case Analyzer` and `BPA // Support Case Tracker` to use the `Business Process` project and their respective playbooks under the `playbooks/` directory.
- `config/business/README.md`: updated the domain summary to reflect the project consolidation.
- `config/common/credentials.yml`: moved `Gmail SMTP` from the `cloud` domain to `common` as it is now shared by the support tracker.

### Removed
- `config/business/projects.yml`: removed the `Support Analyzer` project as its repository was merged into `Business Process`.
- `config/cloud/credentials.yml`: removed `Gmail SMTP` (moved to `common`).

## 2026-09-30 — Add AWS service/reboot job templates and update playbook-to-cac ITSM logic

Adds job templates for restarting services and rebooting EC2 instances with OpenFlake tracking, and updates the playbook-to-cac skill to enforce a manual choice between OpenFlake and ServiceNow when ITSM integration is detected in source playbooks.

### Added
- `config/cloud/job_templates.yml`: `AWS // Restart Service` — restarts a target service on an EC2 instance with optional OpenFlake SC Task tracking.
- `config/cloud/job_templates.yml`: `AWS // Reboot Machine` — reboots an EC2 instance and confirms reconnection with optional OpenFlake SC Task tracking.

### Changed
- `.cursor/skills/playbook-to-cac/SKILL.md`: updated the credential hint table and added a required interaction step for ITSM integration so agents ask the user to choose between OpenFlake (Recommended) and generic ServiceNow rather than guessing.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Job template | AWS // Restart Service | Restart a service on an EC2 instance with optional ITSM tracking | cloud | [🕵️](config/cloud/job_templates.yml#L243-L272) |
| Job template | AWS // Reboot Machine | Reboot an EC2 instance with optional ITSM tracking | cloud | [🕵️](config/cloud/job_templates.yml#L273-L295) |

## 2026-09-30 — Extend OpenFlake provisioning workflow and fix silently-dropped node credential overrides

Adds an `Install App(s)` step to `AWS // Provisioning Workflow // OpenFlake` (running in parallel with `Install Agent(s)` after patching) and fixes a workflow-node authoring bug where `credentials` placed as a sibling of `related:` instead of nested inside it caused the override to be silently ignored by the `ansible.controller.workflow_job_template` module.

### Changed
- `config/cloud/workflow_job_templates.yml`: added an `Install App(s)` node (running `AWS // Install Applications`) alongside `Install Agent(s)` after `Patch VM(s)` in `AWS // Provisioning Workflow // OpenFlake`, and added `rhel9_apps`/`rhel_apps` choices to its `Target Platform` survey question.

### Fixed
- `config/cloud/workflow_job_templates.yml`: nested `credentials` under `related:` for the `Patch VM(s)` node so the `OpenFlake` credential override actually applies (previously silently dropped).
- `config/hashi/workflow_job_templates.yml`: same fix for the `Create CIs`, `Create Web Task`, `Update Web Task (Happy)`, and `Update Web Task (Sad)` nodes in `Terraform // HCP // Azure Deploy and Configure Workflow`.

## 2026-09-30 — Introduce ITSM/OpenFlake labels and rename servicenow domain to itsm

Replaces the single `ServiceNow` label with a clearer `ITSM` / `OpenFlake` taxonomy so OpenFlake-specific resources are distinguishable from generic ServiceNow ITSM ones, and renames the `servicenow` config domain to `itsm` to match.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Label | ITSM | Domain label for generic ServiceNow ITSM resources | common | [🕵️](config/common/labels.yml#L20-L21) |
| | OpenFlake | Domain label for OpenFlake-specific resources | common | [🕵️](config/common/labels.yml#L22-L23) |

### Changed
- Relabeled all `config/itsm/job_templates.yml` entries from `ServiceNow` to `ITSM` (or `OpenFlake` for the `OpenFlake // Create CIs` and `OpenFlake // Delete CIs` templates).
- Added `ITSM`/`OpenFlake` as a secondary label (alongside `Cloud`) on the four cloud workflows that integrate with ServiceNow or OpenFlake: `AWS // Decommission Workflow`, `AWS // Decommission Workflow // OpenFlake`, `AWS // Provisioning Workflow`, `AWS // Provisioning Workflow // OpenFlake`.
- Renamed the `servicenow` domain folder to `itsm` (`config/servicenow/` → `config/itsm/`, wildcard var `controller_templates_servicenow` → `controller_templates_itsm`) and updated `pb_aap_config.yml`, `AGENTS.md`, `config/README.md`, `README.md`, `mkdocs.yml`, `docs/mkdocs/domains.py`, and the `cac-parser`/`changelog` skills accordingly.

## 2026-09-28 — Add AO // Resize Disk job template to AIOps disk remediation set

Codifies an AWS disk-resize job template already live in AAP so it's tracked as CaC alongside the existing EBS-resize remediation template, letting operators trigger AWS disk resizing via a survey-driven job in the AIOps domain.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Job template | AO // Resize Disk | Resizes an AWS disk via survey-driven job (credential override enabled) | aiops | [🕵️](config/aiops/job_templates.yml#L246-L260) |

## 2026-09-11 — Add GitHub EDA webhook integration for Lightwell Demo

Sets up an Event-Driven Ansible pipeline to receive and route GitHub webhooks for the Lightwell Demo application. This includes a new EDA project for the webhook rulebook, a GitHub HMAC credential for signature verification, an event stream to ingest the webhooks, and a rulebook activation to process them.

### Added
- `vars/eda_secrets.redacted.yml`: added `eda_credential_github_hmac_secret` placeholder.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential | GitHub HMAC Credential | HMAC-SHA256 signature verification for GitHub webhooks | aiops | [🕵️](config/aiops/eda_credentials.yml#L71-L81) |
| Event stream | GitHub Event Stream | Ingests GitHub webhooks with header preservation | aiops | [🕵️](config/aiops/eda_event_streams.yml#L16-L19) |
| Project | Lightwell Demo | SCM sync for Lightwell app webhook rulebooks | aiops | [🕵️](config/aiops/eda_projects.yml#L8-L10) |
| Rulebook activation | Lightwell Patch Pipeline Router | Processes GitHub webhooks via the Lightwell webhook rulebook | aiops | [🕵️](config/aiops/eda_rulebook_activations.yml#L54-L68) |

## 2026-09-10 — Add Lightwell Demo project and wire AAP URL to templates

Adds the missing SCM project for the Lightwell demo app and injects the AAP controller URL into the build and deploy job templates so they can report status back to the platform.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Project | Lightwell Demo | SCM sync for the Lightwell demo app playbooks | aiops | [🕵️](config/aiops/projects.yml#L7-L16) |

### Changed
- `config/aiops/job_templates.yml`: added `aap_controller_url` to `Lightwell // Build & Test` and `Lightwell // Deploy Prod` extra_vars.

## 2026-09-09 — Add Lightwell demo app CaC resources and enforce extra_vars dict format

Captures the Lightwell demo app CI/CD job templates and container registry credential in `config/aiops/`, and closes an apply-breaking bug where `extra_vars` was written as a block-scalar string rather than a YAML dict (the `ansible.controller.job_template` module requires a mapping).

### Added
- `config/aiops/credentials.yml`: `Lightwell Demo App Registry` — Container Registry Auth File credential for `quay.io`; injects auth for Lightwell app builds and deploys. New vault var `controller_credential_lightwell_registry_auth` required.
- `config/aiops/job_templates.yml`: `Lightwell // Build & Test` — CI build/test JT against Cloud Inventory using the Lightwell Demo project; attaches registry credential, `GitHub Status Token`, and `Lightwell Network Service Account`.
- `config/aiops/job_templates.yml`: `Lightwell // Deploy Prod` — production deploy JT targeting `env_prod` hosts; attaches registry credential and `GitHub Status Token`.
- `.cursor/rules/extra-vars-dict.mdc`: new rule scoped to `job_templates*.yml` / `workflow_job_templates*.yml` requiring `extra_vars` to always be a YAML mapping, never a string or block scalar.

### Fixed
- `.cursor/skills/cac-parser/resource-map.md`: documented that `extra_vars` must be a YAML dict when converting API payloads; drop `#`-prefixed comment lines that cannot appear as dict keys.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential | Lightwell Demo App Registry | Container registry auth for quay.io Lightwell demo app via Container Registry Auth File type | aiops | [🕵️](config/aiops/credentials.yml#L4-L9) |
| Job template | Lightwell // Build & Test | Build and test the Lightwell demo app on Cloud Inventory | aiops | [🕵️](config/aiops/job_templates.yml#L210-L226) |
| Job template | Lightwell // Deploy Prod | Deploy the Lightwell demo app to production (limit: env_prod) | aiops | [🕵️](config/aiops/job_templates.yml#L227-L244) |

## 2026-09-09 — Add container registry auth file credential type for auth.json injection

Adds a generic Container Registry Auth File credential type that materializes a standard `auth.json` (host + base64 `user:pass` auth token) and sets `REGISTRY_AUTH_FILE`, so any job template can authenticate to a container registry via Podman's `auth_file` param or other OCI-compliant tooling (Buildah, Skopeo, Docker) without registry-specific playbook logic. Named distinctly from AAP's built-in "Container Registry" credential type to avoid a naming collision. Takes a pre-encoded base64 auth token (rather than separate username/password) since AAP's credential injector renders templates in a sandboxed Jinja2 environment that has no `b64encode` filter.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential type | Container Registry Auth File | Injects auth.json for container registry authentication compatible with Podman, Buildah, Skopeo, and Docker. Sets REGISTRY_AUTH_FILE so tools discover the credentials automatically. | common | [🕵️](config/common/credential_types.yml#L247-L285) |

## 2026-09-09 — Add rhlw group and environment keyed group to AWS EC2 inventory source

Extends the AWS EC2 Instances inventory source with a static `rhlw` group for hosts whose `tags.Name` starts with `rhlw` and a new `env`-prefixed keyed group derived from `tags.environment`, improving host classification in Cloud Inventory.

### Changed
- `config/common/inventory_sources.yml`: added `rhlw` group filter and `tags.environment` keyed group to the AWS EC2 Instances source vars.

## 2026-08-28 — Add EDA rulebook activation refresh utility

Adds a standalone script to fully refresh an EDA rulebook activation after its project is updated — syncing the project, disabling the activation, detaching and rebuilding event stream mappings against the freshly synced rulebook, re-enabling, and validating startup — since `restart_on_project_update` alone only reloads rulebook logic and does not rebind event streams.

### Added
- `utils/refresh_eda_activation.py`: Python (stdlib-only) CLI that resolves a rulebook activation by name and runs the full 10-step refresh flow, handling the EDA API's dedicated enable/disable action endpoints and recomputing `source_mappings` (including `rulebook_hash`) against the synced rulebook.

### Changed
- `config/aiops/eda_rulebook_activations.yml`: set `restart_on_project_update: true` on all three existing activations so they auto-restart with fresh rulebook logic after a project sync.
- `.cursor/skills/eda-parser/SKILL.md`, `resource-map.md`, `key_ordering.md`: documented that `enabled` and `restart_on_project_update` are always explicit but track the live platform value when reconciling an existing activation (defaulting to `true` only for brand-new entries with no live reference); added `restart_on_project_update` to the canonical key order and cross-referenced `utils/refresh_eda_activation.py` for event stream rebinding.

## 2026-08-26 — Expand and refactor eda-parser skill

Adds a dedicated `key_ordering.md` and `api-reference.md` to the `eda-parser` skill, moves EDA key ordering out of the shared `cac-parser` doc, and extends `SKILL.md` with direct API export patterns so the agent can pull EDA resources itself rather than waiting for a pasted payload.

### Added
- `.cursor/skills/eda-parser/key_ordering.md`: EDA-only canonical key ordering (all seven resource types), extracted from `cac-parser/key_ordering.md` so the eda-parser skill is self-contained.
- `.cursor/skills/eda-parser/api-reference.md`: EDA API endpoint catalog — export patterns, auth, pagination, list vs retrieve, and dependency-first export order.

### Changed
- `.cursor/skills/eda-parser/SKILL.md`: updated all `key_ordering.md` references to point to the local copy; added "Exporting from the EDA API" section with quick export patterns and env-var prerequisites; added `api-reference.md` as required reading and an additional resource.
- `.cursor/skills/cac-parser/key_ordering.md`: removed EDA section (now lives in `eda-parser/key_ordering.md`).

## 2026-08-26 — Prevent agent write operations against AAP

Adds a project rule that prohibits agents from performing write operations against the Ansible Automation Platform API via raw curl, MCP tools, or playbook execution, ensuring all changes are applied by humans via the configuration-as-code playbook.

### Added
- `.cursor/rules/aap-read-only.mdc`: Global rule enforcing read-only status for agents when interacting with AAP.

## 2026-08-25 — Add EDA parser skill

Adds a `.cursor/skills/eda-parser/` skill that mirrors cac-parser but is scoped to Event-Driven Ansible API resources, since no EDA MCP server is available in this workspace. Heuristics (ref-object/`_id` unwrap rules, `ansible.eda` module defaults, `source_mappings` decoding) were derived from the EDA OpenAPI spec before deleting it.

### Changed
- Added `.cursor/skills/eda-parser/SKILL.md` and `resource-map.md`, covering EDA projects, credentials, credential types, credential input sources, decision environments, event streams, and rulebook activations
- Added `eda_credential_types_*`, `eda_credential_input_sources_*`, and `eda_decision_environments_*` sections to `.cursor/skills/cac-parser/key_ordering.md`
- Added an "EDA Parser" nav entry under AI > Skills in `mkdocs.yml`

### Removed
- Deleted `.cursor/skills/eda-parser/openapi.spec.json` now that its heuristics are captured in the skill files

## 2026-08-25 — Move Support Analyzer to business domain

Moves existing Support Analyzer credential resources from the `aap` domain to `business` and codifies the project, job template, and schedule from the platform.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential type | Ansible Support Analyzer | LLM endpoint, Google Sheets, and Red Hat API settings | business | [🕵️](config/business/credential_types.yml#L33-L110) |
| Credential | Support Analyzer (zleblanc) | Staged vault secrets for LLM and Google integration | business | [🕵️](config/business/credentials.yml#L22-L37) |
| Project | Support Analyzer | SCM sync for the support case analyzer playbooks | business | [🕵️](config/business/projects.yml#L9-L14) |
| Job template | BPA // Support Case Analyzer | Automated summarization of open support cases | business | [🕵️](config/business/job_templates.yml#L21-L66) |
| Schedule | BPA // Support Case Analyzer // Weekly | Weekly Friday night run of the analyzer | business | [🕵️](config/business/schedules.yml#L8-L12) |

### Changed
- Updated `config/business/README.md` to include Support Analyzer resources in the domain summary.

### Removed
- `Ansible Support Analyzer` credential type and `Support Analyzer (zleblanc)` credential from the `aap` domain.

## 2026-08-21 — Fix OpenFlake workflow node credential overrides

The OpenFlake disk-space remediation workflow was applying successfully but never attaching the OpenFlake ServiceNow credential to its nodes, because `ansible.controller.workflow_job_template` only honors node-level credential/label/instance-group associations under `related` as `- name: X` dicts.

### Fixed
- Nested OpenFlake credential overrides under each ServiceNow-related node’s `related.credentials` (dict form) on [EDA // Remediation Workflow // Disk Space // OpenFlake](config/aiops/workflow_job_templates.yml#L71-L146)

### Changed
- Documented the workflow-node `related.credentials` / `labels` / `instance_groups` shape (and the silent top-level bare-string no-op) in the cac-parser skill and resource map

## 2026-08-21 — Publish Cursor skills and rules in MkDocs

Moves canonical key ordering into the cac-parser skill and adds an AI section to the docs site so skills and agent rules ship with GitHub Pages instead of living as a standalone `docs/` reference.

### Changed
- Moved `docs/key_ordering.md` into `.cursor/skills/cac-parser/` and updated skill / AGENTS.md references
- Added MkDocs `AI` nav: nested CaC Parser skill pages, plus CaC Schedules and Changelog; Rules auto-discovered from `.cursor/rules/*.mdc`
- Added `docs/mkdocs/gen_agent_pages.py` to render rule pages from `.mdc` frontmatter; hooks populate the Rules nav
- Noted in AGENTS.md that new skills need a manual `mkdocs.yml` nav entry (rules do not)

## 2026-08-20 — Add OpenFlake variant of disk space remediation workflow

Clones the EDA disk-space remediation workflow so its ServiceNow incident and enrichment steps run against the OpenFlake ServiceNow instance instead of West ServiceNow, letting either backend service the same remediation without duplicating the underlying job templates.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Workflow job template | EDA // Remediation Workflow // Disk Space // OpenFlake | Disk space remediation workflow using the OpenFlake credential for ServiceNow steps. | aiops | [🕵️](config/aiops/workflow_job_templates.yml#L71-L145) |

### Changed
- Enabled `ask_credential_on_launch` on `Service Now // Create Incident`, `Service Now // Update Incident`, `AIOps // Ticket Enrichment // RHEL`, and `EDA // Resize EBS Volume` so the new workflow's nodes can override their default `West ServiceNow (ven07621)` credential with `OpenFlake`.

## 2026-08-15 — Refactor domain selection to use extra-vars instead of tags

Decouple domain loading from Ansible tags to ensure resource-type tags (like `job_templates` or `credentials`)
compose correctly during dynamic inclusion. Domain inclusion is now controlled by the `domains` list and
`skip_common` boolean, while `--tags` remains reserved for filtering `dispatch` resource types.

### Changed
- `pb_aap_config.yml`: replaced tag-based domain inclusions with `when` conditions gated by the `domains` list and `skip_common` variable.
- Updated 85 files across `config/` folders to reflect the new `ansible-playbook` invocation pattern in READMEs and one-liner file headers.
- Updated `AGENTS.md`, `README.md`, and the `cac-parser` agent skill to reflect domain selection via extra-vars.

## 2026-08-15 — Add OpenFlake AWS provision and decommission CaC

AWS lifecycle demos that create or tear down EC2 instances and register or remove matching CMDB CIs in OpenFlake (ServiceNow-compatible), then sync inventory from the OpenFlake CMDB for patch and agent steps.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential | OpenFlake | for integrating with ServiceNow using servicenow.itsm collection | common | [🕵️](config/common/credentials.yml#L174-L181) |
| Inventory | OpenFlake Inventory | OpenFlake CMDB via servicenow.itsm.now inventory plugin | cloud | [🕵️](config/cloud/inventories.yml#L9-L13) |
| Inventory source | openflake.servicenow.itsm.now | SCM sync of OpenFlake CMDB hosts via servicenow.itsm.now | cloud | [🕵️](config/cloud/inventory_sources.yml#L24-L32) |
| Job template | OpenFlake // Create CIs | Create cmdb_ci_vm_instance items in OpenFlake | itsm | [🕵️](config/itsm/job_templates.yml#L68-L94) |
| | OpenFlake // Delete CIs | Delete cmdb_ci_vm_instance items in OpenFlake | itsm | [🕵️](config/itsm/job_templates.yml#L121-L146) |
| Workflow job template | AWS // Decommission Workflow // OpenFlake | AWS decommission using the OpenFlake ServiceNow credential | cloud | [🕵️](config/cloud/workflow_job_templates.yml#L51-L98) |
| | AWS // Provisioning Workflow // OpenFlake | AWS provisioning using the OpenFlake ServiceNow credential | cloud | [🕵️](config/cloud/workflow_job_templates.yml#L212-L325) |

### Secrets

| Component | Variable | Credential |
|-----------|----------|------------|
| Controller | controller_credential_servicenow_openflake | [OpenFlake](config/common/credentials.yml#L174-L181) |

## 2026-07-16 — Add Vault OIDC demo CaC to hashi

Zero Trust demo that authenticates against HashiCorp Vault via OIDC and issues an allow or deny credential token to AAP based on the org identity, using credential input sources to feed the looked-up client ID into the target credential.

### Resources

| Type | Name | Description | Domain | |
|------|------|-------------|--------|------------|
| Credential | Vault OIDC Allow | Generic token credential that receives the Vault OIDC allow-path client ID | hashi | [🕵️](config/hashi/credentials.yml#L119-L121) |
| | Vault OIDC Deny | Generic token credential that receives the Vault OIDC deny-path client ID | hashi | [🕵️](config/hashi/credentials.yml#L122-L124) |
| | Vault OIDC Lookup [Demo] | Vault lookup for OIDC integration | hashi | [🕵️](config/hashi/credentials.yml#L110-L118) |
| Credential input source | Vault OIDC Lookup [Demo] → Vault OIDC Allow | Feeds the Autodotes org client ID from Vault OIDC Lookup [Demo] into Vault OIDC Allow | hashi | [🕵️](config/hashi/credential_input_sources.yml#L4-L10) |
| | Vault OIDC Lookup [Demo] → Vault OIDC Deny | Feeds the Default org client ID from Vault OIDC Lookup [Demo] into Vault OIDC Deny | hashi | [🕵️](config/hashi/credential_input_sources.yml#L11-L17) |
| Job template | Vault // OIDC // Demo | Demonstrate the Vault integration with AAP as an OIDC provider. Choose a credential based on expect… | hashi | [🕵️](config/hashi/job_templates.yml#L307-L318) |

### Changed
- Documented `credential_input_sources` in AGENTS.md resource-tag examples and the hashi README file table
- Added canonical key order and cac-parser resource map entries for credential input sources

### Fixed
- Restored corrupted machine credential name on `Terraform // HCP // AWS Web Demo Configure`

## 2026-07-16 — Document local venv and AAP env vars in README

Documents how to stand up a local development environment: creating a `.venv`, installing `ansible-core` and `collections/requirements.yml`, and setting the `AAP_*` API auth variables (plus optional `ANSIBLE_VAULT_PASSWORD_FILE`) needed to run playbooks against a live controller.

### Changed
- Apply examples assume vault is configured via env/`ansible.cfg`; document `--ask-vault-pass` / `--vault-password-file` as fallbacks

### Removed
- Controller export pointer from the README (still covered in `README_EXPORT.md`)

## 2026-07-16 — Refine docs breadcrumbs and var page presentation

Adds path-based navbar breadcrumbs (`ansible-cac / …`) that link to directory index pages, and Autodotes red (`#b31b1b`) accordion styling for the "Full definition" section on generated config var pages.

### Changed
- Default palette to dark mode; glass header only in slate, solid primary in light
- Compact heading spacing; brighter dark-mode section and side-nav headers
- Removed Home and the site title from the primary side nav (logo still links home)
- Full definition opens by default, has a TOC heading, and keeps YAML syntax highlighting
- Breadcrumb links match navbar text until hover (soft gold accent)
- Tightened Pygments highlight settings (`pygments_lang_class`, `inlinehilite`)
- Dropped obsolete export playbooks from the README tree diagram

## 2026-07-16 — Polish docs site chrome and side nav

Cleans up the docs site chrome: transparent sidebars with content-edge shadows, a frosted glass header effect, and a small script (`docs/mkdocs/assets/extra.js`) so side-nav scrollbars only appear while actively scrolling.

### Changed
- Replaced tinted/bordered sidebars with transparent chrome and left/right content shadows
- Applied a frosted glass effect to the Material header
- Dropped `navigation.expand` so nested side nav starts collapsed and only the active section opens

## 2026-07-16 — Auto-generate docs pages for domain config vars

Generates a docs page per `config/<domain>/*.yml` at build time (`docs/mkdocs/gen_var_pages.py` via `mkdocs-gen-files`) with the apply one-liner, variable name, resource summary table, and collapsible full YAML, discovering domains straight from `config/` (`docs/mkdocs/domains.py` / `hooks.py`) so nav and README links stay in sync with the repo layout.

### Changed
- Moved MkDocs hooks/assets under `docs/mkdocs/`
- Widened the content grid to 70rem and tinted/ bordered sidebars so nav and TOC read apart from main content
- Docs workflow installs `mkdocs-gen-files` and `pyyaml`, and rebuilds when `config/**` changes

## 2026-07-16 — Align docs site styling with Autodotes brand

Restyles the generated docs site to match autodotes.com: Dosis/Roboto Mono fonts and an Autodotes navy (`#001157` / `#002d62`), gold accent (`#e2c044`), soft background (`#faf9fe`) palette in `docs/mkdocs/assets/extra.css`.

## 2026-07-16 — Publish repo docs to GitHub Pages with MkDocs

Publishes this repo's READMEs and `docs/` as a GitHub Pages site: a `mkdocs.yml` Material theme config with Red Hat fonts/colors and the Autodotes logo, brand styling assets (`docs/mkdocs/assets/extra.css`, `logo.png`), and a `.github/workflows/docs.yml` workflow that builds and deploys on pushes to `main` (or manual dispatch).

## 2026-07-16 — Add ansible-lint pre-commit hook with production profile

Adds an `ansible-lint` pre-commit hook (v26.6.0, `ansible-core>=2.16`) running the `production` profile, with `yaml_extra_tags: ["!unsafe"]` support for credential type injectors, and fixes the lint violations the stricter profile surfaced across existing config files.

### Changed
- Bumped `.ansible-lint` profile from `shared` to `production`

### Fixed
- `yaml[line-length]` violations in `config/aap/job_templates.yml`, `config/networking/inventory_groups.yml`, `config/networking/workflow_job_templates.yml`, and `config/windows/credential_types.yml` using `>-` folded scalars
- `yaml[colons]` extra-space violation in `config/aiops/credentials.yml`
- Comment indentation in `config/linux/job_templates.yml`

## 2026-07-16 — Add cac-parser skill for API-to-CaC conversion

Adds a `.cursor/skills/cac-parser` agent skill that maps AAP API export payloads into the correct domain vars file, normalizes references, omits role/module defaults (`infra.aap_configuration` and `ansible.*`, tracked instead in a new `collections/requirements.yml`), and applies canonical key ordering.

### Removed
- `filter_plugins/core.py` export/normalize filters (no longer part of the apply path)

## 2026-07-16 — Standardize config YAML key ordering

Defines a canonical key order (identity fields first, then classification, behavior, and complex nested structures last) for every config variable type, backed by a `docs/key_ordering.md` reference and a one-time `scripts/reorder_keys.py` helper, then reorders existing `config/` entries to match.

### Changed
- Reordered keys on list entries in domain config YAML so ordering is consistent within and across domains (properties unchanged; order only)

## 2026-07-16 — Reorganize CaC into domain folders with wildcard vars

Restructures Configuration as Code from flat `controller/`, `eda/`, `hub/`, and `platform/` trees into logical `config/<domain>/` folders merged via `dispatch_include_wildcard_vars`, applied through a single tag-driven `pb_aap_config.yml` (common always-on, domains opt-in via `never`) instead of per-component playbooks, with `AGENTS.md` and per-domain/`config/` READMEs documenting the new placement rules, wildcard naming, and apply conventions (including var-file one-liner comments for resource-scoped applies).

### Domains

- [common](config/common/README.md) — Platform fundamentals and multi-domain shared resources.
- [cloud](config/cloud/README.md) — AWS, Azure, GCP, VMware.
- [networking](config/networking/README.md) — Cisco, Palo Alto, Summit Connect.
- [linux](config/linux/README.md) — Linux/RHEL management and patching.
- [windows](config/windows/README.md) — Windows, AD, Proxmox.
- [hashi](config/hashi/README.md) — HashiCorp Terraform/HCP and Vault.
- [aiops](config/aiops/README.md) — AIOps + Event-Driven Ansible.
- [itsm](config/itsm/README.md) — ServiceNow ITSM, OpenFlake CMDB, and Selenium demos.
- [apps](config/apps/README.md) — SSL/ACME, Kasa, CyberArk, policy demos.
- [aap](config/aap/README.md) — AAP self-management and EE builds.
- [hub](config/hub/README.md) — Private Automation Hub.

### Changed
- Merged HashiCorp Terraform/HCP and Vault resources into the `hashi` domain
- Updated root README, export docs, and ansible-lint to target `config/`

### Removed
- `pb_controller_cac.yml`, `pb_eda_cac.yml`, and `pb_platform_cac.yml`
