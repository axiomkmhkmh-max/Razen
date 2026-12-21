"""Opt-in Telegram API integration smoke test."""
import os

import pytest
from aiogram import Bot


@pytest.mark.asyncio
async def test_telegram_bot_token_is_valid():
    token = os.getenv("RAZEN_TEST_BOT_TOKEN")
    if not token:
        pytest.skip("RAZEN_TEST_BOT_TOKEN is not configured")
    bot = Bot(token=token)
    try:
        me = await bot.get_me()
        assert me.id > 0
        assert me.is_bot
    finally:
        await bot.session.close()
