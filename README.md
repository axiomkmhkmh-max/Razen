# RAZEN

A shared-world, text-first magical MMORPG for Telegram, inspired by the broad fantasy-adventure feel of magical knight worlds.

## Product decisions

- **World:** one persistent shared world for all players.
- **Grimoire:** randomly awarded, with server-controlled rarity tables and anti-abuse protections.
- **Combat:** hybrid; the engine resolves the battle while players choose meaningful actions through text.
- **Interface:** word-based chat interaction. Gameplay navigation does not use reply keyboards or inline keyboards.
- **Locales:** Persian and English are first-class languages.

## Development principles

1. The database is the source of truth.
2. Every player action is validated server-side.
3. Economy and reward changes must be atomic and idempotent.
4. Shared-world state must be safe under concurrent requests.
5. Text commands must be explicit, localized, and resistant to accidental activation.
6. No phase is complete until its flows are connected and tested.

## Planned architecture

```text
razen/
  bot/                 Telegram application and handlers
  core/                configuration, lifecycle, errors
  domain/              shared game rules and domain models
  services/            application services
  repositories/        database access
  interaction/         phrase normalization and routing
  locales/             Persian and English strings
  tests/               automated tests
```

## Initial setup

Python 3.11+, MongoDB, and a Telegram bot token are required.

1. Copy `.env.example` to `.env`.
2. Set `BOT_TOKEN` and `MONGODB_URI`.
3. Install dependencies with `pip install -e ".[dev]"`.
4. Run with `python -m razen`.
5. Run tests with `pytest`.

Never commit secrets or production player data.
