# Configuration domains

AAP Configuration as Code is split into **domain** folders under `config/`. Shared definitions live in [`common/`](./common/README.md). Every other domain depends only on itself plus `common` (no cross-domain definitions).

Apply with [`pb_aap_config.yml`](../pb_aap_config.yml) from the repository root. Wildcard variable suffixes (e.g. `controller_templates_cloud`) are merged by `infra.aap_configuration.dispatch` when `dispatch_include_wildcard_vars: true`. Domains are selected with the `domains` extra-var (comma-separated string or list) — resource-type tags (`job_templates`, `credentials`, …) remain a separate, composable filtering layer applied via `--tags`.

## Domains

| Domain | `domains` value | Description |
|--------|------------------|-------------|
| [common](./common/README.md) | n/a — loaded by default, skip with `skip_common=true` | Platform fundamentals and multi-domain shared resources |
| [cloud](./cloud/README.md) | `cloud` | AWS, Azure, GCP, VMware |
| [networking](./networking/README.md) | `networking` | Cisco, Palo Alto, Summit Connect |
| [linux](./linux/README.md) | `linux` | Linux/RHEL management and patching |
| [windows](./windows/README.md) | `windows` | Windows, AD, Proxmox |
| [security](./security/README.md) | `security` | HashiCorp Terraform/HCP, Vault, and Zero Trust |
| [aiops](./aiops/README.md) | `aiops` | AIOps + Event-Driven Ansible |
| [business](./business/README.md) | `business` | Business process automation (BPA) |
| [itsm](./itsm/README.md) | `itsm` | ServiceNow ITSM, OpenFlake CMDB, and Selenium demos |
| [apps](./apps/README.md) | `apps` | SSL/ACME, Kasa, CyberArk, policy demos |
| [aap](./aap/README.md) | `aap` | AAP self-management and EE builds |
| [hub](./hub/README.md) | `hub` | Private Automation Hub |

## Quick examples

Add `--ask-vault-pass` or `--vault-password-file <path>` when vaulted secrets in `vars/` or an optional `config/<domain>/vault.yml` are required for the resources you are applying.

```bash
# common only
ansible-playbook pb_aap_config.yml

# common + one domain
ansible-playbook pb_aap_config.yml -e "domains=networking"

# common + domain, single resource type
ansible-playbook pb_aap_config.yml -e "domains=networking" --tags job_templates

# everything
ansible-playbook pb_aap_config.yml \
  -e "domains=cloud,networking,linux,windows,security,aiops,business,itsm,apps,aap,hub"
```

Each domain README lists the files in that folder and the exact commands to scope to a single file. Each YAML var file also has a matching one-liner comment at the top.
