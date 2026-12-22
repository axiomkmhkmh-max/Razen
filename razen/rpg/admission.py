"""Pure rules and cards for the life story: birth, childhood, grimoire, exam, captains."""

import secrets

from razen.rpg import books, ui
from razen.rpg.world import SQUADS

FLOW = 3
EARLY = ("gate", "name", "region", "q", "birthday", "tower")
STAGE_PHOTOS = ("gate", "tower", "grimoire", "broom", "control", "creation", "duel", "offers")
RUNES = ("🔥", "💧", "🌪", "🪨", "✨", "🌙")
# Dragon chase: every clue has exactly one right maneuver, so it must be read.
MANEUVERS = {"climb": "🔼 اوج بگیر", "dive": "🔽 شیرجه بزن", "roll": "🌀 چرخش",
             "brake": "✋ ترمز ناگهانی"}
BOOST = "🔥 جهش مانا (۲ مانا)"
EVENTS = {
    "climb": (
        "🌊 دریاچه زیر پات قل‌قل می‌کنه. یه چیز خیلی بزرگ داره از آب می‌پره بیرون!",
        "🏔 ته دره بن‌بسته. تنها راه، از روی قله‌هاست.",
        "🌫 مه سمی کف جنگل رو پر کرده و داره بالا میاد.",
    ),
    "dive": (
        "⛈ دیوار طوفان تا آسمون رفته. فقط نزدیک زمین یه شکاف مونده.",
        "🐲 اژدها اوج گرفته و داره نفس آتیشش رو از بالا جمع می‌کنه. زیرت یه غاره.",
        "🌉 جلوت یه پل سنگی غول‌پیکره. روش پر از تیغه، زیرش خالی.",
    ),
    "roll": (
        "🏹 رگبار تیغه‌های یخی مستقیم میاد سمتت. بینشون فقط یه درز باریکه.",
        "🗿 دو تا ستون سنگی دارن کج می‌شن. لاشون به پهنای شونه‌ته.",
        "🕸 تارهای جادویی همه‌جا کشیده شده. باید مثل مته ازشون رد شی.",
    ),
    "brake": (
        "☄️ یه صخره‌ی آتیشی داره از چپ به راست، درست از جلوت رد می‌شه.",
        "🐉 سایه‌ی اژدها افتاده روت. با تمام سرعت داره میاد که بگیردت.",
        "⚡ صاعقه هر چند ثانیه همون نقطه‌ی روبه‌روت رو می‌زنه. الانم داره برق جمع می‌کنه.",
    ),
}
ROUNDS = 6
START_GAP = 3
FULL_GAP = 8
OMENS = (
    "🌩 شبی که به دنیا اومدی، آسمون بدون ابر رعد زد.",
    "🌠 لحظه‌ی تولدت، یه ستاره‌ی دنباله‌دار از بالای خونه رد شد.",
    "🍀 مادرت قسم می‌خوره همون صبح، جلوی در شبدر چهاربرگ سبز شده بود.",
    "❄️ وسط تابستون برف اومد. پیرهای ده هنوز ازش حرف می‌زنن.",
    "🕯 همه‌ی شمع‌ها خاموش شدن... ولی اتاق روشن موند. از خود تو.",
)
AGES = (5, 10, 14)
# question: answers of (text, grimoires it favours or a combat style)
QUESTIONS = (
    ("مانای کوچیکت بیدار شده و خونه به هم ریخته.\nچی بیشتر آرومت می‌کنه؟", (
        ("🔥 زل زدن به آتیش", ("fire", "ash")),
        ("🌊 صدای آب و بارون", ("water", "sound")),
        ("🌿 بوی خاک و جنگل", ("earth", "plant")),
        ("🌪 دویدن تو باد", ("wind", "cotton")))),
    ("راهزن‌ها به ده حمله کردن و دوستت گیر افتاده.\nاولین کارت؟", (
        ("💥 مستقیم می‌زنم به دشمن", ("fire", "wind")),
        ("🛡 خودم رو سپرش می‌کنم", ("earth", "cotton")),
        ("🪤 دشمن رو تله می‌ندازم", ("thread", "ash")),
        ("💚 اول دوستم رو نجات می‌دم", ("water", "plant")))),
    ("یه سال تا مراسم مونده. یه شوالیه‌ی پیر می‌پرسه:\n«وقت جنگ، تو کدومی؟»",
     tuple((label, key) for key, label in ui.STYLES.items())),
)
ECHOES = (
    ("شعله‌ها با نفس تو بالا و پایین می‌رفتن.",
     "قطره‌های بارون یه لحظه تو هوا وایستادن.",
     "زیر پات جوونه زد.",
     "باد دنبالت می‌دوید، نه تو دنبال باد."),
    ("با دست خالی دویدی جلو. راهزن‌ها جا خوردن!",
     "ضربه رو خوردی ولی تکون نخوردی.",
     "سردسته‌شون نفهمید پاش کِی گیر کرد.",
     "دوستت هنوز می‌گه جونش رو مدیون توئه."),
)
QUOTES = {
    "dawn": "«استعدادت رو دیدم. حیفه هدر بره.»",
    "eagle": "«دستت نلرزید. ما همچین آدمی می‌خوایم.»",
    "lion": "«از جنگیدن نترسیدی! بیا پیش ما!»",
    "rose": "«جادوت فقط قوی نیست... قشنگه.»",
    "bull": "«نمره؟ کی اهمیت می‌ده. ازت خوشم اومد.»",
}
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
    return {"flow": FLOW, "step": "gate", "n": 0, "returning": returning,
            "omen": secrets.randbelow(len(OMENS))}


def photo_key(reg: dict) -> str:
    step = reg["step"]
    return {"name": "gate", "region": "gate", "q": "gate", "birthday": "tower",
            "reveal": "grimoire", "memorize": "control", "repeat": "control"}.get(step, step)


def runes(length: int) -> list[str]:
    return [secrets.choice(RUNES) for _ in range(length)]


def next_event(used: list) -> list:
    """A fresh [maneuver, clue number] that hasn't shown up in this chase."""
    left = [[move, i] for move, clues in EVENTS.items() for i in range(len(clues))
            if [move, i] not in used]
    return secrets.choice(left)


def new_chase() -> dict:
    event = next_event([])
    return {"step": "broom", "i": 0, "gap": START_GAP, "mana": 5, "scores": {},
            "event": event, "used": [event], "last": ""}


def fly(r: dict, value: str) -> bool:
    """One turn of the chase. False when the press isn't allowed."""
    if value == "boost":
        if r["mana"] < 2:
            return False
        r["mana"] -= 2
        r["gap"] += 2
        r["last"] = "🔥 مثل شهاب پریدی جلو!"
    elif value in MANEUVERS:
        right = value == r["event"][0]
        r["gap"] += 1 if right else -1
        r["last"] = "✅ مانور بی‌نقص!" if right else "💥 خوردی! اژدها نزدیک‌تر شد."
    else:
        return False
    r["i"] += 1
    if r["gap"] <= 0 or r["i"] == ROUNDS:
        score = min(25, max(0, r["gap"]) * 25 // FULL_GAP)
        result = (f"🏁 از دست اژدها در رفتی! پرواز: {score}/25" if r["gap"] > 0
                  else "🐉 اژدها گرفتت! ممتحن لحظه‌ی آخر نجاتت داد. پرواز: 0/25")
        r["scores"] = {"broom": score}
        r |= {"step": "memorize", "i": 0, "hits": 0, "seq": runes(4), "flight": result}
    else:
        r["event"] = next_event(r["used"])
        r["used"] = r["used"] + [r["event"]]
    return True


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


def rank(total: int) -> str:
    if total >= 85:
        return "👑 نابغه‌ی نسل"
    if total >= 65:
        return "🌟 آینده‌دار"
    if total >= 40:
        return "⚔️ جنگجو"
    return "🌱 دیرشکوفا"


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
        r["echo"] = ECHOES[r["i"]][int(value)] if r["i"] < len(ECHOES) else ""
        r["i"] += 1
        if r["i"] == len(QUESTIONS):
            r["step"] = "birthday"
    elif step == "birthday" and action == "go":
        r["step"] = "tower"
    elif step == "reveal" and action == "exam":
        r |= new_chase()
    elif step == "broom" and "event" not in r:
        r |= new_chase()  # someone who was mid-way through the old flight test
    elif step == "broom" and action == "fly":
        if not fly(r, value):
            return reg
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
            r |= {"step": "duel", "i": 0, "hits": 0, "last": "",
                  "tell": secrets.choice(list(TELLS))}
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
        if reg.get("returning"):
            body = ("قانون جدید: همه باید آزمون بدن. پیشرفتت سر جاشه.\n\n"
                    "قبلش، برگرد به خاطرات بچگیت...")
            return card("🍀 RAZEN", body, [b("💭 به یاد بیار", "go")])
        body = (f"{OMENS[reg.get('omen', 0)]}\n\n"
                "👶 صدای گریه‌ی یه نوزاد...\nتو به دنیا اومدی.\n\n"
                "👶 تولد ← 🧒 کودکی ← 📖 گریمور ← ⚔️ آزمون ← 🏰 جوخه")
        return card("🍀 RAZEN", body, [b("👁 چشماتو باز کن", "go")])
    if step == "name":
        return card("👶 اولین روز",
                    "مادرت بغلت کرده و آروم می‌پرسه:\n«اسمتو چی بذاریم؟»\n\n"
                    "✍️ اسمت رو بفرست (۳ تا ۲۰ حرف)")
    if step == "rename":
        return card("📜 دفتر نگهبان", "یه اسم دیگه انتخاب کن.\n\n✍️ ۳ تا ۲۰ حرف")
    if step == "region":
        rows = [[b(label, "region", key)] for key, label in ui.KINGDOMS.items()]
        return card("🗺 زادگاه", f"«{reg['name']}»... چه اسم قشنگی.\n\nتو کدوم پادشاهی بزرگ می‌شی؟",
                    *rows)
    if step == "q":
        question, answers = QUESTIONS[reg["i"]]
        echo = f"✨ {reg['echo']}\n\n⏳ سال‌ها گذشت...\n\n" if reg.get("echo") else ""
        rows = [[b(text, "q", str(i))] for i, (text, _) in enumerate(answers)]
        return card(f"🧒 {AGES[reg['i']]} سالگی", echo + question, *rows)
    if step == "birthday":
        who = reg.get("name", "جادوگر")
        body = (f"🔔 دنگ... دنگ... دنگ...\n\n{who}، امروز ۱۵ ساله شدی.\n\n"
                "ناقوس برج گریمور کل پادشاهی رو می‌لرزونه.\nراه بیفت. کتابت منتظرته.")
        return card("🎂 ۱۵ سالگی", body, [b("🚶 به سمت برج گریمور", "go")])
    if step == "tower":
        return card("📚 برج گریمور", "هزاران کتاب تو هوا می‌چرخن.\nسالن ساکته. نوبت توئه...",
                    [b("✋ دستت رو دراز کن", "ok")])
    if step == "reveal":
        book = books.BOOKS[reg["book"]]
        skills = "\n".join(f"▫️ {name}" for name, _ in book["skills"])
        body = (f"{'🍀' * leaves(reg['book'])}\nشبدر {leaves(reg['book'])} برگ!\n\n"
                f"✨ {book['icon']} {book['name']} ✨\n{books.TIERS[book['tier']][0]}\n\n{skills}"
                "\n\nکاپیتان‌های جوخه‌ها دارن تماشا می‌کنن...")
        return card("📖 گریمور تو", body, [b("⚔️ به میدان آزمون", "exam")])
    if step == "broom":
        if "event" not in reg:
            return card("🐉 آزمون ۱ عوض شده", "یه اژدها منتظرته.",
                        [b("🧹 سوار جارو شو", "fly", "start")])
        move, clue = reg["event"]
        gap = max(0, reg["gap"])
        track = "🐉" + "▫️" * min(gap, 10) + "🧹"
        intro = reg["last"] or ("اژدهای برج آزاد شده! ۶ مرحله دووم بیار و فاصله بگیر.\n"
                                "سرنخ رو بخون و مانور درست رو انتخاب کن.")
        body = (f"{intro}\n\n{track}\nفاصله: {gap}   🔷 مانا: {reg['mana']}\n\n"
                f"{EVENTS[move][clue]}")
        buttons = [b(label, "fly", key) for key, label in MANEUVERS.items()]
        rows = [buttons[:2], buttons[2:]]
        if reg["mana"] >= 2:
            rows.append([b(BOOST, "fly", "boost")])
        return card(f"🐉 آزمون ۱: فرار از اژدها {reg['i'] + 1}/{ROUNDS}", body, *rows)
    if step == "memorize":
        flight = f"{reg['flight']}\n\n" if reg["i"] == 0 and reg.get("flight") else ""
        body = f"{flight}ترتیب رون‌ها رو حفظ کن:\n\n{'  '.join(reg['seq'])}"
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
    total = sum(scores.values())
    names = {"broom": "🧹 پرواز", "control": "🔷 کنترل", "creation": "🎨 خلق",
             "duel": "⚔️ نبرد"}
    sheet = "\n".join(f"{names[k]}: {ui.bar(v, 25)} {v}/25" for k, v in scores.items())
    wanting = offers(scores)
    hands = "\n\n".join(f"✋ {SQUADS[k][0]}\n{QUOTES.get(k, SQUADS[k][1])}" for k in wanting)
    rows = [[b(SQUADS[k][0], "join", k)] for k in wanting]
    body = (f"{sheet}\nجمع: {total}/100 — {rank(total)}\n\n"
            f"سکوت... {len(wanting)} کاپیتان دست بلند کردن:\n\n{hands}\n\nانتخاب با توئه.")
    return card("🏰 تصمیم کاپیتان‌ها", body, *rows)
