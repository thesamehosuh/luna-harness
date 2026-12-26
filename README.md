<div align="center">

<picture>
  <img src="assets/luna-hero.svg" alt="Luna: self-hosted AI companion for Telegram groups and DMs" width="960">
</picture>

<br>

A self-hosted AI companion for Telegram groups and DMs, managed from a local desktop app.

</div>

Luna is the app; you make your own companion. You set its name, personality, voice, memory, and model provider (including free models through OpenCode) in a local dashboard, without touching a terminal or editing YAML files.

In group chats, your companion behaves like another person in the room. It keeps replies short, knows who is talking, avoids leaking other members' private details, and stays quiet when it has nothing to add. In your own DM, it works as a full assistant that asks before running tools.

## What Luna includes

- A local desktop dashboard (`web/`) with dark, light, and monochrome themes for setup, character editing, group settings, memory, models, and profile import/export.
- A lightweight desktop launcher (`apps/bootstrap-installer/`, Rust and Tauri 2) that downloads and verifies releases, starts and stops the app, supports optional tray and autostart, and stays separate from any existing Hermes setup.
- Group chat rules enforced in code (`luna-room`): speakers are matched by their Telegram account ID instead of display names, replies stay short and private, and per-turn room context stays out of the system prompt so prompt caching still works.
- Optional local memory (`luna-memory`): runs Honcho locally via Docker with built-in offline embeddings (no extra API key needed), plus a simple `PEOPLE.md` file that works even without Docker.
- Quiet-by-default group replies (`luna-ambient`): decides whether to chime in on unmentioned group messages using configurable thresholds and cooldowns, with an offline replay tool to test changes on past chats.
- Automated tests and release checks: 83 Python test files, 75 TypeScript test files, dependency and secret scans in CI, and build provenance on releases.

## Architecture

```mermaid
flowchart LR
    L["Desktop Launcher<br/>(Rust / Tauri 2)"] --> D["Local Dashboard<br/>(React · 27 views)"]
    L --> G["Gateway<br/>(Telegram)"]

    D <-->|Local API| G
    G --> R["luna-room<br/>Speaker ID · Reply Rules"]
    G --> A["luna-ambient<br/>Decides When to Speak"]
    G --> M["luna-memory<br/>Memory & Recall"]
    G -.->|Save messages| S[("state.db")]
    S --> LG["luna-logger<br/>Message Indexer"]
    LG --> LS[("luna-state.db")]
    R --> LS
    A --> LS
    M --> H["Local Honcho Stack<br/>(Docker · Postgres · Redis)"]
    M --> E["Offline Embeddings<br/>(Bundled ONNX Model)"]
```

## Install

1. Download the launcher for your OS from [GitHub Releases](https://github.com/thesamehosuh/luna-harness/releases).
2. Open Luna and let it download and verify the runtime.
3. Finish Setup in the dashboard. Telegram, local memory, and automatic group replies are all optional.

> Platform notes: on Linux, an AppImage may need executable permissions (Properties > Permissions > Allow executing as a program). macOS requires version 14 or newer. macOS and Windows builds are unsigned alpha previews; check the release notes for tested platforms and current limits.

- Models, account sign-in, API keys, and themes live in Control Center.
- Existing installs are left alone. Run only one gateway per Telegram bot token.
- Memory can use the same model as your companion. Free models through OpenCode depend on what upstream providers currently offer.

## Luna vs. the base engine

Luna is built on top of [Hermes Agent](https://github.com/NousResearch/hermes-agent) `0.21.3` (MIT). Its files stay at the repo root so pulling future upstream updates stays simple, and every change Luna makes to those files is listed in [`luna/docs/engine-vendor.md`](luna/docs/engine-vendor.md) and checked by tests.

| Built for Luna | Base engine (`hermes-agent` 0.21.3) |
| --- | --- |
| `luna/`: group chat rules, speaker tracking, quiet-by-default wake logic, local Honcho memory, offline embeddings, example persona, and packaging scripts | Core agent runtime: `agent/`, `gateway/`, `tools/`, `cron/`, `providers/`, `native/`, and CLI wiring |
| `web/`: 27-view React dashboard with Sakura Dusk/Day/Mono themes, setup wizard, character editor, people and memory editors, and in-app help | Web server and CLI base: `hermes_cli/`, `tui_gateway/`, and base API routes that Luna extends |
| `apps/bootstrap-installer/`: thin Rust and Tauri 2 launcher that downloads verified releases, manages the app lifecycle, and adds tray/autostart | Tauri app shell, adapted to fetch packaged Luna releases instead of cloning the repo |
| Tests: 83 Python test files and 75 TypeScript test files covering chat behavior, memory, prompt-cache safety, and offline replay | Upstream license and notices kept in [`NOTICE`](NOTICE) (base commit `59f9ff8dbc`) |

## Development and docs

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for local setup and test commands, [`AGENTS.md`](AGENTS.md) for repo rules, and [`PRODUCT_PLAN.md`](PRODUCT_PLAN.md) for the roadmap.

| Guide | What's inside |
| --- | --- |
| [Desktop builds and releases](luna/docs/desktop-release.md) | How desktop builds, updates, tray/autostart, and signing work |
| [Profiles, defaults, and people](luna/docs/profiles-and-people.md) | Profile export/import, defaults, and `PEOPLE.md` memory |
| [Native OpenCode engine](luna/docs/opencode-engine.md) | Running free models safely through OpenCode and the local tool bridge |
| [Ambient wakes (`jev`)](luna/docs/jev.md) | How Luna decides when to speak in group chats and how to replay logs |
| [Testing guide](luna/docs/testing.md) | Running unit, integration, contract, and replay tests |
| [Engine vendor inventory](luna/docs/engine-vendor.md) | List of every edit made to the base Hermes files |
| [Upstream sync](luna/docs/upstream-sync.md) | How upstream Hermes versions are tracked and updated |
| [Threat model](luna/docs/threat-model.md) | Security boundaries, permissions, and known limits |
| [Release security gates](luna/docs/security-release-gates.md) | Dependency audits, secret scanning, and pre-release checks |
| [Release readiness](luna/docs/release-readiness.md) | Release verification checklist and upgrade safety |
| [Security policy](SECURITY.md) | How to report security issues |

## License and attribution

MIT, with Apache-2.0 portions in the native OpenCode integration. See [`LICENSE`](LICENSE), [`NOTICE`](NOTICE), and [`luna/lib/luna_core/OPENCODE_NOTICES.txt`](luna/lib/luna_core/OPENCODE_NOTICES.txt).
