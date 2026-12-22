# Yanxu v0.0.2

Yanxu is a local research project manager that adds research-specific MCP tools, T3 Code workflows, per-Idea memory, experiment authorization, reproducibility records, and a progress dashboard.

Yanxu does not modify the T3 Code application source. It runs its own WSL service and connects to a compatible T3 Code environment through supported MCP, workflow, and orchestration interfaces.

## Install

For an agent-readable procedure, use AGENT_INSTALL.md. The short user request is:

> Install Yanxu from https://github.com/GeoffreyLiang/Yanxu, keep my existing T3 Code settings unchanged, run the preflight checks, and show me every permission or missing dependency before starting the service.

On Windows, run install.ps1 from PowerShell. The installer detects T3 Code 0.1.17 x64, checks the WSL runtime, checks the Codex CLI package, creates isolated data and test roots, and can start Yanxu after a successful preflight.

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.install.ps1 -Start
~~~

Use -CheckOnly for a read-only preflight. Use -Offline -CodexBin <directory> when verified Codex binaries have already been provided locally. The installer never writes T3 credentials or research data into the repository.

## Daily use

Open the dashboard at http://localhost:18327 when localhost mode is enabled. Add the WSL T3 environment shown by the installer to the desktop T3 Code client. Each project has one research manager thread. Each eligible Idea gets one primary thread. Creating an empty thread does not run a model turn or authorize an experiment.

Use T3 Code for conversation and use T3 Workflows for approvals. Mobile T3 can be configured as an approval device. Model execution, GPU work, retries, and changes to research scope remain separately authorized.

## Boundaries

- T3 Code 0.1.17 x64 is the compatibility target for v0.0.2.
- The default deployment is local-only and uses an ordinary WSL user.
- Real model quality, GPU training, and unattended paid inference are outside the synthetic acceptance suite.
- Do not commit local.json, runtime databases, credentials, T3 pairing records, or personal knowledge-base configuration.

See docs/操作与恢复.md for recovery and docs/验收记录.md for the verified scope.