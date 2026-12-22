"""Pure rules and cards for the story admission: ceremony, exam and captain offers."""

import secrets

from razen.rpg import books, ui
from razen.rpg.world import SQUADS

FLOW = 2
EARLY = ("gate", "name", "region", "q", "tower")
STAGE_PHOTOS = ("gate", "tower", "grimoire", "broom", "control", "creation", "duel", "offers")
RUNES = ("🔥", "💧", "🌪", "🪨", "✨", "🌙")
SIDES = {"left": "⬅️ چپ", "up": "⬆️ بالا", "right": "➡️ راست", "down": "⬇️ پایین"}
OPPOSITE = {"left": "right", "right": "left", "up": "down", "down": "up"}
OBSTACLES = {
    "left": "🗼 یه برج سنگی از سمت «چپ» داره جلوت سبز می‌شه!",
    "right": "🦅 یه پرنده‌ی غول‌پیکر از «راست» شیرجه می‌زنه!",
    "up": "⚡ ابر صاعقه از «بالا» داره می‌ریزه!",
    "down": "🌋 ستون آتیش از «پایین» فوران می‌کنه!",
}
# question: answers of (text, grimoires it favours or a combat style)
QUESTIONS = (
    ("تو بچگی چی بیشتر آرومت می‌کرد؟", (
        ("🔥 زل زدن به آتیش", ("fire", "ash")),
        ("🌊 صدای آب و بارون", ("water", "sound")),
        ("🌿 بوی خاک و جنگل", ("earth", "plant")),
        ("🌪 دویدن تو باد", ("wind", "cotton")))),
    ("دوستت تو خطره. اولین کارت؟", (
        ("💥 مستقیم می‌زنم به دشمن", ("fire", "wind")),
        ("🛡 خودم رو سپرش می‌کنم", ("earth", "cotton")),
        ("🪤 دشمن رو تله می‌ندازم", ("thread", "ash")),
        ("💚 اول دوستم رو نجات می‌دم", ("water", "plant")))),
    ("وقت جنگ، کدومی؟", tuple((label, key) for key, label in ui.STYLES.items())),
)
# (situation, answers of (text, points))
CREATIONS = (
    ("یه بچه داره از پل می‌افته. با جادوت چی می‌سازی؟",
     (("یه تور نرم زیر پاش", 2), ("یه دست جادویی که بگیردش", 1),
      ("یه مجسمه از خودم", 0))),
    ("دشمنت نامرئی شده. چی خلق می‌کنی؟",
     (("یه شمشیر خیلی بزرگ", 0), ("مه رنگی که همه‌جا بشینه", 2),
      ("دیوار دور خودم", 1))),
    ("دریچه‌ی سیاه‌چال داره بسته می‌شه!",
     (("یه گوه لای در", 2), ("یه تاج درخشان", 0), ("تند دویدن با پر جادویی", 1))),
)
# intent text -> correct move
TELLS = {
    "شونه‌ش رفته عقب و وزنش افتاده جلو...": "guard",
    "داره زیر لب ورد می‌خونه و کتابش ورق می‌خوره...": "quick",
    "نفس‌نفس می‌زنه و گاردش اومده پایین...": "heavy",
}
MOVES = {"quick": "⚡ ضربه‌ی سریع", "guard": "🛡 دفاع", "heavy": "💥 ضربه‌ی سنگین"}
DUEL_TURNS = 4


def start(returning: bool) -> dict:
    return {"flow": FLOW, "step": "gate", "n": 0, "returning": returning}


def photo_key(reg: dict) -> str:
    step = reg["step"]
    return {"name": "gate", "region": "gate", "q": "gate", "reveal": "grimoire",
            "memorize": "control", "repeat": "control"}.get(step, step)


def runes(length: int) -> list[str]:
    return [secrets.choice(RUNES) for _ in range(length)]


def offers(scores: dict) -> list[str]:
    """Which captains raise their hand. The Black Bulls never turn anyone away."""
    total = sum(scores.values())
    wants = {
        "dawn": total >= 70,
        "eagle": scores["control"] >= 17 and total >= 50,
        "lion": scores["duel"] >= 17,
        "rose": scores["creation"] >= 17 or scores["broom"] >= 17,
        "bull": True,
    }
    return [key for key, yes in wants.items() if yes]


def choose_book(picks: list[str]) -> str:
    normal = [k for k, b in books.BOOKS.items() if b["tier"] == "n"]
    return secrets.choice(normal + picks * 4)


def leaves(book: str) -> int:
    return {"n": 3, "x": 5}.get(books.BOOKS[book]["tier"], 4)


def advance(reg: dict, action: str, value: str) -> dict:
    """Apply one button press. Unknown presses leave the state unchanged."""
    r, step = dict(reg), reg["step"]
    if step == "gate" and action == "go":
        r |= ({"step": "q", "i": 0, "picks": []} if r.get("returning") else {"step": "name"})
    elif step == "region" and value in ui.KINGDOMS:
        r |= {"region": value, "step": "q", "i": 0, "picks": []}
    elif step == "q" and value.isdigit():
        answers = QUESTIONS[r["i"]][1]
        if int(value) >= len(answers):
            return reg
        chosen = answers[int(value)][1]
        if isinstance(chosen, str):
            r["style"] = chosen
        else:
            r["picks"] = r["picks"] + list(chosen)
        r["i"] += 1
        if r["i"] == len(QUESTIONS):
            r["step"] = "tower"
    elif step == "reveal" and action == "exam":
        r |= {"step": "broom", "i": 0, "hits": 0, "scores": {},
              "side": secrets.choice(list(SIDES))}
    elif step == "broom" and value in SIDES:
        r["hits"] += value == OPPOSITE[r["side"]]
        r["i"] += 1
        r["side"] = secrets.choice(list(SIDES))
        if r["i"] == 4:
            r["scores"] = {"broom": r["hits"] * 25 // 4}
            r |= {"step": "memorize", "i": 0, "hits": 0, "seq": runes(4)}
    elif step == "memorize" and action == "ready":
        r |= {"step": "repeat", "pos": 0}
    elif step == "repeat" and value.isdigit() and int(value) < len(RUNES):
        right = RUNES[int(value)] == r["seq"][r["pos"]]
        r["hits"] += right
        r["pos"] += 1
        if not right or r["pos"] == len(r["seq"]):
            if r["i"] == 0:
                r |= {"step": "memorize", "i": 1, "seq": runes(5)}
            else:
                r["scores"] = r["scores"] | {"control": r["hits"] * 25 // 9}
                r |= {"step": "creation", "i": 0, "hits": 0}
    elif step == "creation" and value in ("0", "1", "2"):
        r["hits"] += CREATIONS[r["i"]][1][int(value)][1]
        r["i"] += 1
        if r["i"] == len(CREATIONS):
            r["scores"] = r["scores"] | {"creation": r["hits"] * 25 // 6}
            r |= {"step": "duel", "i": 0, "hits": 0, "tell": secrets.choice(list(TELLS))}
    elif step == "duel" and value in MOVES:
        right = TELLS[r["tell"]] == value
        r["hits"] += right
        r["last"] = "✅ خوندیش!" if right else "❌ غافلگیر شدی."
        r["i"] += 1
        r["tell"] = secrets.choice(list(TELLS))
        if r["i"] == DUEL_TURNS:
            r["scores"] = r["scores"] | {"duel": r["hits"] * 25 // DUEL_TURNS}
            r["step"] = "offers"
    else:
        return reg
    r["n"] = reg["n"] + 1
    return r


def render(reg: dict, note: str = ""):
    step, n = reg["step"], reg["n"]
    lead = f"{note}\n\n" if note else ""

    def b(text: str, action: str, value: str = "x") -> tuple[str, str]:
        return text, f"reg:{action}:{value}:{n}"

    def card(title: str, body: str, *rows):
        return ui.card(title, lead + body, *rows)

    if step == "gate":
        body = ("🔔 دنگ... دنگ... دنگ...\n\nناقوس برج گریمور کل پادشاهی رو می‌لرزونه.\n"
                "امروز روزیه که تقدیرت نوشته می‌شه:\n\n📖 گریمور ← ⚔️ آزمون ← 🏰 جوخه")
        if reg.get("returning"):
            body += "\n\nقانون جدید: همه باید آزمون بدن. پیشرفتت سر جاشه."
        return card("🍀 RAZEN", body, [b("🚪 عبور از دروازه", "go")])
    if step in ("name", "rename"):
        return card("📜 دفتر نگهبان", "«اسمت چیه، جادوگر؟»\n\n✍️ اسمت رو بفرست (۳ تا ۲۰ حرف)")
    if step == "region":
        rows = [[b(label, "region", key)] for key, label in ui.KINGDOMS.items()]
        return card("🗺 زادگاه", f"«{reg['name']}»... از کدوم پادشاهی اومدی؟", *rows)
    if step == "q":
        question, answers = QUESTIONS[reg["i"]]
        rows = [[b(text, "q", str(i))] for i, (text, _) in enumerate(answers)]
        return card(f"🔮 پرسش روح {reg['i'] + 1}/{len(QUESTIONS)}", question, *rows)
    if step == "tower":
        return card("📚 برج گریمور", "هزاران کتاب تو هوا می‌چرخن.\nسالن ساکته. نوبت توئه...",
                    [b("✋ دستت رو دراز کن", "ok")])
    if step == "reveal":
        book = books.BOOKS[reg["book"]]
        skills = "\n".join(f"▫️ {name}" for name, _ in book["skills"])
        body = (f"{'🍀' * leaves(reg['book'])}\nشبدر {leaves(reg['book'])} برگ!\n\n"
                f"✨ {book['icon']} {book['name']} ✨\n{books.TIERS[book['tier']][0]}\n\n{skills}")
        return card("📖 گریمور تو", body, [b("⚔️ به میدان آزمون", "exam")])
    if step == "broom":
        buttons = [b(label, "fly", key) for key, label in SIDES.items()]
        body = (f"از خطر دور شو: به سمت «مخالف» بپر.\n\n{OBSTACLES[reg['side']]}")
        return card(f"🧹 آزمون ۱: پرواز {reg['i'] + 1}/4", body, buttons[:2], buttons[2:])
    if step == "memorize":
        body = f"ترتیب رون‌ها رو حفظ کن:\n\n{'  '.join(reg['seq'])}"
        return card(f"🔷 آزمون ۲: کنترل مانا {reg['i'] + 1}/2", body,
                    [b("🙈 حفظ کردم", "ready")])
    if step == "repeat":
        buttons = [b(rune, "rune", str(i)) for i, rune in enumerate(RUNES)]
        body = f"به همون ترتیب بزن.\n\n◉ {reg['pos']} از {len(reg['seq'])}"
        return card("🔷 کنترل مانا", body, buttons[:3], buttons[3:])
    if step == "creation":
        situation, answers = CREATIONS[reg["i"]]
        rows = [[b(text, "make", str(i))] for i, (text, _) in enumerate(answers)]
        return card(f"🎨 آزمون ۳: خلق جادو {reg['i'] + 1}/{len(CREATIONS)}", situation, *rows)
    if step == "duel":
        last = f"{reg['last']}\n\n" if reg.get("last") else ""
        rows = [[b(label, "move", key)] for key, label in MOVES.items()]
        return card(f"⚔️ آزمون ۴: نبرد {reg['i'] + 1}/{DUEL_TURNS}",
                    f"{last}حریفت {reg['tell']}", *rows)
    scores = reg["scores"]
    names = {"broom": "🧹 پرواز", "control": "🔷 کنترل", "creation": "🎨 خلق",
             "duel": "⚔️ نبرد"}
    sheet = "\n".join(f"{names[k]}: {ui.bar(v, 25)} {v}/25" for k, v in scores.items())
    wanting = offers(scores)
    hands = "\n\n".join(f"✋ {SQUADS[k][0]}\n{SQUADS[k][1]}" for k in wanting)
    rows = [[b(SQUADS[k][0], "join", k)] for k in wanting]
    body = (f"{sheet}\nجمع: {sum(scores.values())}/100\n\n"
            f"سکوت... کاپیتان‌ها دست بلند می‌کنن:\n\n{hands}\n\nانتخاب با توئه.")
    return card("🏰 تصمیم کاپیتان‌ها", body, *rows)
