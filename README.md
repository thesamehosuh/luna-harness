<div align="center">

<picture>
  <img src="assets/luna-hero.svg" alt="Luna: self-hosted AI companion harness for Telegram groups and DMs" width="960">
</picture>

<br>

A self-hosted AI companion harness for Telegram groups and DMs, configured from a local dashboard.

<br>

[![Latest Release](https://img.shields.io/github/v/release/thesamehosuh/luna-harness?include_prereleases&style=flat-square&color=eeafce&labelColor=17132b&label=release)](https://github.com/thesamehosuh/luna-harness/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/thesamehosuh/luna-harness/luna.yml?branch=main&style=flat-square&labelColor=17132b&label=ci)](https://github.com/thesamehosuh/luna-harness/actions/workflows/luna.yml)
[![Security](https://img.shields.io/github/actions/workflow/status/thesamehosuh/luna-harness/luna-security.yml?branch=main&style=flat-square&labelColor=17132b&label=security)](https://github.com/thesamehosuh/luna-harness/actions/workflows/luna-security.yml)
[![License](https://img.shields.io/badge/license-MIT%20%2F%20Apache--2.0-b8a8dd?style=flat-square&labelColor=17132b)](LICENSE)
[![Platforms](https://img.shields.io/badge/platforms-Linux%20%C2%B7%20macOS%2014%2B%20%C2%B7%20Windows%20alpha-f3d6ab?style=flat-square&labelColor=17132b)](https://github.com/thesamehosuh/luna-harness/releases)

</div>

Luna is the harness; you set up your own companion. Name, persona, voice, wake rules, memory, and model providers (including free models through native OpenCode) are all configured in a local dashboard instead of a terminal or raw YAML files.

In group chats, your companion acts like another person in the room. Replies stay short and privacy-bounded, speakers are identified at the code level, and it stays quiet when it has nothing to add. In your own DM, it switches to a full assistant with approval-gated tools.

## What Luna includes

- A 27-view local dashboard (`web/`) with Sakura Dusk, Day, and Mono themes covering onboarding, character editing, wake tuning, people, memory, groups, models, and daily operations, with profile import and export built in.
- A thin Rust and Tauri 2 desktop launcher (`apps/bootstrap-installer/`) that downloads versioned runtime archives, verifies their SHA-256 hashes, handles companion lifecycle controls plus opt-in tray and autostart, and leaves existing Hermes installs alone.
- Code-enforced room behavior (`luna-room`) where speaker identity comes from transport IDs, so display names or chat text cannot spoof another member. Group replies stay short, on-topic, and redacted in code, while per-turn context goes through an ephemeral sidecar to keep the prompt cache intact.
- Local Honcho memory (`luna-memory`) with guided Docker/Compose setup and a bundled offline int8 ONNX multilingual embedding model (384-dim MiniLM, no API key needed), alongside a standalone `PEOPLE.md` directory that works without Honcho.
- Silence-first ambient wakes (`luna-ambient`) built as a deterministic threshold cascade over typed System One judgments (`jev`), with configurable cooldowns, dry-run defaults, and an offline replay harness backed by stored verdicts.
- 83 Python test files and 75 TypeScript test files, including AST and symbol contract gates around the vendored engine boundary. CI runs dependency audits, gitleaks history scans, and attested release builds.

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

## Install

1. Download the launcher for your platform from [GitHub Releases](https://github.com/thesamehosuh/luna-harness/releases).
2. Open Luna and let it fetch and verify the runtime archive.
3. Walk through Setup in the dashboard. Telegram, Honcho memory, and ambient wakes are all optional.

> Platform notes: on Linux, an AppImage may need executable permissions (Properties > Permissions > Allow executing as a program). macOS requires version 14 or newer. macOS and Windows builds are unsigned alpha previews; check the release notes for tested platforms and current limits.

- Models, account sign-in, API keys, and appearance live in Control Center.
- Existing installs are left intact. Run only one gateway per Telegram bot token.
- Memory reasoning can follow your companion's configured model. Free-model availability through native OpenCode depends on upstream providers.

## Luna vs. the vendored engine

Luna runs on a vendored copy of [Hermes Agent](https://github.com/NousResearch/hermes-agent) `0.21.3` (MIT). Engine files stay flat at the repo root so upstream re-vendors stay cheap and diffable. Every Luna change to an engine file is listed in [`luna/docs/engine-vendor.md`](luna/docs/engine-vendor.md) and checked by `luna/tests/contract/`.

| Luna | Vendored engine (`hermes-agent` 0.21.3) |
| --- | --- |
| `luna/` product overlay: `luna-room`, `luna-memory`, `luna-ambient`, `luna-logger`, `luna_core`, config templates, example persona, Honcho stack, and deploy scripts | Core agent runtime: `agent/`, `gateway/`, `tools/`, `cron/`, `providers/`, `native/`, and core CLI wiring |
| `web/` Sakura dashboard: 27-view React SPA, Sakura Dusk/Day/Mono themes, onboarding, character creator, wake tuning, people and memory editors, and in-app Help | Server and CLI scaffolding: `hermes_cli/`, `tui_gateway/`, and base REST routers extended by Luna's routers and schema |
| `apps/bootstrap-installer/`: thin Rust/Tauri 2 desktop launcher with SHA-256 verified runtime installs, single-instance locking, tray/autostart, and lifetime leases | Base Tauri shell, adapted to download immutable Luna runtime archives instead of cloning a source checkout |
| Verification suites: 83 Python test files (unit, component, contract, replay) and 75 TypeScript test files, prompt-cache and brand-gate contracts, and offline replay tools | Upstream attribution kept verbatim in [`NOTICE`](NOTICE), pinned to base commit `59f9ff8dbc` |

## Development and docs

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for local setup and test commands, [`AGENTS.md`](AGENTS.md) for repo invariants, and [`PRODUCT_PLAN.md`](PRODUCT_PLAN.md) for the roadmap.

| Guide | Covers |
| --- | --- |
| [Desktop builds and releases](luna/docs/desktop-release.md) | Release pipeline, runtime ownership, tray and autostart, signing gates |
| [Profiles, defaults, and people](luna/docs/profiles-and-people.md) | Portable profile export/import, neutral defaults, and scoped `PEOPLE.md` memory |
| [Native OpenCode engine](luna/docs/opencode-engine.md) | Isolated free-model runtime, authenticated MCP tool bridge, context contract |
| [Ambient wakes (`jev`)](luna/docs/jev.md) | System One protocol, cascade thresholds, fallback routing, and offline replay |
| [Testing guide](luna/docs/testing.md) | Test tiers, contract gates, determinism rules, and the regression corpus |
| [Engine vendor inventory](luna/docs/engine-vendor.md) | Every Luna edit to vendored engine files (re-vendor checklist) |
| [Upstream sync](luna/docs/upstream-sync.md) | Pin history and the contract-gated re-vendor workflow |
| [Threat model](luna/docs/threat-model.md) | Trust boundaries, fail-closed controls, and operational limits |
| [Release security gates](luna/docs/security-release-gates.md) | Dependency audits, history scanning, and release acceptance checks |
| [Release readiness](luna/docs/release-readiness.md) | Verification evidence, migration snapshots, and cutover checks |
| [Security policy](SECURITY.md) | Private vulnerability reporting and trust model |

## License and attribution

MIT, with Apache-2.0 portions in the native OpenCode integration. See [`LICENSE`](LICENSE), [`NOTICE`](NOTICE), and [`luna/lib/luna_core/OPENCODE_NOTICES.txt`](luna/lib/luna_core/OPENCODE_NOTICES.txt).
