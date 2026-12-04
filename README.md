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

Runs `pqc.ansible.crypto_posture_snapshot` against the inventory and writes a single static HTML readiness report to [`playbooks/reports/pqc-readiness.html`](playbooks/reports/pqc-readiness.html).

Templates and helpers:

| Content | View Details |
| --- | --- |
| Report template | [`pqc_readiness.html.j2`](playbooks/templates/pqc_readiness.html.j2) |
| Assessment macros | [`pqc_macros.j2`](playbooks/templates/pqc_macros.j2) |
| `pqc_crypto_reports` filter | [`filter_plugins/common.py`](playbooks/filter_plugins/common.py) |

Example:

```bash
ansible-playbook playbooks/pb_pqc_discovery.yml -i inventory/pqc.local.yml
```

## Collection

| Content | View Details |
| --- | --- |
| `demo.zero_trust` | [`README`](collections/ansible_collections/demo/zero_trust/README.md) |
| └─ Role: `vault` | [`README`](collections/ansible_collections/demo/zero_trust/roles/vault/README.md) |
| └─ Role: `cloudflare` | [`README`](collections/ansible_collections/demo/zero_trust/roles/cloudflare/README.md) |
