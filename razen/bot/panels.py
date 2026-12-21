"""Colored inline buttons for game panels. Typed commands keep working."""

from contextvars import ContextVar

from aiogram import Bot, Dispatcher, F, Router
from aiogram.methods import SendMessage
from aiogram.types import (CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           Message, Update)

BLUE, GREEN, RED = "primary", "success", "danger"
PREFIX = "p:"

# key: (Persian label, English label, Persian command, English command, color)
BUTTONS = {
    "home": ("🏠 منو", "🏠 Menu", "راهنما", "help", BLUE),
    "begin": ("✨ شروع ماجراجویی", "✨ Begin", "شروع ماجراجویی", "begin adventure", GREEN),
    "profile": ("👤 پروفایل", "👤 Profile", "دنیای من", "my world", BLUE),
    "grimoire": ("📖 گریمور", "📖 Grimoire", "مراسم گریمور", "grimoire ceremony", GREEN),
    "spells": ("🔮 دفتر جادو", "🔮 Spellbook", "دفتر جادو", "spellbook", BLUE),
    "train": ("💪 تمرین", "💪 Train", "تمرین", "train magic", GREEN),
    "battle": ("⚔️ نبرد", "⚔️ Battle", "شروع نبرد", "start battle", RED),
    "strike": ("🗡 ضربه", "🗡 Strike", "ضربه", "strike", RED),
    "guard": ("🛡 دفاع", "🛡 Guard", "دفاع", "guard", BLUE),
    "dodge": ("💨 جا خالی", "💨 Dodge", "جا خالی", "dodge", GREEN),
    "explore": ("🧭 اکتشاف", "🧭 Explore", "اکتشاف", "explore", BLUE),
    "forest": ("🌲 جنگل", "🌲 Forest", "جنگل زمرد", "emerald forest", GREEN),
    "ruins": ("🏛 ویرانه‌ها", "🏛 Ruins", "ویرانه‌های باستانی", "ancient ruins", BLUE),
    "g_central": ("⛏ جمع‌آوری مرکز", "⛏ Gather central", "جمع‌آوری قلمرو مرکزی",
                  "gather central", GREEN),
    "g_forest": ("🪵 جمع‌آوری جنگل", "🪵 Gather forest", "جمع‌آوری جنگل زمرد",
                 "gather forest", GREEN),
    "g_ruins": ("🏺 جمع‌آوری ویرانه", "🏺 Gather ruins", "جمع‌آوری ویرانه‌ها",
                "gather ruins", GREEN),
    "bag": ("🎒 کیف", "🎒 Inventory", "کیف من", "inventory", BLUE),
    "gear": ("🧰 تجهیزات", "🧰 Equipment", "تجهیزات من", "my equipment", BLUE),
    "market": ("🛒 بازار", "🛒 Market", "بازار", "market", GREEN),
    "craft": ("🔨 ساخت", "🔨 Crafting", "دستورهای ساخت", "crafting", BLUE),
    "squad": ("👥 جوخه", "👥 Squad", "جوخه من", "my squad", BLUE),
    "rank": ("🏆 رتبه‌بندی", "🏆 Ranking", "رتبه‌بندی", "leaderboard", BLUE),
    "squad_rank": ("🏅 رتبه جوخه‌ها", "🏅 Squad ranking", "رتبه‌بندی جوخه‌ها",
                   "squad leaderboard", BLUE),
    "daily": ("🎲 بازی روزانه", "🎲 Daily game", "مینی‌گیم روزانه", "daily mini game", GREEN),
    "event": ("🌍 رویداد", "🌍 Event", "رویداد جهانی", "world event", BLUE),
    "wboss": ("🐉 باس جهانی", "🐉 World boss", "وضعیت باس جهانی", "world boss", RED),
    "wboss_hit": ("⚔️ حمله به باس", "⚔️ Attack boss", "حمله به باس جهانی",
                  "attack world boss", RED),
    "trial": ("🌿 سیاه‌چال جنگل", "🌿 Emerald trial", "سیاه‌چال جنگل", "emerald trial", RED),
    "vault": ("💰 خزانه باستانی", "💰 Ancient vault", "خزانه باستانی", "ancient vault", RED),
    "d_strike": ("🗡 ضربه", "🗡 Strike", "ضربه در دانجن", "dungeon strike", RED),
    "d_guard": ("🛡 دفاع", "🛡 Guard", "دفاع در دانجن", "dungeon guard", BLUE),
    "d_dodge": ("💨 جا خالی", "💨 Dodge", "جا خالی در دانجن", "dungeon dodge", GREEN),
    "d_status": ("📊 وضعیت دانجن", "📊 Dungeon status", "وضعیت دانجن", "dungeon status", BLUE),
    "b_strike": ("🗡 ضربه", "🗡 Strike", "ضربه به باس", "boss strike", RED),
    "b_guard": ("🛡 دفاع", "🛡 Guard", "دفاع در برابر باس", "boss guard", BLUE),
    "b_dodge": ("💨 جا خالی", "💨 Dodge", "جا خالی از باس", "boss dodge", GREEN),
    "b_status": ("📊 وضعیت نبرد", "📊 Fight status", "وضعیت نبرد باس",
                 "boss fight status", BLUE),
    "bosses": ("👹 باس‌ها", "👹 Bosses", "فهرست باس‌ها", "list bosses", RED),
    "dungeons": ("🕳 دانجن‌ها", "🕳 Dungeons", "فهرست دانجن‌ها", "list dungeons", BLUE),
    "items": ("💎 آیتم‌ها", "💎 Items", "فهرست آیتم‌ها", "list items", GREEN),
}

PANELS = {
    "main": [["profile", "battle"], ["explore", "daily"], ["bag", "market"],
             ["spells", "train"], ["trial", "vault"], ["squad", "rank"],
             ["wboss", "event"], ["bosses", "dungeons", "items"]],
    "welcome": [["begin"], ["home"]],
    "profile": [["grimoire", "spells"], ["train", "gear"], ["bag", "home"]],
    "battle": [["strike", "guard", "dodge"], ["spells", "home"]],
    "explore": [["explore", "forest", "ruins"], ["g_central"], ["g_forest", "g_ruins"],
                ["home"]],
    "trade": [["bag", "market"], ["gear", "craft"], ["home"]],
    "social": [["squad", "rank"], ["squad_rank", "home"]],
    "wboss": [["wboss_hit"], ["wboss", "home"]],
    "dungeon": [["d_strike", "d_guard", "d_dodge"], ["d_status", "home"]],
    "boss": [["b_strike", "b_guard", "b_dodge"], ["b_status", "home"]],
    "catalogue": [["bosses", "dungeons", "items"], ["home"]],
    "home": [["home"]],
}

# Checked in order: (panel, command prefixes). Longer, more specific entries come first.
PREFIX_PANELS = [
    ("home", ("وضعیت دانجن گروهی", "coop dungeon status")),
    ("dungeon", ("شروع دانجن", "start dungeon", "انتخاب مسیر", "choose path",
                 "جادو در دانجن", "dungeon cast")),
    ("boss", ("شروع نبرد باس", "start boss fight", "جادو روی باس", "boss cast")),
    ("catalogue", ("فهرست ", "list ", "مشخصات ", "inspect ")),
    ("battle", ("جادو ", "cast ")),
    ("trade", ("خرید ", "buy ", "فروش ", "sell ", "تجهیز ", "equip ", "forge ",
               "craft ", "ساخت آیتم ", "ساخت تجهیزات ")),
    ("social", ("ساخت جوخه ", "create squad ", "عضویت جوخه ", "join squad ")),
]

EXACT_KEYS = {
    "main": ("home",),
    "profile": ("profile", "grimoire", "spells", "train"),
    "battle": ("battle", "strike", "guard", "dodge"),
    "explore": ("explore", "forest", "ruins", "g_central", "g_forest", "g_ruins"),
    "trade": ("bag", "gear", "market", "craft"),
    "social": ("squad", "rank", "squad_rank"),
    "wboss": ("wboss", "wboss_hit"),
    "dungeon": ("d_strike", "d_guard", "d_dodge", "d_status"),
    "boss": ("b_strike", "b_guard", "b_dodge", "b_status"),
    "catalogue": ("bosses", "dungeons", "items"),
}
EXACT_PANELS = {
    command: panel
    for panel, keys in EXACT_KEYS.items()
    for key in keys
    for command in BUTTONS[key][2:4]
}


def panel_for(text: str) -> str | None:
    phrase = text.strip().casefold()
    if phrase.startswith("/start"):
        return "welcome"
    # Registration asks for a name next, so it gets no buttons.
    if phrase in BUTTONS["begin"][2:4]:
        return None
    if phrase in EXACT_PANELS:
        return EXACT_PANELS[phrase]
    for panel, prefixes in PREFIX_PANELS:
        if phrase.startswith(prefixes):
            return panel
    return "home"


def keyboard(panel: str, locale: str) -> InlineKeyboardMarkup:
    index = 0 if locale == "fa" else 1
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=BUTTONS[key][index], style=BUTTONS[key][4],
                              callback_data=PREFIX + key) for key in row]
        for row in PANELS[panel]
    ])


def setup_panels(dispatcher: Dispatcher, bot: Bot, players, locale_for) -> None:
    current: ContextVar[tuple[int, str, str] | None] = ContextVar("panel", default=None)

    async def remember(handler, message: Message, data):
        user = message.from_user
        locale = locale_for(user.language_code if user else None, "fa")
        token = current.set((message.chat.id, message.text or "", locale))
        try:
            return await handler(message, data)
        finally:
            current.reset(token)

    async def attach(make_request, bot_, method):
        context = current.get()
        if (context and isinstance(method, SendMessage) and method.reply_markup is None
                and method.chat_id == context[0]):
            panel = panel_for(context[1])
            if panel and not await players.registration_pending(context[0]):
                method = method.model_copy(update={"reply_markup": keyboard(panel, context[2])})
        return await make_request(bot_, method)

    router = Router()

    @router.callback_query(F.data.startswith(PREFIX))
    async def pressed(callback: CallbackQuery, event_update: Update) -> None:
        button = BUTTONS.get(callback.data.removeprefix(PREFIX))
        message = callback.message
        if button is None or not isinstance(message, Message):
            await callback.answer()
            return
        locale = locale_for(callback.from_user.language_code, "fa")
        if await players.registration_pending(callback.from_user.id):
            text = "اول اسم شخصیتت رو بنویس." if locale == "fa" else "Type your name first."
            await callback.answer(text, show_alert=True)
            return
        await callback.answer()
        command = button[2] if locale == "fa" else button[3]
        typed = message.model_copy(update={
            "text": command, "from_user": callback.from_user,
            "entities": None, "reply_markup": None,
        })
        # Reuse the typed-command pipeline, including ban and maintenance checks.
        await dispatcher.feed_update(
            bot, Update(update_id=event_update.update_id, message=typed))

    dispatcher.message.outer_middleware(remember)
    bot.session.middleware(attach)
    dispatcher.include_router(router)
