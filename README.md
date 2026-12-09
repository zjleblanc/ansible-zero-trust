# ansible-zero-trust

## Playbooks

| Playbook | View Details |
| --- | --- |
| Setup Vault (Podman) | [`pb_setup_vault_podman.yml`](playbooks/pb_setup_vault_podman.yml) |
| Setup Vault (RPM) | [`pb_setup_vault_rpm.yml`](playbooks/pb_setup_vault_rpm.yml) |
| Setup Vault (Kubernetes/OpenShift) | [`pb_setup_vault_k8s.yml`](playbooks/pb_setup_vault_k8s.yml) |
| Uninstall Vault | [`pb_uninstall_vault.yml`](playbooks/pb_uninstall_vault.yml) |
| Setup Cloudflare Tunnel | [`pb_setup_cloudflare_tunnel.yml`](playbooks/pb_setup_cloudflare_tunnel.yml) |
| Uninstall Cloudflare Tunnel | [`pb_uninstall_cloudflare_tunnel.yml`](playbooks/pb_uninstall_cloudflare_tunnel.yml) |
| Demo OIDC | [`pb_demo_oidc.yml`](playbooks/pb_demo_oidc.yml) |
| PQC discovery report | [`pb_pqc_discovery.yml`](playbooks/pb_pqc_discovery.yml) |

### PQC discovery report

Runs the same scan → CBOM → multi-profile qualification flow as `pqc.ansible.discover_and_qualify`, using collection roles/modules/templates. Requires `pqc.ansible` on `collections_path` (this repo uses `./collections`).

`pqc.ansible` 1.0.0’s `qualify_profile` resolves profile ids via `__file__` inside Ansible’s module zip, which does not ship `profiles/`. This playbook passes absolute profile YAML paths to avoid that bug until a fixed collection release.

From the repository root it writes under [`playbooks/reports/`](playbooks/reports/) (gitignored):

| Output | Path |
| --- | --- |
| Fleet HTML | `playbooks/reports/profile-report.html` |
| Fleet JSON | `playbooks/reports/profile-report.json` |
| Per-host CBOMs | `playbooks/reports/<host>.cbom.json` |
| Per-profile decisions | `playbooks/reports/profiles/<profile>/<host>.json` |

Example:

```bash
ansible-playbook playbooks/pb_pqc_discovery.yml -i inventory/pqc.local.yml
```

Optional extra vars: `-e pqc_profiles=nist-ir-8547,bsi-tr-02102-1`, `-e pqc_as_of=2036-01-01`, `-e pqc_report_dir=/path`.

## Collection

| Content | View Details |
| --- | --- |
| `demo.zero_trust` | [`README`](collections/ansible_collections/demo/zero_trust/README.md) |
| └─ Role: `vault` | [`README`](collections/ansible_collections/demo/zero_trust/roles/vault/README.md) |
| └─ Role: `cloudflare` | [`README`](collections/ansible_collections/demo/zero_trust/roles/cloudflare/README.md) |
