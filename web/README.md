# Luna dashboard

Luna’s dashboard owns onboarding, character creation, models, Telegram, people, memory, wake behavior and system controls. End users open it inside the [Luna launcher](../apps/bootstrap-installer/README.md). This document is for developers.

## Stack

- **Vite** + **React 19** + **TypeScript**
- **Tailwind CSS v4** with custom dark theme
- **shadcn/ui**-style components (hand-rolled, no CLI dependency)

## Development

```bash
# Start the backend API server
cd ../
python -m hermes_cli.main web --no-open

# In another terminal, start the Vite dev server (with HMR + API proxy)
cd web/
npm install
npm run dev
```

Open the **Vite URL** printed in the terminal (usually `http://localhost:5173`). That is the live-reload UI.

`luna dashboard` on port 9119 serves the **built** bundle from `hermes_cli/web_dist/`, not the Vite dev server — changes in `web/src/` will not appear there until you run `npm run build` and restart the dashboard (or use `web --no-open` + Vite as above).

The Vite dev server proxies `/api` requests to `http://127.0.0.1:9119` (the FastAPI backend).

## Build

```bash
npm run build
```

This outputs to `../hermes_cli/web_dist/`, which the FastAPI server serves as a static SPA. The built assets are included in the Python package via `pyproject.toml` package-data.

## Structure

```
src/
├── components/ui/   # Reusable UI primitives (Card, Badge, Button, Input, etc.)
├── lib/
│   ├── api.ts       # API client — typed fetch wrappers for all backend endpoints
│   └── utils.ts     # cn() helper for Tailwind class merging
├── pages/
│   ├── StatusPage   # Agent status, active/recent sessions
│   ├── ConfigPage   # Dynamic config editor (reads schema from backend)
│   └── EnvPage      # API key management with save/clear
├── App.tsx          # Main layout and navigation
├── main.tsx         # React entry point
└── index.css        # Tailwind imports and theme variables
```

## Typography & contrast rules

Read before adding or editing UI styles. These rules keep the dashboard legible across all built-in themes and stop drift back into the patterns the design system was just refactored out of.

### Text size floor

- **Minimum body size: `text-xs` (12px / 0.75rem).** Do not use arbitrary `text-[0.6rem]`, `text-[0.65rem]`, `text-[9px]`, `text-[10px]`, or `text-[11px]` on copy, hints, labels, counts, or badges. Use the standard scale: `text-xs`, `text-sm`, `text-base`.
- Smaller sizes are only acceptable on **decorative overlays** (chart stripes, empty-state icons) — never on text the user is meant to read.

### Opacity floor on text

- **Never apply opacity below 0.7 to text.** No `opacity-30`, `opacity-50`, `opacity-60` on `<span>`s, `<p>`s, labels, etc.
- **Do not stack opacity tokens.** Patterns like `text-muted-foreground/60`, `text-midground/70`, `text-foreground/50` create unpredictable WCAG failures because the parent token already has alpha.
- Use the **semantic text tokens** from `@nous-research/ui`'s `globals.css`:
  - `text-text-primary` — default body text.
  - `text-text-secondary` — subtitles, meta, inactive nav.
  - `text-text-tertiary` — small chrome labels, counts, footnotes.
  - `text-text-disabled` — disabled states.
  - `text-text-on-accent` — text on filled accent surfaces.

### Case & display headings

- Use sentence case by default across buttons, nav links, labels, and body copy.
- Apply `font-display` (DM Serif Display) only to primary page headings, the Luna wordmark, and modal/dialog titles.
- **Do not introduce new `uppercase`** (the literal Tailwind class) in `web/src`. Keep uppercase styling limited to short technical acronyms or legacy call sites awaiting migration.
- Use `normal-case` only where a vendored `@nous-research/ui` component applies `text-display` or uppercase styling to sentence-case labels or dynamic user content (model slugs, theme names).

### Fonts

Typography uses locally bundled OFL typefaces with Sakura Dusk as the default theme (no external font requests):

| Tier | Classes / tokens | Font | Use for |
|------|------------------|------|---------|
| UI & body | `font-sans` (`--theme-font-sans`) | Manrope | Sidebar nav, controls, card copy, tables, badges, descriptions |
| Display headings | `font-display` (`--theme-font-display`) | DM Serif Display | Wordmark (“Luna”), page header h1 (`.luna-page-title`), dialog titles |
| Technical | `font-mono` / `font-mono-ui` (`--theme-font-mono`) | JetBrains Mono | Model slugs, env keys, schedules, YAML, repo URLs, embedded terminal |

- Font files live under `web/public/fonts-luna/` (`Manrope`, `DM Serif Display`) and `web/public/fonts-terminal/` (`JetBrains Mono`), referenced via root-relative URLs (`/fonts-luna/...`, `/fonts-terminal/...`) so Vite serves one canonical copy shared with the pre-auth login page.
- Theme helpers (`themedFont`, `themedBody`, `themedChrome`) in `src/lib/utils.ts` map to `font-sans`.
- Legacy vintage font classes (`font-mondwest`, `font-courier`) are aliased in `index.css` solely so vendored `@nous-research/ui` internals inherit the Sakura theme fonts; do not use them in new code.

### Color tokens

- Prefer **semantic tokens** (`text-text-*`, `bg-card`, `border-border`, `text-foreground`, `text-destructive`, `text-success`, `text-warning`) over raw layer references (`text-midground`, `text-foreground`).
- `text-muted-foreground` is now wired to `--color-text-secondary`, so existing call sites stay correct, but new code should prefer the semantic name.
- When you genuinely need a non-token color (icon de-emphasis on a chart, terminal foreground via inline style), keep alpha at `≥ 0.7` for any text.

