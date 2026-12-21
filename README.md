# RAZEN

A shared-world, text-first magical MMORPG for Telegram, inspired by magical-knight fantasy adventures.

## Locked product decisions

- **World:** one persistent shared world for all players.
- **Grimoire:** random acquisition with server-controlled rarity tables and anti-abuse protections.
- **Combat:** hybrid; the engine resolves combat while players choose meaningful actions through text.
- **Interface:** word-based chat interaction. Gameplay navigation has no reply keyboards or inline keyboards.
- **Locales:** Persian and English are first-class languages.

## Current implementation — Foundation

- Python 3.11+ project and dependency configuration.
- aiogram 3 application entry point.
- MongoDB async client and player repository.
- Unique indexes for Telegram IDs and normalized character names.
- Expiring, database-backed registration sessions.
- Persian/English message catalogues.
- Exact phrase router with Persian character normalization and collision detection.
- Initial text phrases: «شروع ماجراجویی», «دنیای من», «راهنما» and English equivalents.
- GitHub Actions workflow for Ruff and pytest.

The first character-registration flow is intentionally small: it creates a persistent level-1 character. Grimoire generation, shared-world simulation and combat are later phases and are not represented as implemented yet.

## Architecture

```text
razen/
  bot/                 Telegram handlers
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
