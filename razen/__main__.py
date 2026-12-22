"""Application entry point."""

import asyncio

from razen.rpg.world import run

if __name__ == "__main__":
    asyncio.run(run())
