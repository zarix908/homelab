# Tasks

## 1. Python and shared inventory

- [ ] 1.1 Add pyproject.toml, uv.lock and the Python entry point. Verify its help through .bin/labkit uv run --locked.
- [ ] 1.2 Add inventory/nodes.yaml and document minimal nodes, host defaults, VM overrides and the example SSH path. Verify the sample loads with arbitrary metadata.
- [ ] 1.3 Expose task inventory:list and task inventory:validate from the root. Test offline mixed nodes, duplicate YAML keys, duplicate addresses, missing fields and invalid IPs. Check task --list includes existing Labkit commands.

## 2. Local credentials

- [ ] 2.1 Add secrets/proxmox.example.yaml and narrow the Git exception to the example. Verify tracking eligibility and ignored live files with git check-ignore.
- [ ] 2.2 Implement task secrets:init and task secrets:edit through Labkit. Document external age key setup and verify encryption, editing and repeat initialization with a temporary identity.
- [ ] 2.3 Resolve credentials in memory by name. Test missing, malformed and undecryptable inputs and verify a sentinel token never appears in arguments or diagnostics.

## 3. Proxmox preflight

- [ ] 3.1 Resolve NODE, host, template, resources, network and SSH overrides. Test partial inheritance, tilde expansion, invalid keys, bad references and duplicate explicit IDs before mutation.
- [ ] 3.2 Implement pinned HTTPS, token headers and bounded task polling. Test pin mismatch before authentication, redirects, failed tasks, timeouts and successful completion with a local fixture.
- [ ] 3.3 Implement cluster lookup, local serialization, conflict checks and optional ID allocation. Test repeat runs, competing requests, changed settings, partial guests, name collisions and occupied IDs.
- [ ] 3.4 Document token visibility, fingerprint configuration and manual template prerequisites. Verify the sample resolves against a simulated cluster with a cloud-init template.

## 4. Provisioning and readiness

- [ ] 4.1 Implement full cloning, resource configuration, disk growth and minimal cloud-init settings. Assert request order and payloads including disabled upgrades, rejected shrink requests and no template writes.
- [ ] 4.2 Start the VM and verify bounded key-only SSH login. Test delayed readiness, authentication failure, changed host keys and timeout diagnostics.
- [ ] 4.3 Expose task vm:create NODE=dev and document SSH identity setup, first contact and recovery. Exercise the root task with simulated services and verify successful retries preserve inventory bytes and issue no duplicate clone.
- [ ] 4.4 Exercise interrupted provisioning through the same task with simulated failures. Verify later writes stop, available IDs are reported and partial guests survive for inspection.
