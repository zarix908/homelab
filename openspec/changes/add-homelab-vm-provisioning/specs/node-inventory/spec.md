# Spec Delta

## Purpose

Operators can describe all home devices together and reference them by a stable name.

## ADDED Requirements

### Requirement: Shared inventory
The system SHALL read inventory/nodes.yaml as a nodes mapping keyed by unique nonempty names. Each node SHALL require only a valid ip field and accept arbitrary extra metadata.

#### Scenario: Mixed devices
- **WHEN** task inventory:list reads a printer with only an IP, a host with hardware metadata and a VM
- **THEN** it lists all names and addresses without requiring credentials or network access

#### Scenario: Invalid inventory
- **WHEN** task inventory:validate encounters a duplicate node key, missing IP, invalid address or duplicate IP
- **THEN** it exits unsuccessfully identifying the conflicting entry or field

### Requirement: Operator-owned inventory
All tasks SHALL preserve inventory contents byte for byte, including comments and optional fields.

#### Scenario: Generated identifier
- **WHEN** provisioning obtains a VM ID from Proxmox
- **THEN** the ID is reported to the operator and the YAML remains intact
