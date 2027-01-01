# Design

## Context

The root Taskfile includes Labkit. Its launcher exposes uv, age, age-keygen and sops, while Git currently ignores everything under secrets except .gitkeep. The earlier homelab LXC client demonstrates pinned HTTPS and task polling with a fixed endpoint and .env credentials. VM creation needs per-host settings, encrypted tokens and guest identity checks.

## Goals / Non-Goals

**Goals:** Keep inventory readable independently of Proxmox. Make creation verifiable and safe to repeat after SSH delays.

**Non-Goals:** Guest administration, template maintenance, DNS, agent workflows, LXC provisioning, reconciliation and deletion remain separate work.

## Decisions

### Task and Python boundary

Include namespaced tasks at repository root. Pass NODE as data via the environment. Run the Python entry point with .bin/labkit uv run --locked. Use a safe YAML loader with duplicate-key detection before mapping construction. Keep inventory listing and validation offline. Only vm:create resolves provisioning fields, so other device descriptions can evolve independently.

### Inventory contract

Example values illustrate the structure. Replace the fingerprint and addresses before use.

```yaml
nodes:
  pve:
    ip: 192.168.8.5
    proxmox:
      port: 8006
      credentials: pve
      fingerprint: "<SHA-256 certificate fingerprint>"
      templates:
        debian-13: 9000
      defaults:
        template: debian-13
        storage: local-lvm
        cores: 2
        memory_mb: 2048
        disk_gb: 20
        network:
          bridge: vmbr0
          prefix: 24
          gateway: 192.168.8.1
        ssh:
          user: dev
          public_key: ~/.ssh/id_ed25519.pub
  dev:
    ip: 192.168.8.101
    vm:
      host: pve
      cores: 4
      # id: 101
  printer:
    ip: 192.168.8.20
```

Use the host key as the Proxmox node name by default, with optional proxmox.node for aliases. Merge vm resource fields and vm.network over host defaults by field. Merge guest ssh over defaults.ssh. Validate hostname, positive sizes, IPv4 prefix and gateway, referenced template, and a single OpenSSH public key. Resolve relative paths from the project root. Reject duplicate explicit IDs within the same host and verify cluster ownership via API. Keep allocated IDs in command output only.

### Credentials

Allowlist only the example alongside .gitkeep in secrets/. Use an external age identity and an operator-supplied public recipient for initialization. Document Labkit age-keygen for first use. Encrypt the example through SOPS with YAML input and output, publish atomically without replacing an existing file, and edit via SOPS. Capture decrypted YAML in memory and select the full token_id and token_secret by host credential name. Sanitize errors including subprocess output.

### Provisioning and recovery

1. Use a pinned HTTPS client for every connection. Verify the SHA-256 certificate pin before transmitting authorization and reject redirects. Require a token with cluster-wide guest visibility for reliable name lookup.
2. Check cluster resources including templates and containers. On a matching VM compare host, optional ID, running state and effective guest settings including public key and network. Report drift or incomplete state for operator review. A matching running guest proceeds directly to SSH.
3. For a new VM check the selected local template has cloud-init, a usable boot disk and no conflicting guest customization. Choose a full clone for independent storage. Reject shrinking. Request the next ID only when omitted. Treat the allocation as tentative until clone succeeds.
4. Poll each returned task ID on its execution node until successful termination or deadline. Configure resources, grow the boot disk if necessary, preserve the template NIC model and set the bridge. Use the VM name for cloud-init hostname, set static IP and gateway, user and public key, and disable cloud-init package upgrades. Start only after configuration succeeds.
5. Retry a harmless OpenSSH login probe in batch mode with public-key authentication only. Use the corresponding local identity or agent, honor host key checks and reject changed keys. Document initial host trust and how to load the matching key. Report name, ID and stage on failure.

## Risks / Trade-offs

- Concurrent creators can race on names. Serialize local runs per cluster and name, recheck before cloning and after completion, and stop on ambiguity. Coordinate separate workstations operationally.
- A timeout can hide a successful clone. Report the task ID and require inspection before retrying an incomplete guest. Avoid automatic rollback that could destroy operator data.
- Template behavior affects first boot. Document the prerequisite of a clean, manually downloaded and prepared image supporting SSH and static cloud-init networking. Verify with a disposable guest before routine use.
