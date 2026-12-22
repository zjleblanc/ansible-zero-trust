# Changelog

## 2026-12-22 — Log decoded JWT claims in SPIRE demo playbook

### Changed

- `pb_demo_spire.yml` decodes the JWT SVID payload and includes claims in the metadata debug output alongside SPIFFE ID and token length
- Dropped numeric prefixes from task names

## 2026-12-21 — Add SPIRE EE socket and JWT SVID demo playbook

### Added

- `pb_demo_spire.yml` verifies the SPIRE agent socket and binary inside an execution environment, fetches a JWT SVID for the Vault audience, and prints SPIFFE ID plus token length without logging the raw token

## 2026-12-07 — Route PQC discovery through pqc.ansible profile reports

### Changed

- `pb_pqc_discovery.yml` runs the collection scan → CBOM → multi-profile qualification flow and writes fleet reports to `playbooks/reports/profile-report.html` / `.json` instead of a custom readiness dashboard
- Qualifies against absolute `profiles/*.yml` paths so `qualify_profile` works around a `pqc.ansible` 1.0.0 bug (`collection_root()` points inside the module zip, which omits `profiles/`)
- README documents the new report paths, the collection bug workaround, and optional `pqc_profiles` / `pqc_as_of` / `pqc_report_dir` overrides

### Removed

- Custom `pqc_readiness.html.j2`, `pqc_macros.j2`, and `pqc_crypto_reports` filter plugin
- Stale `pqc-readiness.html` and `pqc-report.example.html` generated copies
- `ansible.cfg` `filter_plugins` path (no longer needed)

## 2026-12-04 — Attribute PQC report sources in the hero

### Added

- `playbooks/reports/pqc-report.example.html` — anonymized demo copy of the readiness report for sharing without live host data

### Changed

- PQC readiness report hero shows last scan beside the title and credits data collection (`nmartins0611/pqc.ansible`) and visualization (`zjleblanc/ansible-zero-trust` / `pb_pqc_discovery.yml`) instead of host count and fleet risk in the meta line

## 2026-12-04 — Add single-file PQC readiness HTML report

### Added

- `pb_pqc_discovery.yml` runs `pqc.ansible.crypto_posture_snapshot` and renders one Red Hat–styled static report to `playbooks/reports/pqc-readiness.html`
- `pqc_crypto_reports` filter plugin gathers each host’s `pqc_crypto_report` in one pass for the template
- Jinja templates assess library ML-KEM readiness, SSH key exchange, TLS listeners, and identities; include a 0–10 risk score, fleet overview donuts, sticky assessment legend, and a paginated clickable inventory (5 hosts per page) that drives the host detail panel

### Changed

- `.gitignore` ignores `inventory/*local.yml` so local discovery inventories (for example `pqc.local.yml`) stay out of git
- `ansible.cfg` registers `playbooks/filter_plugins` so discovery filters load from the repo root

## 2026-12-03 — Make Vault JWT auth list-driven for policies and roles

### Changed

- `configure_jwt_auth` replaces flat static/dynamic JWT variables with `vault_jwt_policies` (name + paths/capabilities) and typed `vault_jwt_roles` (roles reference policies by name; dynamic roles carry `claim_mappings`)
- Unified `vault_jwt_policy.hcl.j2` renders each policy’s paths with optional `JWT_ACCESSOR` / `[[ ]]` identity-template rewriting; removed the separate static and templated policy templates
- Argument specs and Vault role README document the new lists and defaults
- `pb_setup_vault_podman.yml` loops over `vault_setup_tasks` so install steps can be toggled without editing the task loop

## 2026-10-04 — Fix rootless Podman volume permissions and Ansible local tmp

### Fixed

- Rootless Podman Quadlet startup failures caused by SELinux relabeling errors (`lsetxattr: operation not permitted`); `vault` role tasks (`configure_host`, `init_vault`) now explicitly set `owner` and `group` to `vault_podman_user` for TLS certificates and initialization data stored in `/opt/vault`.
- Added `local_tmp` and `remote_tmp` to `ansible.cfg` to prevent permission errors (`[Errno 1] Operation not permitted`) when running Ansible in restricted environments where default tmp paths are unavailable.

## 2026-09-23 — Add uninstall scope to Cloudflare Tunnel playbook

### Added

- `cloudflare_uninstall_scope` variable to `pb_uninstall_cloudflare_tunnel.yml` (default `all`), allowing targeted cleanup of `local` Podman artifacts or `remote` Cloudflare API resources

### Changed

- `pb_uninstall_cloudflare_tunnel.yml` loads secrets only when the scope includes remote operations, preventing unnecessary Vault decryption prompts for local-only uninstalls
- Reformatted comments in `ansible.cfg` for better readability

## 2026-08-24 — Skip Podman install on rpm-ostree hosts

### Changed

- `cloudflare` role `install_podman` now probes `/run/ostree-booted` before attempting package installation; the `ansible.builtin.package` task is skipped on immutable OS deployments (RHEL CoreOS, RHEL for Edge, Fedora CoreOS) where Podman is pre-installed in the base image and `dnf`/`yum` cannot write to the read-only root filesystem

## 2026-08-24 — Restructure Cloudflare Access variable to nest policies under apps

### Changed

- `cloudflare_access_policies` renamed to `cloudflare_access_apps`; each entry now carries a `name` (the Cloudflare app display name), `hostname`, and a `policies` list — enabling multiple access policies per application
- `configure_access_policy.yml` rewritten as the app-level handler (find/create app, set ID, refresh, list existing policies, then loop over `policies`)
- Per-policy CRUD (assert fields, find existing, build body, create/update) extracted to new `configure_access_policy_entry.yml`
- `configure_access_apply.yml`, `configure_access.yml`, `destroy_access_app.yml`, and `destroy_tunnel.yml` updated to use the `cloudflare_access_apps` / `cloudflare_access_app` loop variable throughout
- `defaults/main/access.yml` default variable and inline example updated to the new shape
- `argument_specs.yml` updated for both `configure_access` and `destroy_tunnel` entry points
- `inventory/local.yml` restructured: `vault`, `openflake`, and `portal` hosts now use `cloudflare_access_apps` with descriptive app names (`Vault Secret Store`, `OpenFlake Data Platform`, `Ansible Automation Portal`) and policies nested beneath them

### Migration

Rename `cloudflare_access_policies` to `cloudflare_access_apps` in inventory/vars, move `hostname` to the app level, and nest existing policy fields under a `policies` key.

## 2026-08-03 — Require vault_deployment_type for uninstall

### Changed

- Vault `uninstall` no longer auto-detects RPM, Podman, or Helm installs; callers must set required `vault_deployment_type` (`rpm`, `podman`, or `k8s`)
- Uninstall paths are grouped into blocks per deployment type (plus host TLS/firewall cleanup) instead of repeating install-detection conditionals on every task
- Argument specs, Vault role README, and `pb_uninstall_vault.yml` document the required deployment type

## 2026-07-31 — Fix Vault k8s CLI environment injection

### Fixed

- `oc`/`kubectl exec` no longer use unsupported `--env` flags; Vault address, skip-verify, and token are passed through the in-pod `env` command so JWT/KV/userpass configure tasks can reach the Vault CLI in the pod
- `pb_setup_vault_k8s.yml` interpolates `_vault_*_tasks` so the role loop receives flattened task names instead of literal variable names

### Changed

- Define `vault_cli_base` once and set `vault_cli` from it in a follow-up `set_fact`, keeping a pristine base for token injection across repeated `set_vault_cli_context` includes

## 2026-07-31 — Split Vault setup playbooks and simplify k8s defaults

### Added

- Separate setup playbooks per deployment type: `pb_setup_vault_podman.yml`, `pb_setup_vault_rpm.yml`, and `pb_setup_vault_k8s.yml` (k8s still inserts `init_vault` when `vault_k8s_dev_mode` is false)
- `vault_k8s_cluster_base_url` with OpenShift Ingress discovery and derivation of Route host, `vault_k8s_url`, `vault_fqdn`, and `vault_addr`
- `vault_k8s_image_repository` (default `docker.io/hashicorp/vault`) and optional `vault_k8s_image_tag` for Helm server image overrides

### Changed

- Removed the unified `pb_setup_vault.yml` / `vault_install_type` selector in favor of explicit per-path playbooks and matching example inventories
- Example inventories target the `vault` group and drop `vault_install_type`; docs (README, Vault role README, BLOG, DRAFT) updated accordingly

### Fixed

- OpenShift short-name image pulls no longer resolve `hashicorp/vault` through `registry.connect.redhat.com` (ImagePullBackOff); Helm values pin a fully qualified `docker.io` repository

## 2026-07-30 — Add path-specific Vault example inventories

### Added

- Example inventories for each Vault install path: `vault-podman.example.yml`, `vault-rpm.example.yml`, and `vault-k8s.example.yml`

### Changed

- Renamed `vault_k8s_kubectl` to `vault_k8s_cli` and defaulted it to `oc` (set `kubectl` for plain Kubernetes)
- Replaced the generic `vault.example.yml` with the path-specific examples and documented them in the Vault README

## 2026-07-30 — Add Kubernetes Helm install path for Vault

### Added

- Vault role `install_k8s` entry point to deploy HashiCorp Vault on Kubernetes/OpenShift via Helm (dev mode by default, optional OpenShift Route)
- Helm values and Route templates, k8s defaults, and argument specs for the new install path
- Collection dependency on `kubernetes.core` (>=3.0.0) for Helm and Kubernetes modules
- Setup playbook `vault_install_type` selector (`podman` | `rpm` | `k8s`) that builds the install and configure task sequence

### Changed

- `set_vault_cli_context` and JWT/KV/userpass configure tasks support `kubectl`/`oc exec` vault CLI wrappers (inject `VAULT_TOKEN` via `--env`)
- Uninstall detects Helm releases and removes the Route, release, and namespace (host TLS/firewall cleanup stays RPM/Podman-only)
- Vault README documents the Kubernetes/OpenShift install and uninstall flow

## 2026-07-28 — Add Podman network and rootless Quadlet support

### Added

- Optional shared Podman network vars (`vault_podman_network`, `cloudflare_podman_network`) so Vault and cloudflared can reach each other by container name
- Rootless Podman Quadlet support for vault and cloudflare (`*_podman_rootless` defaults to `true`, `*_podman_user` defaults to `ansible_user`) with linger setup and user-scoped systemd
- Vault rootless `UserNS=keep-id` so host-owned volumes remain writable to the container vault user
- Shared `set_vault_cli_context` helper so init/configure tasks run `podman exec` as the rootless Podman user
- Cloudflare tunnel ingress Jinja template (`tunnel_ingress.json.j2`) that emits valid JSON, including custom `originRequest` merged with `no_tls_verify`

### Changed

- Vault and cloudflare install/uninstall paths use computed become/`become_user`/systemd scope for rootful vs rootless deployments
- `configure_hostnames` builds ingress rules via `lookup('ansible.builtin.template')` instead of inline set_fact loops

### Fixed

- Rootless Vault CLI tasks no longer run `podman exec` as root (which could not see the user container)
- Custom `originRequest` settings from inventory are preserved in tunnel ingress configuration
- Prefer `ansible_facts.getent_passwd` over deprecated top-level `getent_passwd` injection

## 2026-07-28 — Add Cloudflare tunnel uninstall and destroy support

### Added

- Cloudflare role `uninstall_podman` entry point to stop the Quadlet service and remove the unit, container, Podman secret, and optionally the image
- Cloudflare role `destroy_tunnel` entry point to delete Access apps, DNS CNAME records, and soft-delete the tunnel via the Cloudflare API
- End-to-end playbook `playbooks/pb_uninstall_cloudflare_tunnel.yml` with independent local and remote cleanup steps
- Default `cloudflare_uninstall_remove_image` and argument specs for the new entry points

## 2026-07-22 — Apply preferred Ansible task key order across roles

### Changed

- Reordered vault and cloudflare role tasks and related playbooks to match `AGENTS.md` key order (`name`, `when`, `loop`, `loop_control`, misc, `vars`, then module)
- Ordered module parameters with `name` / `description` / `state` first, then remaining keys alphabetically
- Added missing `loop_control.label` values on loops that lacked them (no other functional changes)

## 2026-07-22 — Add Cloudflare Tunnel role and setup playbook

### Added

- `demo.zero_trust.cloudflare` role with discrete entry points: `create_tunnel`, `install_podman`, `configure_hostnames`, `configure_access`
- End-to-end playbook `playbooks/pb_setup_cloudflare_tunnel.yml`
- Podman Quadlet deployment for `cloudflared` with tunnel token stored as a Podman secret (`TUNNEL_TOKEN` env injection)
- Public hostname ingress configuration via Cloudflare API and proxied CNAME records via `community.general.cloudflare_dns`
- Optional Cloudflare Access application/policy data model (`cloudflare_access_policies`)
- API token resolution: `CLOUDFLARE_API_TOKEN` env first, ansible-vault `vars/secrets.yml` fallback

### Changed

- Collection dependencies now include `community.general` (>=9.0.0) alongside `containers.podman`

## 2026-07-22 — Document preferred Ansible task key order for agents

### Added

- Preferred key order guidance in `AGENTS.md` for Ansible tasks (name, when, loop, vars, module params)

## 2026-07-14 — Forward VAULT_TOKEN into Podman vault CLI

### Fixed

- Podman `vault_cli` now passes `-e VAULT_TOKEN` so Ansible `environment: VAULT_TOKEN=...` reaches the vault CLI inside the container during JWT, userpass, and KV configure tasks

## 2026-07-14 — Add KV v2 secrets engine with sample secrets for e2e testing

### Added

- Vault role `configure_kv_engine` entry point that enables the KV v2 secrets engine and seeds sample secrets aligned with the static and dynamic JWT policy paths
- Uninstall playbook `playbooks/pb_uninstall_vault.yml` and local inventory `inventory/local.yml`
- Argument specs and defaults for KV engine path, version, and sample secrets list

### Changed

- `init_vault` is now idempotent — preflight status check skips init/unseal when already done, and re-reads saved `init_data.json` on subsequent runs
- Setup playbook defaults to `vault` host group and runs `configure_kv_engine` between JWT auth and userpass auth
- TLS cert/key destination defaults added to `configure_host`, `install_rpm`, and `install_podman` argument specs

## 2026-07-14 — Add Vault userpass auth from JSON users config

### Added

- Vault role `configure_userpass_auth` entry point that enables userpass auth, writes admin/user policies, and creates users from `files/vault_users.json`
- Auto-generated passwords (when omitted in config) are written to `{{ vault_storage_path }}/userpass_credentials.json`
- Admin policy (full access) and user policy (read policies and KV secrets) Jinja templates
- Argument specs and defaults for userpass users file, policy names, secret paths, and password generation

## 2026-07-14 — Add Vault JWT auth for AAP OIDC workload identity

### Added

- Vault role `configure_jwt_auth` entry point that enables JWT auth, configures AAP OIDC discovery, and creates static and dynamic JWT roles with matching policies (`aap-role-static` / `aap-policy-static`, `aap-role-dynamic` / `aap-policy-dynamic`)
- Static and templated Vault policy Jinja templates for JWT-bound secret paths
- Sample AAP workload identity claims reference under the vault role `files/` directory
- Argument specs and defaults for JWT OIDC discovery, bound audiences (via `vault_addr`), bound claims, and claim mappings

## 2026-07-14 — Add Vault uninstall and prefer Podman modules

### Added

- Vault role `uninstall` task entry point that auto-detects RPM or Podman installs, removes artifacts, and closes the firewall port
- Argument spec for the `uninstall` entry point
- `AGENTS.md` guidance to discover Ansible modules via `ansible-doc -t module -l` before using `command`/`shell`

### Changed

- Podman install and uninstall paths now use `containers.podman` modules (`podman_login`, `podman_image`, `podman_container`) instead of raw `command`
- Declare `containers.podman` as a collection dependency in `galaxy.yml`

## 2026-07-13 — Add demo.zero_trust collection with Vault role

### Added

- `demo.zero_trust` collection with Galaxy metadata, runtime requirements, and collection changelog
- `vault` role with discrete task entry points for host TLS/firewall setup, RPM install, Podman Quadlet install, and Vault init/unseal
- Setup playbook `playbooks/pb_setup_vault.yml` and vault-encrypted `playbooks/vars/secrets.yml`

### Changed

- Track the in-tree `demo.zero_trust` collection in git while still ignoring other locally installed collections
- Point ansible-lint at collection role tasks, run offline, and skip secrets files to avoid vault decrypt noise

### Removed

- Standalone `.yamllint.yml` in favor of ansible-lint’s YAML checks

## 2026-07-13 — Add project tooling and linting configuration

### Added

- Ansible configuration with Red Hat Automation Hub and Galaxy server list (`ansible.cfg`)
- Pre-commit hooks for trailing whitespace, YAML validation, and ansible-lint (`.pre-commit-config.yaml`)
- Ansible-lint production profile with FQCN enforcement and custom kind mappings (`.ansible-lint`)
- Yamllint rules for line length, truthy values, and octal handling (`.yamllint.yml`)
- EditorConfig for consistent formatting across editors (`.editorconfig`)
- Gitignore covering Ansible artifacts, Python, IDE files, Molecule, and local collections (`.gitignore`)
