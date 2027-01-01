# Proposal

## Why

Operators need a repeatable way to bring up a VM from a manually prepared Proxmox template. A shared inventory can also describe devices that will never be provisioned through Proxmox.

## What Changes

- Add Go Task commands backed by a Python project run through Labkit's uv.
- List and validate all nodes in one extensible, read-only inventory.
- Initialize and edit local SOPS files with age. Commit placeholder examples and keep credentials outside Git.
- Create a named VM through the token-authenticated API, apply host defaults and overrides, and verify key-based SSH access.
- Leave image downloads and template preparation to the operator. Defer guest configuration, pyinfra deployments, DNS, LXC creation and agent integration.

## Capabilities

### New Capabilities

- `node-inventory` covers shared node descriptions, validation and identity.
- `homelab-secrets` covers encrypted operator credentials and example files.
- `proxmox-vm-provisioning` covers creation, conflict handling and SSH readiness.

### Modified Capabilities

## Impact

Extend the root Taskfile and Git ignore rules. Add Python dependencies and lockfile, inventory, examples and operator instructions. Use the existing Labkit commands, local OpenSSH and Proxmox REST API. Provisioning consumes storage and starts a VM on the selected host.
