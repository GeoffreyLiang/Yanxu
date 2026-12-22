# Agent installation guide for Yanxu v0.0.2

This file is intended for an agent that is asked to install Yanxu on the user's own Windows computer. Follow the procedure in order. Keep the user informed of checks and failures. Do not claim the installation succeeded until the health checks and the final status query pass.

## Recommended user request

The user can say:

> Install Yanxu from https://github.com/GeoffreyLiang/Yanxu at version v0.0.2, preserve my T3 Code settings and existing conversations, run a read-only preflight first, ask before changing any non-Yanxu setting, then start Yanxu and report the local URL.

## Agent procedure

1. Clone this repository into a new directory. Do not clone over an existing Yanxu installation.
2. Inspect install.ps1, local.example.json, and this file. Do not execute a script fetched from an unrelated URL.
3. Detect the user's T3 Code executable. The supported version is T3 Code 0.1.17 x64. If it is missing or another version is installed, stop and report the exact requirement.
4. Run a read-only preflight.

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.install.ps1 -CheckOnly
~~~

5. Report missing Python 3.12+, Git, Node.js, bubblewrap, T3 Code, WSL Ubuntu, or the T3 runtime before changing anything. Ask the user before installing system dependencies.
6. If the preflight is accepted, run the installer.

~~~powershell
.install.ps1 -Start
~~~

The installer stores generated configuration in an ignored local.json. It keeps research data under the WSL user's home, creates a separate test root, verifies the T3 runtime and Codex SHA-512, and uses a private loopback service.
7. If the user has already supplied verified Codex binaries, use the offline form.

~~~powershell
.install.ps1 -Offline -CodexBin C:path	oerifiedcodexin -Start
~~~

The directory must contain codex and codex-code-mode-host. The installer checks both SHA-256 values from experience.py and never replaces a mismatched existing binary automatically.
8. After installation, verify both endpoints.

~~~powershell
Invoke-WebRequest http://localhost:18327/health
.opsesearch.ps1 -Action status
~~~

The health response must report version 0.0.2. The T3 environment must report server version 0.1.17 and orchestration protocol 2.
9. Do not automatically log into a model provider, import a knowledge base, pair a phone, approve a workflow, create a project, or start an experiment. Those are separate user decisions.
10. To enable the desktop T3 conversation integration, the user can set desktop to true in local.json and restart Yanxu. The T3 desktop client then adds the local 研序科研 environment. This creates empty manager and Idea threads only after the project and Idea are eligible. It does not send the first model message.
11. If the user requests Android approvals, configure the phone only after confirming the target T3 installation and the user's authorization. Send a synthetic receipt before using daily approvals.
12. Report the final state with the local URL, T3 version, Yanxu version, data roots, tests run, and anything that was not verified.

## Safety rules

- Preserve the user's existing .t3 or Windows T3 settings. Yanxu uses its own WSL workbench.
- Never print or commit pairing codes, bearer tokens, cookies, local.json, runtime databases, .codex/auth.json, or knowledge-base credentials.
- Do not expose ports beyond loopback unless the user explicitly requests and approves a separate network design.
- Do not use real research data during installation tests. Use -Action test or the isolated desktop test only.
- Do not stop unrelated processes when a port or dependency check fails.
- If an existing Yanxu local.json has another installer version, stop and ask the user whether to use that installation or a new data root.

## Recovery

~~~powershell
.opsesearch.ps1 -Action status
.opsesearch.ps1 -Action open
.opsesearch.ps1 -Action stop
~~~

For a failed upgrade, keep the original data root and use the documented backup and restore flow in docs/操作与恢复.md. Do not delete a data root as an installation cleanup step.