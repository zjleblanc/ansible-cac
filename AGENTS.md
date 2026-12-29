# Agent instructions — ansible-cac

This repository is Ansible Automation Platform (AAP) Configuration as Code. Configuration is applied with `infra.aap_configuration.dispatch` and **wildcard vars** so the same resource type can be split across domain folders.

Prefer [README.md](./README.md) and [config/README.md](./config/README.md) for human-oriented usage. This file is for agents editing or extending the repo.

## Mental model

```text
config/<domain>/*.yml  →  include_vars (when domain in `domains` list)  →  dispatch_include_wildcard_vars: true
                                                                          merges controller_*_<suffix> → controller_*
```

- Domains are **logical product areas**, not AAP components (controller vs hub vs eda).
- `config/common/` holds fundamentals and anything referenced by **more than one** domain.
- Each other domain depends only on **itself + common**. No cross-domain references to definitions that live in another domain folder.
- Entry playbook: [`pb_aap_config.yml`](./pb_aap_config.yml).
- Domain selection uses the `domains` extra-var (list or comma-separated string) plus `skip_common`, **not** Ansible tags — see [Applying configuration](#applying-configuration). Ansible tags are reserved for **resource types** (`job_templates`, `credentials`, …) so they compose cleanly with any domain selection.

## Domains

| Folder | `domains` value | Contents |
|--------|-----------------|----------|
| `common` | n/a — loaded by default, omit with `skip_common=true` | Orgs, users, teams, authenticators, EEs, labels, notifications, multi-domain projects/credentials/inventories/sources |
| `cloud` | `cloud` | AWS / Azure / GCP / VMware exclusive resources |
| `networking` | `networking` | Cisco / Palo Alto / Summit Connect |
| `linux` | `linux` | Linux/RHEL, lockdown, satellite-related exclusive resources |
| `windows` | `windows` | Windows / AD / Proxmox exclusive resources |
| `security` | `security` | HashiCorp Terraform / HCP / Vault + Zero Trust |
| `aiops` | `aiops` | EDA controller JTs/workflows + EDA component vars (`eda_*_aiops`) |
| `business` | `business` | Business process automation (BPA) |
| `itsm` | `itsm` | ServiceNow / OpenFlake ITSM + Selenium JTs (deps usually in common) |
| `apps` | `apps` | SSL/ACME, Kasa, CyberArk, policy demos |
| `aap` | `aap` | AAP self-mgmt, EE builds, PAH sync templates |
| `hub` | `hub` | Private Automation Hub (`hub_*` / `ah_*` vars) |

Domain docs:

- [config/README.md](./config/README.md) — index of domains with short descriptions and links
- `config/<domain>/README.md` — how to apply that domain and file-scoped examples

## Wildcard variable naming (required)

Every list variable **must** use a domain suffix matching the folder:

```yaml
# ansible-playbook pb_aap_config.yml -e "domains=cloud" -e "skip_common=true" --tags job_templates
---
controller_templates_cloud:
  - name: AWS // Create VM
    ...
```

Dispatch merges `controller_templates_cloud` + `controller_templates_networking` + … into `controller_templates`.

Use the same pattern for other resource keys, for example:

- `controller_projects_<domain>`
- `controller_credentials_<domain>`
- `controller_credential_types_<domain>`
- `controller_inventories_<domain>`
- `controller_inventory_sources_<domain>`
- `controller_groups_<domain>`
- `controller_workflows_<domain>`
- `controller_schedules_<domain>`
- `aap_organizations_common`, `gateway_authenticators_common`, …
- `eda_projects_aiops`, `eda_credentials_aiops`, …
- `hub_ee_registries_hub`, `ah_groups_hub`, …

Do **not** define the unsuffixed base list (e.g. `controller_templates:`) in config files when using wildcards.

## Key ordering (required)

Every list entry under a config variable must follow the canonical key order for its resource type.
The full specification with per-type orderings is in [`.cursor/skills/cac-parser/key_ordering.md`](./.cursor/skills/cac-parser/key_ordering.md).

The general principle: **identity first** (`name`, `organization`, `description`), then type/classification,
then behavioral config, then complex nested structures last (e.g. `survey_spec`, `workflow_nodes`, `inputs`, `injectors`).

## Domain labels (required)

Labelable Controller resources — **job templates**, **workflow job templates**, and **inventories** — must carry
exactly **one** domain label matching their `config/<domain>/` folder. Definitions live in
[`config/common/labels.yml`](./config/common/labels.yml).

| Domain folder | Label name |
|---------------|------------|
| `cloud` | `Cloud` |
| `networking` | `Network` |
| `linux` | `Linux` |
| `windows` | `Windows` |
| `security` | `Security` |
| `aiops` | `AIOps` |
| `itsm` | `ITSM` (OpenFlake-named resources use `OpenFlake` instead) |
| `apps` | `Apps` |
| `aap` | `AAP` |

Rules:

- **Replace** any existing / API-exported labels with the single domain label (do not keep `Demo`, `AWS`, `HCP`, etc. alongside it).
- **Do not** label objects in `config/common/` with a domain label. There is no `Common` label.
- **`hub`** has no Controller JT/workflow/inventory vars; skip domain labels there.
- When adding a **new** domain, add its label to `config/common/labels.yml` (Autodotes org unless another org is required) before referencing it.
- If the domain label is missing from `labels.yml`, add it there (merge with existing entries; do not duplicate).
- **Exception — cross-domain integration labels:** `ITSM` and `OpenFlake` may additionally be applied *alongside* another domain's label (e.g. `Cloud`) on job templates/workflows in other domains that directly integrate with ServiceNow/OpenFlake (such as the `cloud` provisioning/decommission workflows). Use `ITSM` for generic ServiceNow integration and `OpenFlake` for OpenFlake-specific variants.
- **Exception — security specialty labels:** In `config/security/`, always apply the `Security` domain label. Additionally apply `Hashi` only on resources clearly related to HashiCorp Vault or Terraform/HCP, and `Zero Trust` on Zero Trust work. Both specialty labels may appear together when both apply (e.g. Vault OIDC Zero Trust demos).

Example:

```yaml
controller_templates_cloud:
  - name: AWS // Create VM
    organization: Autodotes
    labels:
      - Cloud
    project: Cloud Mgmt
    ...
```

## Placement rules (no cross-dependencies)

Before adding or moving a resource, ask: **is this definition referenced by job templates / workflows / inventory sources in more than one domain?**

| Answer | Place in |
|--------|----------|
| Yes (2+ domains) | `config/common/` with `_common` suffix |
| No (one domain only) | That domain folder with `_<domain>` suffix |

Examples of common (shared) definitions:

- Projects used by multiple domains (e.g. Cloud Mgmt, Linux Mgmt, Windows Mgmt, Autodotes)
- Credentials used across domains (e.g. Controller Credential, West ServiceNow, AWS Sandbox, machine SSH keys)
- Inventories used across domains (e.g. Autodotes Lab, Cloud Inventory)

Examples of domain-local definitions:

- Network Mgmt project → `networking`
- Terraform Mgmt project → `security`
- HashiCorp Vault credentials / Vault // job templates → `security`
- Zero Trust project / OIDC demos → `security`
- Event-Driven Demos project → `aiops`

**Schedules are not global.** A schedule belongs in the same domain as the job template (or workflow) it targets (`unified_job_template`).

**Inventory sources / groups** belong with the inventory they attach to (or in `common` if that inventory is shared). Prefer keeping groups next to the domain that owns the use case when the inventory itself is shared (e.g. Proxmox groups under `windows`).

## Var file one-liners (required)

Every YAML var file under `config/` must start with a comment one-liner for applying that file’s resource type.

**Domain files** (not `common`):

```yaml
# ansible-playbook pb_aap_config.yml -e "domains=<domain>" -e "skip_common=true" --tags <resource_tag>
```

**Common files**:

```yaml
# ansible-playbook pb_aap_config.yml --tags <resource_tag>
```

Rules:

- Do **not** put `--ask-vault-pass` on var-file one-liners. Domain / config READMEs may mention vault flags as optional.
- `-e "skip_common=true"` on domain file one-liners skips loading `config/common` for that scoped run (common `include_vars` runs by default; `skip_common` opts out).
- Keep the one-liner in sync when renaming files or changing resource tags.
- When adding/removing YAML files in a domain, update that domain’s `README.md` file table.

Resource tags match `infra.aap_configuration.dispatch` (examples: `projects`, `credentials`, `credential_input_sources`, `credential_types`, `job_templates`, `workflow_job_templates`, `inventories`, `inventory_sources`, `host_groups`, `schedules`, `organizations`, `users`, `teams`, `authenticators`, `authenticator_maps`, `execution_environments`, `labels`, `notification_templates`, EDA `project` / `credential` / `event_stream` / `rulebook_activation`, Hub `registries` / `repos` / `collectionremote`).

## Applying configuration

Domain selection is a **variable** (`domains`), not an Ansible tag — this lets it compose freely with resource
tags without the two colliding. `common` loads by default; set `skip_common=true` to omit it.

```bash
# common only
ansible-playbook pb_aap_config.yml

# common + one domain
ansible-playbook pb_aap_config.yml -e "domains=networking"

# common + multiple domains (comma-separated string, or -e '{"domains": ["networking","cloud"]}')
ansible-playbook pb_aap_config.yml -e "domains=networking,cloud"

# domain file scope (matches var-file one-liners): one domain, no common, one resource type
ansible-playbook pb_aap_config.yml -e "domains=networking" -e "skip_common=true" --tags job_templates

# compose domain + resource tags (common still loaded)
ansible-playbook pb_aap_config.yml -e "domains=networking" --tags projects,credentials
```

Vault is optional at the CLI: add `--ask-vault-pass` or `--vault-password-file <path>` when vaulted files are required.

Secrets load in two layers (both optional at the domain layer):

1. **Global** — `vars/controller_secrets.yml`, `vars/eda_secrets.yml`, `vars/platform_secrets.yml` (always attempted).
2. **Domain** — `config/<domain>/vault.yml` when that domain is in `selected_domains`; `config/common/vault.yml` when common is not skipped. Missing files are skipped. Variable names use `<domain>_var_<name>` (e.g. `business_var_tracker_notifications`, `common_var_example`). Document placeholders in the matching `vault.redacted.yml` (committed; mock values only).

Two independent apply layers:

1. **Domain selection** (`domains` var + `skip_common`) — which folders’ vars (and optional `vault.yml`) are loaded.
2. **Resource tags** (`--tags`) — which `infra.aap_configuration.dispatch` roles actually run (`projects`, `credentials`, `job_templates`, …). With no `--tags` passed, every dispatch role runs for whatever vars got loaded.

Every `include_vars` task in `pb_aap_config.yml` (secrets, domain vaults, common, each domain) is tagged `always` so it is
unaffected by `--tags`/`--skip-tags` filtering; only the `when:` condition on `domains`/`skip_common` decides
whether it runs. `dispatch` itself is also tagged `always` so it always executes after vars are loaded — it's the
sub-roles `dispatch` includes internally (one per resource type) that resource tags filter.

## Adding a new resource (checklist)

1. Choose the correct domain (or `common` if shared).
2. Add the object to the matching file under `config/<domain>/`, using the suffixed variable name.
3. Ensure the file has the correct one-liner comment at the top (see above).
4. Ensure any **referenced** project, credential, credential type, inventory, EE, and label already exist in that domain or in `common`.
5. If a dependency is missing and would be used only here, add it in the same domain. If other domains already need it, put the definition in `common` instead of duplicating.
6. For labelable resources (job templates, workflows, inventories) outside `common`, set `labels` to exactly the domain label (see **Domain labels**). Ensure that label exists in `config/common/labels.yml`.
7. Do not put secrets in resource config YAML. Reference vaulted vars from `vars/*_secrets.yml` (shared; typically `controller_credential_*` / `eda_credential_*`) or `config/<domain>/vault.yml` (domain-local; always `<domain>_var_<name>`). Document new vars in the matching `*_secrets.redacted.yml` / `vault.redacted.yml` with mock placeholders only. Never commit real `*secrets.yml` or `vault.yml` files.
8. If you add a **new domain folder**:
   - Add an `include_vars` task in `pb_aap_config.yml` with `when: "'<domain>' in selected_domains"` and `tags: always`
   - Add the domain label to `config/common/labels.yml`
   - Add `config/<domain>/README.md` (apply instructions + file table)
   - Link it from [config/README.md](./config/README.md)
9. If you add/remove a YAML file in an existing domain, update that domain’s README file table.

## What not to do

- Do not reintroduce flat `controller/`, `eda/`, `hub/`, `platform/` layouts or component-specific apply playbooks as the primary path; use `config/` + `pb_aap_config.yml`.
- Do not put a shared project/credential/inventory only in one domain if another domain’s templates reference it by name — that creates a silent apply-order / missing-object dependency. Move the definition to `common`.
- Do not invent or hardcode secret values; use `{{ controller_credential_* }}` / `{{ <domain>_var_* }}` (or the appropriate vault var) and document new vars in the matching `*_secrets.redacted.yml` or domain `vault.redacted.yml`.
- Do not omit or drift var-file one-liners / domain README tables when changing config layout.
- Do not leave labelable domain objects without their domain label, keep multi-label leftovers from exports, or invent a `Common` label.
- Do not edit the plan file under `.cursor/plans/` unless the user asks.

## Related files

- [`pb_aap_config.yml`](./pb_aap_config.yml) — apply playbook
- [`config/README.md`](./config/README.md) — domain index
- [`config/<domain>/README.md`](./config/README.md) — per-domain apply docs
- [`config/common/labels.yml`](./config/common/labels.yml) — domain label definitions
- [`README.md`](./README.md) — repo overview
- [`README_EXPORT.md`](./README_EXPORT.md) — export/normalize into CaC
- [`.cursor/skills/cac-parser/SKILL.md`](./.cursor/skills/cac-parser/SKILL.md) — API payload → CaC conversion (includes domain labels)
- [`.cursor/skills/cac-parser/key_ordering.md`](./.cursor/skills/cac-parser/key_ordering.md) — canonical key order per resource type
- [`.cursor/skills/`](./.cursor/skills/) — agent skills (cac-parser, eda-parser, hub-parser, cac-schedules, changelog). Unlike `.mdc` rules, skill `.md` files are **not** auto-discovered by the docs site — when adding a new skill (or a new doc page inside an existing skill), manually add a nav entry under `AI > Skills` in [`mkdocs.yml`](./mkdocs.yml).
- [`.cursor/skills/hub-parser/SKILL.md`](./.cursor/skills/hub-parser/SKILL.md) — Hub/Galaxy/Pulp API → `config/hub/` (no Hub MCP; collection namespaces are not CaC)
- [`.cursor/rules/`](./.cursor/rules/) — always/auto-attached agent rules. New `.mdc` rules are auto-discovered into `AI > Rules` by [`docs/mkdocs/hooks.py`](./docs/mkdocs/hooks.py) — no manual nav edit needed.
- [`scripts/migrate_to_wildcard_config.py`](./scripts/migrate_to_wildcard_config.py) — one-time migration reference (historical)
- [redhat-cop/aap_configuration_template](https://github.com/redhat-cop/aap_configuration_template) — upstream pattern for wildcard vars + `dispatch_include_wildcard_vars`
