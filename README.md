<div align="center">

<picture>
  <img src="assets/luna-hero.svg" alt="Luna — Self-hosted AI companion harness for Telegram groups & DMs" width="960">
</picture>

<br>

**A self-hosted AI companion harness for Telegram groups and DMs — configured entirely through a local dashboard.**

<br>

[![Latest Release](https://img.shields.io/github/v/release/thesamehosuh/luna-harness?include_prereleases&style=flat-square&color=eeafce&labelColor=17132b&label=release)](https://github.com/thesamehosuh/luna-harness/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/thesamehosuh/luna-harness/luna.yml?branch=main&style=flat-square&labelColor=17132b&label=ci)](https://github.com/thesamehosuh/luna-harness/actions/workflows/luna.yml)
[![Security](https://img.shields.io/github/actions/workflow/status/thesamehosuh/luna-harness/luna-security.yml?branch=main&style=flat-square&labelColor=17132b&label=security)](https://github.com/thesamehosuh/luna-harness/actions/workflows/luna-security.yml)
[![License](https://img.shields.io/badge/license-MIT%20%2F%20Apache--2.0-b8a8dd?style=flat-square&labelColor=17132b)](LICENSE)
[![Platforms](https://img.shields.io/badge/platforms-Linux%20%C2%B7%20macOS%2014%2B%20%C2%B7%20Windows%20alpha-f3d6ab?style=flat-square&labelColor=17132b)](https://github.com/thesamehosuh/luna-harness/releases)

</div>

---

Luna is the harness — **every user creates their own companion**. Choose its name, persona, voice, wake behavior, memory, and model providers (including free models via native OpenCode) without touching a terminal or hand-editing YAML.

In **group chats**, your companion behaves like a member of the room: short, privacy-bounded replies, code-level speaker identity, and judgment about when to stay quiet. In the **owner's DM**, it unlocks full assistant capabilities with approval-gated tools.

## Highlights

- **Sakura Dusk / Day local dashboard** — 27 dedicated views for onboarding, character editing, wake tuning, people, memory, groups, models, and operations. Zero-terminal setup with automatic profile import/export.
- **Thin Rust / Tauri 2 desktop launcher** — Downloads versioned runtimes with SHA-256 verification, exposes opt-in tray/autostart and companion lifecycle controls, and coexists cleanly with existing Hermes installations.
- **Transport-ID identity & bounded turn-taking (`luna-room`)** — Speaker identity derives strictly from transport IDs, never display names or model text. Group replies stay bounded, topic-scoped, and privacy-redacted in code; dynamic context rides an ephemeral sidecar to preserve the prompt cache.
- **Managed local Honcho memory (`luna-memory`)** — Guided Docker/Compose setup with a bundled offline int8 ONNX multilingual embedding model (384-dim MiniLM, zero API key required) plus a standalone `PEOPLE.md` directory that works even without Honcho.
- **Silence-first ambient wakes (`luna-ambient`)** — A deterministic threshold cascade over typed System One judgments (`jev`) with configurable cooldowns, dry-run defaults, and an offline replay harness backed by stored verdicts.
- **Security & contract-test discipline** — 83 Python test files and 75 TypeScript test files, AST/symbol contract gates protecting the vendored engine boundary, dependency auditing, gitleaks history scanning, and attested release builds.

## Architecture

```mermaid
flowchart LR
    L["Desktop Launcher<br/>(Rust / Tauri 2)"] --> D["Local Dashboard<br/>(React SPA · 27 views)"]
    L --> G["Gateway<br/>(Single Telegram Poller)"]

    D <-->|Authenticated loopback API| G
    G --> R["luna-room<br/>Identity · Turn-Taking · Output Policy"]
    G --> A["luna-ambient<br/>Wake Cascade · Replay"]
    G --> M["luna-memory<br/>Honcho Provider · Scoped Recall"]
    G -.->|Observe transcript| S[("state.db")]
    S --> LG["luna-logger<br/>Tokenless Indexer"]
    LG --> LS[("luna-state.db")]
    R --> LS
    A --> LS
    M --> H["Local Honcho Stack<br/>(Docker · Postgres · Redis)"]
    M --> E["Bundled ONNX Embeddings<br/>(int8 multilingual MiniLM)"]
```

## Quick Install

1. Download your platform's launcher from [GitHub Releases](https://github.com/thesamehosuh/luna-harness/releases).
2. Open Luna and let it fetch and verify the runtime archive.
3. Complete **Setup** in the dashboard. Telegram, Honcho memory, and ambient wakes are all optional.

> **Platform notes:** On Linux, an AppImage may require **Properties → Permissions → Allow executing as a program**. macOS requires **14 or newer**. macOS and Windows builds are currently **unsigned alpha previews** — see the release notes for tested platforms and limitations.

- Models, account sign-in, API keys, and appearance live in **Control Center**.
- Existing installations are preserved. Always run **one gateway per Telegram bot token**.
- Memory reasoning can follow your companion's configured model; native OpenCode free-model availability depends on upstream providers.

## Original Engineering vs. Vendored Engine

Luna builds on the vendored [Hermes Agent](https://github.com/NousResearch/hermes-agent) `0.21.3` runtime (MIT). Engine files stay flat at the repository root so deliberate upstream re-vendors remain cheap and diffable, with every Luna edit recorded in [`luna/docs/engine-vendor.md`](luna/docs/engine-vendor.md) and gated by `luna/tests/contract/`.

| Original Luna Engineering | Vendored Engine (`hermes-agent` 0.21.3) |
| --- | --- |
| **`luna/` product overlay** — `luna-room`, `luna-memory`, `luna-ambient`, `luna-logger`, `luna_core`, config templates, example persona, Honcho stack, and deployment scripts | **Core agent runtime** — `agent/`, `gateway/`, `tools/`, `cron/`, `providers/`, `native/`, and core CLI wiring |
| **`web/` Sakura dashboard** — 27-view React SPA, Sakura Dusk/Day/Mono theme system, onboarding wizard, character creator, wake tuning, people & memory editors, and in-app Help | **Server & CLI scaffolding** — `hermes_cli/`, `tui_gateway/`, base REST routers extended by Luna's routers and schema contributions |
| **`apps/bootstrap-installer/`** — Thin Rust/Tauri 2 desktop launcher with SHA-256 verified runtime installs, single-instance locking, tray/autostart, and lifetime leases | **Base Tauri shell heritage** — Adapted to download immutable Luna runtime archives instead of cloning a source checkout |
| **Verification suites** — 83 Python tests (unit, component, contract, replay) and 75 TypeScript tests, prompt-cache & brand-gate contracts, and offline replay tools | **Vendored upstream attribution** — Preserved verbatim in [`NOTICE`](NOTICE) and tracked against base pin `59f9ff8dbc` |

## Development & Docs

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for local setup and check commands, [`AGENTS.md`](AGENTS.md) for repository invariants, and [`PRODUCT_PLAN.md`](PRODUCT_PLAN.md) for the roadmap.

| Guide | Covers |
| --- | --- |
| [Desktop builds and releases](luna/docs/desktop-release.md) | Release pipeline, runtime ownership, tray/autostart, and signing gates |
| [Profiles, defaults, and people](luna/docs/profiles-and-people.md) | Portable profile export/import, neutral defaults, and scoped `PEOPLE.md` / group memory |
| [Native OpenCode engine](luna/docs/opencode-engine.md) | Isolated free-model runtime, authenticated MCP tool bridge, and context contract |
| [Ambient wakes (`jev`)](luna/docs/jev.md) | System One protocol, cascade thresholds, fallback routing, and offline replay |
| [Testing guide](luna/docs/testing.md) | Test tiers, contract gates, determinism rules, and regression corpus |
| [Engine vendor inventory](luna/docs/engine-vendor.md) | Every Luna edit to vendored engine files (re-vendor checklist) |
| [Upstream sync](luna/docs/upstream-sync.md) | Pin history and contract-gated re-vendor workflow |
| [Threat model](luna/docs/threat-model.md) | Trust boundaries, fail-closed controls, and operational limits |
| [Release security gates](luna/docs/security-release-gates.md) | Dependency audits, history scanning, and release acceptance checks |
| [Release readiness](luna/docs/release-readiness.md) | Verification evidence, migration snapshots, and safe cutover |
| [Security policy](SECURITY.md) | Private vulnerability reporting and trust model |

## License & Attribution

MIT, with Apache-2.0 portions in the native OpenCode integration. See [`LICENSE`](LICENSE), [`NOTICE`](NOTICE), and [`luna/lib/luna_core/OPENCODE_NOTICES.txt`](luna/lib/luna_core/OPENCODE_NOTICES.txt).
