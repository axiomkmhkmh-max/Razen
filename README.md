# RAZEN

A shared-world, text-first magical MMORPG for Telegram, inspired by magical-knight fantasy adventures.

## Locked product decisions

- **World:** one persistent shared world for all players.
- **Grimoire:** random acquisition with server-controlled rarity tables and anti-abuse protections.
- **Combat:** hybrid; the engine resolves combat while players choose meaningful actions through text.
- **Interface:** word-based chat interaction. Gameplay navigation has no reply keyboards or inline keyboards.
- **Locales:** Persian and English are first-class languages.

## Implemented foundation

- Python 3.11+ project, aiogram 3 and asynchronous PyMongo.
- Persian and English exact-phrase routing.
- Persistent player registration sessions and unique player/name indexes.
- Initial character creation and profile lookup.
- One-time random grimoire ceremony with server-side rarity and magic-affinity selection.
- Atomic conditional database update prevents a player receiving multiple grimoires through simultaneous requests.
- Tests for phrase normalization, player registration and grimoire award rules.
- GitHub Actions CI using Ruff and pytest.

## Current text interactions

| Persian phrase | English phrase | Result |
|---|---|---|
| شروع ماجراجویی | begin adventure | Begin character registration |
| دنیای من | my world | Show character profile |
| مراسم گریمور | grimoire ceremony | Receive the one-time random grimoire |
| راهنما | help | Show available phrases |

The grimoire rarity weights currently total 100 relative points: one-leaf 8, two-leaf 18, three-leaf 65, four-leaf 8, five-leaf 1. These are initial balance values and will be tuned through gameplay testing. They are not a promise of any particular real-world outcome.

## Architecture

```text
razen/
  bot/                 Telegram handlers
  data/                versioned static game tables
  domain/              pure game rules and value objects
  interaction/         phrase normalization and routing
  locales/             Persian and English messages
  repositories/        MongoDB persistence
  services/            application services
tests/                 automated tests
.github/workflows/     CI
```

## Local setup

Python 3.11+ and MongoDB are required.

1. Copy `.env.example` to `.env`.
2. Set `BOT_TOKEN` and `MONGODB_URI`.
3. Install: `python -m pip install -e ".[dev]"`.
4. Run: `python -m razen`.
5. Test: `pytest -q`.
6. Lint: `ruff check .`.

Never commit secrets or production player data.
