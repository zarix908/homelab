# Spec Delta

## Purpose

Operators can reproduce the credential layout from Git and keep live credentials in separate encrypted storage.

## ADDED Requirements

### Requirement: Local secret lifecycle
The project SHALL track secrets/proxmox.example.yaml with placeholder token_id and token_secret fields by credential name. Git SHALL ignore live secrets. Task commands SHALL use Labkit SOPS with age for initialization and editing.

#### Scenario: Initialize twice
- **WHEN** task secrets:init runs with a configured age recipient
- **THEN** it creates missing secrets/proxmox.sops.yaml from the example and preserves any existing file

#### Scenario: Edit locally
- **WHEN** an operator saves changes with task secrets:edit
- **THEN** the saved file is encrypted and the tracked example is unchanged

### Requirement: Credential resolution
Provisioning SHALL retrieve the selected host's named token at runtime without exposing credentials in command arguments, logs or persistent plaintext files.

#### Scenario: Unavailable credential
- **WHEN** decryption fails or the selected entry is missing or incomplete
- **THEN** provisioning fails before API access with a diagnostic that omits secret values
