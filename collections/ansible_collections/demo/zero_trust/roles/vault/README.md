# demo.zero_trust.vault

Install, initialize, and configure HashiCorp Vault via discrete task entry points — RPM or Podman Quadlet on EL hosts, or Helm on Kubernetes/OpenShift. Supports AAP OIDC JWT workload identity, KV secrets, and userpass auth.

Invoke with `include_role` and `tasks_from` — do not call the role without selecting an entry point.

```yaml
- name: Run vault install
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: install_rpm
```

Typical host setup sequence:

1. `configure_host` — copy TLS material and open the firewall port
2. `install_rpm` **or** `install_podman` — install and start Vault
3. `init_vault` — initialize, unseal, and report status
4. `configure_jwt_auth` — enable JWT auth for AAP OIDC (optional)
5. `configure_kv_engine` — enable KV v2 and seed sample secrets (optional)
6. `configure_userpass_auth` — enable userpass and create users (optional)

For Kubernetes/OpenShift, use `install_k8s` instead of steps 1–2 (and skip `init_vault` when Helm chart dev mode is enabled — the default). Repo playbook: `playbooks/pb_setup_vault_k8s.yml`.

Uninstall with `uninstall`, setting `vault_deployment_type` (`rpm`, `podman`, or `k8s`) to match how Vault was installed.

## Requirements

- Ansible 2.14+
- Target: EL 8 or EL 9 (host installs); Kubernetes/OpenShift cluster access for `install_k8s`
- For `configure_host` / host `uninstall`: `firewalld` on the target
- For `install_podman` / Podman uninstall: Podman with systemd Quadlet support; `containers.podman` collection
- For `install_k8s` / Kubernetes uninstall: `kubernetes.core` collection; `kubectl` or `oc` and a valid kubeconfig; Helm CLI available to the controller
- For TLS (host installs): certificate and key available on the controller (and/or already on the host)
- For `configure_jwt_auth`: AAP OIDC discovery URL (`vault_jwt_oidc_discovery_url`)
- For rootless `install_podman` / uninstall: `loginctl`/`systemd-logind` on the target (used to enable lingering for `vault_podman_user`)

## Rootful vs. Rootless Podman

By default (`vault_podman_rootless: true`), Vault runs as a **rootless** Podman Quadlet owned by `vault_podman_user` (defaults to `ansible_user`). Setting `vault_podman_rootless: false` switches to a **rootful** Quadlet under `/etc/containers/systemd/` managed at the `system` scope:

| Concern | Rootless (default) | Rootful |
| --- | --- | --- |
| Quadlet path | `~{{ vault_podman_user }}/.config/containers/systemd/` | `/etc/containers/systemd/` |
| systemd scope | `user` (requires `loginctl enable-linger`, handled automatically) | `system` |
| User namespace | `UserNS=keep-id` maps container uid/gid 100 to `vault_podman_user` so host volumes are writable | default mapping; host dirs owned by uid/gid 100 |
| `AddCapability=IPC_LOCK` | omitted (Vault already runs with `disable_mlock = true`, so this is safe) | set |
| `[Install] WantedBy` | `default.target` | `multi-user.target default.target` |

`uninstall` (with `vault_deployment_type: podman`) removes the Quadlet unit from the same location `install_podman` would have used, so `vault_podman_rootless` and `vault_podman_user` must be set the same way for both install and uninstall.

## Role Variables

Defaults live in `defaults/main/` (split by concern). Entry-point requirements are defined in `meta/argument_specs.yml`.

### Shared defaults

| Variable | Default | Description |
| --- | --- | --- |
| `vault_port` | `"8200"` | TCP port Vault listens on |
| `vault_tls_enabled` | `true` | Whether TLS is enabled for Vault |
| `vault_storage_path` | `/opt/vault/data` | Host path for Vault file storage |
| `vault_config_path` | `/opt/vault/config` | Host path for Vault configuration |
| `vault_no_log` | `true` | Suppress sensitive task output |
| `vault_addr` | derived | `http(s)://{{ vault_fqdn }}:{{ vault_port }}` (host installs); for `k8s`, set to the external URL |
| `vault_tls_cert_dest` | `/opt/vault/tls/fullchain_{{ vault_fqdn }}.pem` | Destination path for the TLS certificate |
| `vault_tls_key_dest` | `/opt/vault/tls/{{ vault_fqdn }}.key` | Destination path for the TLS private key |

### Podman defaults

| Variable | Default | Description |
| --- | --- | --- |
| `vault_container_name` | `vault` | Podman container / Quadlet unit name |
| `vault_container_image` | `registry.connect.redhat.com/hashicorp/vault:latest` | Container image reference |
| `vault_container_uid` | `"100"` | UID owning Vault data inside the container |
| `vault_container_gid` | `"100"` | GID owning Vault data inside the container |
| `vault_container_storage_path` | `/vault/data` | In-container path for Vault file storage |
| `vault_container_config_path` | `/vault/config` | In-container path for Vault configuration |
| `vault_container_tls_dir` | `/vault/tls` | In-container directory for TLS material |
| `vault_podman_network` | `""` | Podman network to join (e.g. shared with `demo.zero_trust.cloudflare`); empty disables custom networking |
| `vault_podman_rootless` | `true` | Run Vault as a rootless Podman Quadlet under `vault_podman_user` (set `false` for rootful) |
| `vault_podman_user` | `{{ ansible_user }}` | User account that owns the rootless Podman Quadlet when `vault_podman_rootless` is true |

### Kubernetes defaults

| Variable | Default | Description |
| --- | --- | --- |
| `vault_k8s_namespace` | `vault` | Kubernetes namespace for the Vault release |
| `vault_k8s_release_name` | `vault` | Helm release name |
| `vault_k8s_helm_repo_name` | `hashicorp` | Name of the Helm repository to add |
| `vault_k8s_helm_repo_url` | `https://helm.releases.hashicorp.com` | URL of the Helm repository to add |
| `vault_k8s_helm_chart` | `hashicorp/vault` | Helm chart reference |
| `vault_k8s_helm_timeout` | `5m0s` | Helm wait timeout |
| `vault_k8s_dev_mode` | `true` | Deploy in Helm chart "dev" mode (already initialized/unsealed) |
| `vault_k8s_dev_root_token` | `root` | Root token when `vault_k8s_dev_mode` is true |
| `vault_k8s_route_enabled` | `true` | Create an OpenShift Route for external access |
| `vault_k8s_cluster_base_url` | derived | Cluster base domain (`cluster.example.com`); on OpenShift derived by stripping `apps.` from the ingress domain |
| `vault_k8s_route_host` | derived | OpenShift Route hostname; defaults to `{{ vault_k8s_release_name }}.apps.{{ base }}` |
| `vault_k8s_url` | derived | External Vault URL; defaults to `https://{{ vault_k8s_route_host }}` |
| `vault_k8s_pod_name` | `vault-0` | Pod name used for `kubectl`/`oc` exec `vault_cli` |
| `vault_k8s_cli` | `oc` | CLI binary for remote `vault_cli` (`oc` or `kubectl`) |
| `vault_k8s_wait_retries` | `30` | Retries while waiting for the Vault pod to become ready |
| `vault_k8s_wait_delay` | `10` | Delay in seconds between pod readiness polls |
| `vault_k8s_health_retries` | `12` | Retries while verifying Vault HTTP health |
| `vault_k8s_health_delay` | `5` | Delay in seconds between Vault health checks |

Variables without defaults (set in inventory/playbook as needed):

- `vault_fqdn` (required for host installs; for `k8s`, derived from the cluster base / Route / `vault_k8s_url` hostname)
- `vault_tls_cert_src` / `vault_tls_key_src`
- `vault_registry` / `vault_registry_username` / `vault_registry_password`
- `vault_cli` / `vault_cli_addr` (normally set by `install_rpm`, `install_podman`, or `install_k8s`)
- `vault_token` (optional; set by `init_vault`, `install_k8s` in dev mode, or loaded from `init_data.json`)
- `vault_jwt_oidc_discovery_url` (required for `configure_jwt_auth`)
- `vault_k8s_kubeconfig` (optional kubeconfig path for `kubernetes.core` modules)

---

## AAP JWT claims preview

When AAP authenticates to Vault with OIDC workload identity, Vault receives a JWT whose claims describe the job that requested the token. The role ships an example payload at `files/aap_claims.example.json`:

```json
{
    "jti": "12345678-90ab-cdef-0808-aabbccddeeff",
    "iss": "https://app.ansible.com/o",
    "aud": "https://vault.example.com:8200",
    "iat": 1234567890,
    "exp": 1234567890,
    "sub": "workload_type:aap_controller_automation_job:organization:my-org:job_template:my-template",
    "aap_controller_job_id": "42",
    "aap_controller_job_name": "Deploy Web Server",
    "aap_controller_job_type": "run",
    "aap_controller_launch_type": "manual",
    "aap_controller_playbook_name": "deploy.yml",
    "aap_controller_launched_by_name": "alice",
    "aap_controller_launched_by_id": "7",
    "aap_controller_organization_name": "Default",
    "aap_controller_organization_id": "1",
    "aap_controller_inventory_name": "Production Inventory",
    "aap_controller_inventory_id": "5",
    "aap_controller_execution_environment_name": "Default EE",
    "aap_controller_execution_environment_id": "3",
    "aap_controller_project_name": "Infrastructure Project",
    "aap_controller_project_id": "17",
    "aap_controller_job_template_name": "Deploy Template",
    "aap_controller_job_template_id": "21",
    "aap_controller_unified_job_template_name": "Unified Deploy Template",
    "aap_controller_unified_job_template_id": "55",
    "aap_controller_instance_group_name": "Group 1",
    "aap_controller_instance_group_id": "9"
}
```

How `configure_jwt_auth` uses these claims by default:

| Claim / field | Vault usage |
| --- | --- |
| `sub` | `user_claim` for JWT roles |
| `aud` | Must match `vault_jwt_bound_audiences` (defaults to `vault_addr`) |
| `aap_controller_organization_name` | `bound_claims` on roles (default orgs via `vault_jwt_bound_claims_organization`: `Default`, `Autodotes`) |
| `aap_controller_organization_name` → `org` | Dynamic role `claim_mappings` for templated secret paths |
| `aap_controller_job_template_name` → `job_template` | Dynamic role `claim_mappings` (available for policy templates) |

With the example claims above and default `vault_jwt_policies` / `vault_jwt_roles`:

- **Static role** (`aap-role-static` → `aap-policy-static`): grants read on `secret/data/aap/*` when the org is allowed
- **Dynamic role** (`aap-role-dynamic` → `aap-policy-dynamic`): grants read on `secret/data/aap/{{ identity.entity.aliases.<jwt-accessor>.metadata.org }}/*` — for org `Default`, that resolves under `secret/data/aap/Default/*`

---

## Sample playbooks

Repo playbooks under `playbooks/` wrap the role for common flows. Targets default to the `vault` inventory group (`_hosts` override supported).

### Setup

One playbook per deployment type — each lists its entry-point sequence explicitly (no `vault_install_type` selector):

| Playbook | Inventory example | Sequence |
| --- | --- | --- |
| `pb_setup_vault_podman.yml` | `vault-podman.example.yml` | `configure_host` → `install_podman` → `init_vault` → configure\* |
| `pb_setup_vault_rpm.yml` | `vault-rpm.example.yml` | `configure_host` → `install_rpm` → `init_vault` → configure\* |
| `pb_setup_vault_k8s.yml` | `vault-k8s.example.yml` | `install_k8s` → (`init_vault` when `vault_k8s_dev_mode` is false) → configure\* |

```yaml
---
# playbooks/pb_setup_vault_podman.yml (rpm / k8s are the same shape)
- name: Setup Vault (Podman)
  hosts: "{{ _hosts | default('vault') }}"

  tasks:
    - name: Run demo.zero_trust.vault
      loop:
        - configure_host
        - install_podman
        - init_vault
        - configure_jwt_auth
        - configure_kv_engine
        - configure_userpass_auth
      loop_control:
        loop_var: function
        label: "{{ function }}"
      ansible.builtin.include_role:
        name: demo.zero_trust.vault
        tasks_from: "{{ function }}"
```

Run (example):

```bash
ansible-playbook -i inventory/vault-podman.example.yml playbooks/pb_setup_vault_podman.yml
ansible-playbook -i inventory/vault-rpm.example.yml playbooks/pb_setup_vault_rpm.yml
ansible-playbook -i inventory/vault-k8s.example.yml playbooks/pb_setup_vault_k8s.yml
```

**Expected outcome**

| Step | Result |
| --- | --- |
| `configure_host` | TLS cert/key copied (when sources set); firewalld opens `vault_port` (host installs) |
| `install_podman` / `install_rpm` / `install_k8s` | Vault running; `vault_cli` / `vault_cli_addr` set (`install_k8s` also sets `vault_token` in dev mode) |
| `init_vault` | Vault initialized (or existing init reloaded); unsealed; `{{ vault_storage_path }}/init_data.json` present; status printed (omit for k8s Helm chart dev mode) |
| `configure_jwt_auth` | `jwt/` auth enabled; OIDC discovery configured; policies from `vault_jwt_policies` and roles from `vault_jwt_roles` created |
| `configure_kv_engine` | KV v2 mounted at `secret/`; sample secrets seeded under `secret/data/aap/...` |
| `configure_userpass_auth` | `userpass/` enabled; admin/user policies written; users from `files/vault_users.json` created; auto-generated passwords saved to `{{ vault_storage_path }}/userpass_credentials.json` when needed |

Inventory must supply `vault_jwt_oidc_discovery_url`. Host installs (`podman` / `rpm`) also need `vault_fqdn`; TLS source paths are required when copying certs in `configure_host`. For `k8s` on OpenShift, `vault_k8s_cluster_base_url` and derived Route host / `vault_fqdn` / `vault_addr` / `vault_k8s_url` are set automatically (override with `vault_k8s_cluster_base_url`, `vault_k8s_route_host`, or `vault_k8s_url`).

### Uninstall

```yaml
---
- name: Vault Uninstall
  hosts: "{{ _hosts | default('vault') }}"

  tasks:
    - name: Uninstall Vault
      ansible.builtin.include_role:
        name: demo.zero_trust.vault
        tasks_from: uninstall
```

Run (example):

```bash
ansible-playbook -i inventory/local.yml playbooks/pb_uninstall_vault.yml -e vault_deployment_type=podman
```

**Expected outcome**

- Based on `vault_deployment_type`, stops services and removes the package (`rpm`), Quadlet/container/image (`podman`), or uninstalls the Helm release / Route / namespace (`k8s`)
- For host installs: removes TLS material (when enabled), `vault_storage_path`, `vault_config_path`, and the firewalld port rule
- Host / cluster no longer runs Vault; init data and generated credentials under storage are deleted

---

## Entry points

### `configure_host`

Copy TLS certs and configure firewall for Vault.

| Option | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `vault_port` | `str` | yes | `"8200"` | TCP port Vault listens on (also opened in firewalld) |
| `vault_tls_enabled` | `bool` | yes | `true` | Whether TLS is enabled for Vault |
| `vault_tls_cert_dest` | `path` | no | see shared defaults | Destination path for the TLS certificate on the host |
| `vault_tls_key_dest` | `path` | no | see shared defaults | Destination path for the TLS private key on the host |
| `vault_tls_cert_src` | `path` | no | — | Controller-side path to the TLS certificate to copy |
| `vault_tls_key_src` | `path` | no | — | Controller-side path to the TLS private key to copy |

TLS files are copied only when `vault_tls_enabled` is true and both `vault_tls_cert_src` and `vault_tls_key_src` are defined.

```yaml
- name: Configure host for Vault
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: configure_host
  vars:
    vault_tls_cert_src: "{{ playbook_dir }}/files/vault.crt"
    vault_tls_key_src: "{{ playbook_dir }}/files/vault.key"
```

### `install_rpm`

Install Vault via the HashiCorp RPM repository.

| Option | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `vault_fqdn` | `str` | no | — | Fully qualified domain name for Vault |
| `vault_port` | `str` | yes | `"8200"` | TCP port Vault listens on |
| `vault_storage_path` | `path` | yes | `/opt/vault/data` | Host path for Vault file storage |
| `vault_tls_enabled` | `bool` | yes | `true` | Whether TLS is enabled for Vault |
| `vault_tls_cert_dest` | `path` | no | see shared defaults | Destination path for the TLS certificate on the host |
| `vault_tls_key_dest` | `path` | no | see shared defaults | Destination path for the TLS private key on the host |

Sets `vault_cli` and `vault_cli_addr` for subsequent entry points.

```yaml
- name: Install Vault via RPM
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: install_rpm
  vars:
    vault_fqdn: vault.example.com
```

### `install_podman`

Install Vault via Podman Quadlet.

| Option | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `vault_port` | `str` | yes | `"8200"` | TCP port Vault listens on |
| `vault_storage_path` | `path` | yes | `/opt/vault/data` | Host path for Vault file storage |
| `vault_config_path` | `path` | yes | `/opt/vault/config` | Host path for Vault configuration |
| `vault_tls_enabled` | `bool` | yes | `true` | Whether TLS is enabled for Vault |
| `vault_tls_cert_dest` | `path` | no | see shared defaults | Destination path for the TLS certificate on the host |
| `vault_tls_key_dest` | `path` | no | see shared defaults | Destination path for the TLS private key on the host |
| `vault_container_image` | `str` | yes | see defaults | Container image reference for Vault |
| `vault_container_name` | `str` | yes | `vault` | Podman container / Quadlet unit name |
| `vault_container_uid` | `str` | yes | `"100"` | UID owning Vault data inside the container |
| `vault_container_gid` | `str` | yes | `"100"` | GID owning Vault data inside the container |
| `vault_container_storage_path` | `path` | yes | `/vault/data` | In-container path for Vault file storage |
| `vault_container_config_path` | `path` | yes | `/vault/config` | In-container path for Vault configuration |
| `vault_container_tls_dir` | `path` | no | `/vault/tls` | In-container directory for TLS material |
| `vault_no_log` | `bool` | no | `true` | Suppress sensitive task output |
| `vault_registry` | `str` | no | — | Container registry hostname for authenticated pulls |
| `vault_registry_username` | `str` | no | — | Username for container registry authentication |
| `vault_registry_password` | `str` | no | — | Password for container registry authentication |
| `vault_podman_network` | `str` | no | `""` | Podman network to join; empty disables custom networking |
| `vault_podman_rootless` | `bool` | no | `true` | Run Vault as a rootless Podman Quadlet under `vault_podman_user` (set `false` for rootful) |
| `vault_podman_user` | `str` | no | `ansible_user` | User account that owns the rootless Podman Quadlet when `vault_podman_rootless` is true |

If either registry username or password is set, both must be provided (and optionally `vault_registry`). Sets `vault_cli` and `vault_cli_addr` for subsequent entry points.

```yaml
- name: Install Vault via Podman
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: install_podman
  vars:
    vault_registry_username: "{{ vault_pull_user }}"
    vault_registry_password: "{{ vault_pull_password }}"
```

To share a Podman network with `demo.zero_trust.cloudflare` so cloudflared can reach Vault by container name (see the [cloudflare role README](../cloudflare/README.md) for the tunnel side):

```yaml
- name: Install Vault via Podman on a shared network
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: install_podman
  vars:
    vault_podman_network: zt-network
```

Rootless is the default. To force a rootful (system-wide) Quadlet:

```yaml
- name: Install Vault via rootful Podman
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: install_podman
  vars:
    vault_podman_rootless: false
```

### `install_k8s`

> Based on the Kubernetes deployment approach from
> [l3acon/aap-vault](https://github.com/l3acon/aap-vault) by
> [@l3acon](https://github.com/l3acon).

Deploy Vault on Kubernetes/OpenShift via the HashiCorp Helm chart. Creates the namespace, adds the Helm repo, installs the release, optionally creates an OpenShift Route, waits for the pod, and verifies HTTP health.

On OpenShift, the role discovers the cluster ingress domain (`config.openshift.io/v1` `Ingress/cluster`) and stores the cluster base as `vault_k8s_cluster_base_url` (strips a leading `apps.`, e.g. `apps.cluster.example.com` → `cluster.example.com`) when unset. From that base it derives `vault_k8s_route_host` (`{{ vault_k8s_release_name }}.apps.{{ base }}`), `vault_k8s_url` (`https://...`), `vault_fqdn`, and `vault_addr` (external HTTPS URL, not `:8200`) for health checks, CLI address, and JWT audiences. Set `vault_k8s_cluster_base_url: cluster.example.com` explicitly on non-OpenShift clusters (or override any derived value).

| Option | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `vault_port` | `str` | yes | `"8200"` | TCP port Vault listens on inside the pod |
| `vault_storage_path` | `path` | yes | `/opt/vault/data` | Host path where `init_data.json` is written |
| `vault_no_log` | `bool` | no | `true` | Suppress sensitive task output |
| `vault_k8s_namespace` | `str` | no | `vault` | Kubernetes namespace for the Vault release |
| `vault_k8s_release_name` | `str` | no | `vault` | Helm release name |
| `vault_k8s_helm_repo_name` | `str` | no | `hashicorp` | Name of the Helm repository to add |
| `vault_k8s_helm_repo_url` | `str` | no | HashiCorp Helm URL | URL of the Helm repository to add |
| `vault_k8s_helm_chart` | `str` | no | `hashicorp/vault` | Helm chart reference |
| `vault_k8s_helm_timeout` | `str` | no | `5m0s` | Helm wait timeout |
| `vault_k8s_dev_mode` | `bool` | no | `true` | Helm chart "dev" mode (already initialized/unsealed); skip `init_vault` |
| `vault_k8s_dev_root_token` | `str` | no | `root` | Root token when `vault_k8s_dev_mode` is true |
| `vault_k8s_route_enabled` | `bool` | no | `true` | Create an OpenShift Route for external access |
| `vault_k8s_cluster_base_url` | `str` | no | derived | Cluster base domain (`cluster.example.com`; OpenShift strips `apps.` from ingress domain) |
| `vault_k8s_route_host` | `str` | no | derived | OpenShift Route hostname (`release.apps.base` when unset) |
| `vault_k8s_url` | `str` | no | derived | External Vault URL for health checks, `vault_cli_addr`, and `vault_addr` |
| `vault_k8s_pod_name` | `str` | no | `vault-0` | Pod name for `kubectl`/`oc` exec |
| `vault_k8s_cli` | `str` | no | `oc` | CLI binary (`oc` or `kubectl`) |
| `vault_k8s_kubeconfig` | `path` | no | — | Optional kubeconfig path |
| `vault_k8s_wait_retries` / `vault_k8s_wait_delay` | `int` | no | `30` / `10` | Pod readiness polling |
| `vault_k8s_health_retries` / `vault_k8s_health_delay` | `int` | no | `12` / `5` | HTTP health polling |

Sets `vault_cli` (via `kubectl`/`oc` exec into the pod), `vault_cli_addr` / `vault_addr` (external URL), `vault_fqdn` when unset, and in dev mode also `vault_token` plus a synthetic `init_data.json` for downstream entry points.

```yaml
- name: Install Vault on OpenShift (dev mode, auto cluster base URL)
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: install_k8s
```

Set the cluster base domain (derives Route host / Vault URL / FQDN):

```yaml
- name: Install Vault with an explicit cluster base domain
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: install_k8s
  vars:
    vault_k8s_cluster_base_url: cluster.example.com
```

Disable the OpenShift Route and supply your own Ingress / URL:

```yaml
- name: Install Vault without an OpenShift Route
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: install_k8s
  vars:
    vault_k8s_route_enabled: false
    vault_k8s_cluster_base_url: cluster.example.com
    # or: vault_k8s_url: https://vault.example.com
```

Production-like (non-dev) deploy — run `init_vault` afterward:

```yaml
- name: Install Vault on Kubernetes (non-dev)
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: install_k8s
  vars:
    vault_k8s_dev_mode: false

- name: Initialize Vault
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: init_vault
```

### `init_vault`

Initialize, unseal, and report Vault status. Idempotent: skips init when already initialized and reloads `init_data.json`.

| Option | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `vault_cli` | `str` | yes | set by install | Vault CLI invocation (binary, `podman exec`, or `kubectl`/`oc` exec wrapper) |
| `vault_cli_addr` | `str` | yes | set by install | `VAULT_ADDR` value for CLI operations |
| `vault_storage_path` | `path` | yes | `/opt/vault/data` | Host path where `init_data.json` is written |
| `vault_no_log` | `bool` | no | `true` | Suppress sensitive task output |

Writes initialization output to `{{ vault_storage_path }}/init_data.json` and sets `vault_token` from `root_token` when unset. Prefer running after `install_rpm` or `install_podman`, or after `install_k8s` when `vault_k8s_dev_mode` is false. Skip when using Helm chart dev mode (already initialized).

```yaml
- name: Initialize Vault
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: init_vault
```

### `configure_jwt_auth`

Enable JWT auth for AAP OIDC workload identity. Policies are defined in `vault_jwt_policies` and attached to typed roles in `vault_jwt_roles`.

| Option | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `vault_cli` / `vault_cli_addr` | `str` | yes | set by install | Vault CLI invocation and address |
| `vault_token` | `str` | no | from init | Root/admin token; optional if `init_data.json` exists |
| `vault_storage_path` | `path` | yes | `/opt/vault/data` | Host path for token lookup |
| `vault_jwt_oidc_discovery_url` | `str` | yes | — | AAP OIDC discovery URL (AAP base URL with `/o` suffix) |
| `vault_jwt_oidc_discovery_ca_pem` | `path` | no | — | Controller-side CA PEM for AAP TLS discovery |
| `vault_jwt_bound_audiences` | `list` | no | `[vault_addr]` | Audiences accepted by JWT roles |
| `vault_jwt_bound_claims_organization` | `list` | no | `Default`, `Autodotes` | Org allow-list used by default role `bound_claims` |
| `vault_jwt_policies` | `list` | no | static + dynamic sample | Policies to create; each entry has `name` and `paths` (`path`, optional `capabilities`). Paths may use `JWT_ACCESSOR` and `[[ ]]` identity-template placeholders |
| `vault_jwt_roles` | `list` | no | static + dynamic sample | JWT roles to create; each entry has `type` (`static`\|`dynamic`), `role_name`, `policies` (policy names), `bound_claims`; dynamic roles also need `claim_mappings` |

```yaml
- name: Configure JWT auth for AAP
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: configure_jwt_auth
  vars:
    vault_jwt_oidc_discovery_url: https://aap.example.com/o
    vault_jwt_policies:
      - name: aap-policy-static
        paths:
          - path: secret/data/aap/*
            capabilities:
              - read
      - name: aap-policy-dynamic
        paths:
          - path: "secret/data/aap/[[identity.entity.aliases.JWT_ACCESSOR.metadata.org]]/*"
            capabilities:
              - read
    vault_jwt_roles:
      - type: static
        role_name: aap-role-static
        policies:
          - aap-policy-static
        bound_claims:
          aap_controller_organization_name:
            - Default
      - type: dynamic
        role_name: aap-role-dynamic
        policies:
          - aap-policy-dynamic
        bound_claims:
          aap_controller_organization_name:
            - Default
        claim_mappings:
          aap_controller_organization_name: org
          aap_controller_job_template_name: job_template
```

### `configure_kv_engine`

Enable the KV secrets engine and seed sample secrets for e2e testing (paths align with JWT policies).

| Option | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `vault_cli` / `vault_cli_addr` | `str` | yes | set by install | Vault CLI invocation and address |
| `vault_token` | `str` | no | from init | Root/admin token; optional if `init_data.json` exists |
| `vault_kv_engine_path` | `str` | no | `secret` | Mount path for the KV engine |
| `vault_kv_engine_version` | `str` | no | `"2"` | KV version (`1` or `2`) |
| `vault_kv_sample_secrets` | `list` | no | see defaults | List of `{path, data}` secrets to seed |

Default sample secrets:

- `secret/data/aap/Default/ansible-sa`
- `secret/data/aap/Autodotes/autodotes-sa`

```yaml
- name: Configure KV engine
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: configure_kv_engine
```

### `configure_userpass_auth`

Enable userpass auth and create users from a JSON config under `files/` (default `vault_users.json`).

| Option | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `vault_cli` / `vault_cli_addr` | `str` | yes | set by install | Vault CLI invocation and address |
| `vault_token` | `str` | no | from init | Root/admin token; optional if `init_data.json` exists |
| `vault_userpass_users_file` | `str` | no | `vault_users.json` | Filename under role `files/` |
| `vault_userpass_credentials_file` | `str` | no | `userpass_credentials.json` | Filename under `vault_storage_path` for generated passwords |
| `vault_userpass_admin_policy_name` | `str` | no | `admin-policy` | Policy for `role: admin` |
| `vault_userpass_user_policy_name` | `str` | no | `user-policy` | Policy for `role: user` |
| `vault_userpass_user_secret_path` | `str` | no | `secret/data/*` | KV data path for user policy |
| `vault_userpass_user_secret_metadata_path` | `str` | no | `secret/metadata/*` | KV metadata path for user policy |
| `vault_userpass_password_length` | `int` | no | `24` | Length of auto-generated passwords |
| `vault_userpass_password_chars` | `str` | no | `ascii_letters,digits` | Character classes for generated passwords |

Each user entry needs `username` and `role` (`admin` or `user`). Omit `password` to auto-generate one.

```yaml
- name: Configure userpass auth
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: configure_userpass_auth
```

### `uninstall`

Remove Vault services, packages/images, Helm release/Route/namespace, TLS material, storage/config directories, and the firewall rule (host installs only) for the deployment type given in `vault_deployment_type`.

| Option | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `vault_deployment_type` | `str` | yes | — | Deployment type to uninstall: `rpm`, `podman`, or `k8s` (must match how Vault was installed) |
| `vault_port` | `str` | yes | `"8200"` | TCP port to close in firewalld |
| `vault_tls_enabled` | `bool` | yes | `true` | Whether TLS material should be removed |
| `vault_tls_cert_dest` / `vault_tls_key_dest` | `path` | no | see shared defaults | TLS paths to remove |
| `vault_storage_path` | `path` | yes | `/opt/vault/data` | Host storage directory to remove |
| `vault_config_path` | `path` | yes | `/opt/vault/config` | Host config directory to remove |
| `vault_container_name` | `str` | yes | `vault` | Quadlet/container name to remove (`podman`) |
| `vault_container_image` | `str` | yes | see defaults | Container image to remove (`podman`) |
| `vault_podman_network` | `str` | no | `""` | Podman network to remove during cleanup; empty skips network removal |
| `vault_podman_rootless` | `bool` | no | `true` | Whether Vault was deployed as a rootless Podman Quadlet (must match install-time value) |
| `vault_podman_user` | `str` | no | `ansible_user` | User account that owns the rootless Podman Quadlet when `vault_podman_rootless` is true |
| `vault_k8s_namespace` | `str` | no | `vault` | Namespace to remove (`k8s`) |
| `vault_k8s_release_name` | `str` | no | `vault` | Helm release name to uninstall (`k8s`) |
| `vault_k8s_route_enabled` | `bool` | no | `true` | Whether an OpenShift Route should be removed (`k8s`) |
| `vault_k8s_helm_timeout` | `str` | no | `5m0s` | Helm wait timeout when uninstalling (`k8s`) |
| `vault_k8s_kubeconfig` | `path` | no | — | Optional kubeconfig path (`k8s`) |

```yaml
- name: Uninstall Vault
  vars:
    vault_deployment_type: podman
  ansible.builtin.include_role:
    name: demo.zero_trust.vault
    tasks_from: uninstall
```

## License

GPL-3.0-or-later

## Author

Zachary LeBlanc
