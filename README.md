<div align="center">

<picture>
  <img src="assets/luna-hero.svg" alt="Luna: self-hosted AI companion for Telegram groups and DMs" width="960">
</picture>

</div>

Luna is a self-hosted AI companion for Telegram groups and DMs, managed from a local desktop app.

You create your own companion from the dashboard (name, personality, voice, memory, and model) without touching a terminal or editing config files. In group chats, it acts like a member of the room: short replies, quiet by default, and aware of who is talking without mixing up or leaking private details. In your own DM, it works as a regular assistant that asks before running tools.

## Install

1. Download the launcher for Linux, macOS (14+), or Windows from [GitHub Releases](https://github.com/thesamehosuh/luna-harness/releases).
2. Open Luna and let it fetch and verify the runtime.
3. Finish setup in the dashboard. Telegram, local memory, and automatic group replies are all optional.

On Linux, AppImages may need executable permission (`Properties > Permissions > Allow executing as a program`). macOS and Windows builds are currently unsigned alpha previews.

## What's included

- A local desktop app (`web/`) and thin Rust/Tauri 2 launcher (`apps/bootstrap-installer/`) for setup, character editing, models, groups, memory, and verified runtime updates.
- Group chat rules (`luna-room`, `luna-ambient`) that identify speakers by Telegram ID instead of display names, keep replies short and private, and stay quiet unless a message crosses your wake threshold.
- Optional local memory (`luna-memory`) running Honcho in Docker with built-in offline embeddings, or a plain `PEOPLE.md` file if you don't want Docker.
- Support for your own API keys, provider logins, or free models through an isolated OpenCode runtime.
- A vendored copy of [Hermes Agent](https://github.com/NousResearch/hermes-agent) `0.21.3` (MIT) at the repo root, with every Luna change tracked in [`luna/docs/engine-vendor.md`](luna/docs/engine-vendor.md) and checked by tests.

## Development and docs

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for local setup and tests, [`AGENTS.md`](AGENTS.md) for repo rules, and [`PRODUCT_PLAN.md`](PRODUCT_PLAN.md) for the roadmap.

More docs live in [`luna/docs/`](luna/docs/):
[desktop releases](luna/docs/desktop-release.md),
[profiles and people](luna/docs/profiles-and-people.md),
[OpenCode engine](luna/docs/opencode-engine.md),
[ambient wakes](luna/docs/jev.md),
[testing](luna/docs/testing.md),
[threat model](luna/docs/threat-model.md),
[security gates](luna/docs/security-release-gates.md), and
[SECURITY.md](SECURITY.md).

## License

MIT, with Apache-2.0 parts in the OpenCode integration. See [`LICENSE`](LICENSE), [`NOTICE`](NOTICE), and [`luna/lib/luna_core/OPENCODE_NOTICES.txt`](luna/lib/luna_core/OPENCODE_NOTICES.txt).
