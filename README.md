# RAZEN

A shared-world, text-first magical MMORPG for Telegram, inspired by magical-knight fantasy adventures.

## Locked product decisions

- **World:** one persistent shared world for all players.
- **Grimoire:** random acquisition with server-controlled rarity tables and anti-abuse protections.
- **Combat:** hybrid; the engine resolves combat while players choose meaningful actions through text.
- **Interface:** word-based chat interaction. Gameplay navigation has no reply keyboards or inline keyboards.
- **Locales:** Persian and English are first-class languages.

## Implemented systems

- Python 3.11+, aiogram 3 and asynchronous PyMongo.
- Persian/English exact-phrase routing, persistent registration sessions and unique player/name indexes.
- One-time random grimoire award with atomic persistence.
- Character progression domain rules, experience awards and derived base-stat growth.
- Starter spell catalogue filtered by grimoire affinity and player level.
- Server-authoritative turn combat with mana costs, attack, guard and healing actions.
- Persistent battle sessions stored per player.
- Shared world exploration counters and region records.
- Initial magic-knight squad creation, membership and five-member capacity.\n- Region-specific resource gathering, level-gated dungeon rewards, player inventory and wallet.\n- Starter crafting recipes and server-persisted player-to-player market listings with purchase locking.
- Automated tests for phrase routing, grimoire rules, progression and combat.
- GitHub Actions CI using Ruff and pytest.

## Current text interactions

| Persian phrase | English phrase | Result |
|---|---|---|
| شروع ماجراجویی | begin adventure | Begin character registration |
| دنیای من | my world | Show character profile |
| مراسم گریمور | grimoire ceremony | Receive the one-time random grimoire |
| تمرین جادو | train magic | Gain 25 experience |
| دفتر جادو | spellbook | View spells unlocked by affinity and level |
| شروع نبرد | start battle | Start a persisted test encounter |
| ضربه / دفاع | strike / guard | Choose a combat action |
| جادو fire_bolt | cast fire_bolt | Cast an available spell |
| اکتشاف | explore | Record exploration in the shared world |
| جنگل زمرد | emerald forest | Explore a named region |
| ویرانه‌های باستانی | ancient ruins | Explore a named region |
| ساخت جوخه NAME | create squad NAME | Create a squad |
| عضویت جوخه NAME | join squad NAME | Join a squad |
| جوخه من | my squad | View squad details |

Spell keys currently available are defined in `razen/data/spells.py`. A spell can only be cast when its affinity matches the player's grimoire and its level requirement is met.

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
