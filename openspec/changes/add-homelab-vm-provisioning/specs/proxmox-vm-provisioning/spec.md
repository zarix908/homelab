# Spec Delta

## Purpose

Operators can create a named VM from an existing cloud-init template and verify access from their workstation.

## ADDED Requirements

### Requirement: Resolve provisioning inputs
Task vm:create NODE=<name> SHALL resolve vm.host by inventory name, inherit proxmox.defaults and apply per-node overrides. It SHALL validate effective settings and the operator-specified SSH public key path before mutation.

#### Scenario: Partial override
- **WHEN** a VM overrides memory and ssh.public_key
- **THEN** it inherits the remaining defaults and expands a leading tilde in the key path

#### Scenario: Missing input
- **WHEN** the target, host, template, network parameters or readable valid public key cannot be resolved
- **THEN** creation fails with the relevant field and no infrastructure changes

### Requirement: Authenticate the endpoint
The client SHALL verify the configured host certificate fingerprint before sending the Proxmox API token.

#### Scenario: Unexpected endpoint
- **WHEN** the presented certificate differs from the pin
- **THEN** the connection fails before credentials are sent

### Requirement: Name-based creation
The tool SHALL check cluster guest names and IDs before cloning. It SHALL use the optional vm.id when specified and request an available ID otherwise.

#### Scenario: Existing VM
- **WHEN** a single running VM matches the name, host, requested settings and any explicit ID
- **THEN** the tool verifies SSH without modifying the VM

#### Scenario: Conflict or partial creation
- **WHEN** a name is ambiguous, a matching resource is incompatible or incomplete, or an explicit ID belongs to another resource
- **THEN** the tool stops with identifying details and leaves existing resources intact

### Requirement: Minimal guest bootstrap
The tool SHALL clone an existing operator-prepared cloud-init template, apply CPU, memory, disk, storage and bridge settings and start the VM. Guest customization SHALL be limited to the node name as hostname, static networking, SSH user and authorized public key.

#### Scenario: Fresh VM
- **WHEN** a new node is provisioned
- **THEN** the VM starts with the resolved configuration without automated image downloads, template changes, passwords, package updates or deployment scripts

### Requirement: Confirm completion
The tool SHALL check asynchronous API results and require successful public-key SSH authentication as the configured user at the inventory IP before reporting success. Waits SHALL be bounded.

#### Scenario: Failed operation
- **WHEN** cloning fails or exceeds its deadline
- **THEN** the command exits unsuccessfully with the stage and available task identifier and skips later steps

#### Scenario: SSH unavailable
- **WHEN** login fails through the readiness deadline
- **THEN** the command reports failure with the VM ID and preserves the VM for inspection
