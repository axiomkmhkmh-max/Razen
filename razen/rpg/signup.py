"""Story-driven registration and combat-style bonuses."""

from pymongo.errors import DuplicateKeyError

from razen.rpg import engine, ui

CANCEL = [("↺ از اول", "reg:restart")]
LORE = {
    "clover": "سرزمین امپراتور جادو و شوالیه‌های جادو",
    "heart": "قلمرو ملکه و ارواح طبیعت",
    "diamond": "ارتش سرد و ابزارهای جادویی",
    "spade": "سایه‌ی شیاطین و درخت کلیپوت",
}


def prompt(reg: dict, note: str = ""):
    step = reg["step"]
    lead = f"{note}\n\n" if note else ""
    if step == "name":
        return ui.card(
            "🍀 دروازه‌ی دنیای جادو",
            lead + "ماه مارسه. ناقوس‌های برج گریمور به صدا دراومدن.\n"
            "پونزده‌ساله‌ها از سراسر دنیا اومدن تا کتابشون انتخابشون کنه.\n\n"
            "نگهبان دروازه دفترش رو باز می‌کنه:\n«اسمت چیه، جادوگر؟»\n\n"
            "✍️ اسمت رو بفرست (۳ تا ۲۰ حرف)")
    if step == "region":
        lore = "\n".join(f"{label}: {LORE[key]}" for key, label in ui.KINGDOMS.items())
        rows = [[(label, f"reg:region:{key}")] for key, label in ui.KINGDOMS.items()]
        return ui.card("🗺 زادگاه", lead + f"«{reg['name']}»... از کدوم پادشاهی اومدی؟\n\n{lore}",
                       *rows, CANCEL)
    if step == "style":
        rows = [[(label, f"reg:style:{key}")] for key, label in ui.STYLES.items()]
        return ui.card("⚔️ آزمون رزم",
                       lead + "یه غول سنگی جلوت قد می‌کشه! چیکار می‌کنی؟", *rows, CANCEL)
    if step == "tower":
        return ui.card(
            "📚 برج گریمور",
            "درهای سنگی باز می‌شن. هزاران کتاب تو هوا می‌چرخن.\n"
            "یکی‌یکی دست بقیه می‌رسن... سالن ساکت می‌شه.\n\n"
            "یه نور از بالاترین قفسه داره میاد سمت تو.",
            [("✋ دستت رو دراز کن", "reg:ok")], CANCEL)
    body = (f"نام: {reg['name']}\nپادشاهی: {ui.KINGDOMS[reg['region']]}\n"
            f"سبک: {ui.STYLES[reg['style']]}\n\nمراسم اعطای گریمور شروع بشه؟")
    return ui.card("📜 برگه‌ی جادوگر", lead + body,
                   [("🏛 ورود به برج گریمور", "reg:tower")], CANCEL)


async def handle(players, p: dict, data: str, text: str | None):
    """Advance registration. Returns a screen, or None when it has just finished."""
    reg = dict(p["v2"]["reg"])
    uid = {"telegram_id": p["telegram_id"]}
    step, note = reg["step"], ""
    if data == "reg:restart":
        reg = {"step": "name"}
    elif step == "name" and text is not None and not text.startswith("/"):
        name = " ".join(text.split())
        if not 3 <= len(name) <= 20:
            note = "اسم باید ۳ تا ۲۰ حرف باشه."
        elif await players.find_one({"name_normalized": name.casefold()}):
            note = "این اسم گرفته شده."
        else:
            reg |= {"name": name, "step": "region"}
    elif step == "region" and data.removeprefix("reg:region:") in ui.KINGDOMS:
        reg |= {"region": data.removeprefix("reg:region:"), "step": "style"}
    elif step == "style" and data.removeprefix("reg:style:") in ui.STYLES:
        reg |= {"style": data.removeprefix("reg:style:"), "step": "confirm"}
    elif step == "confirm" and data == "reg:tower":
        reg["step"] = "tower"
    elif step == "tower" and data == "reg:ok":
        try:
            await players.update_one(uid | {"v2.reg.step": "tower"}, {"$set": {
                "name": reg["name"], "name_normalized": reg["name"].casefold(),
                "region": reg["region"], "combat_style": reg["style"],
                "level": 1, "experience": 0, "gold": 100, "v2.reg": None,
            }})
            return None
        except DuplicateKeyError:
            reg, note = {"step": "name"}, "این اسم همین الان گرفته شد."
    await players.update_one(uid, {"$set": {"v2.reg": reg}})
    return prompt(reg, note)


def play_styled(battle: dict, action: str, level: int, style: str | None):
    new, log, status = engine.play(battle, action, level)
    if status in ("refused", "fled"):
        return new, log, status
    if style == "aggressive":
        new["enemy_hp"] = max(0, new["enemy_hp"] - (battle["enemy_hp"] - new["enemy_hp"]) // 6)
        if new["enemy_hp"] == 0:
            new["hp"], status = battle["hp"], "won"
    elif style == "defensive" and status == "fight" and new["hp"] < battle["hp"]:
        # Only a survived hit is softened: a lethal hit stays lethal.
        new["hp"] += (battle["hp"] - new["hp"]) // 5
    elif style == "tactical" and action == "spell":
        new["mana"] += 5
    return new, log, status
