"""Black Clover grimoires, mastery unlocks and ability effects."""

import random
import secrets

from razen.rpg.books_extra import EXTRA

# rarity: (label, mastery multiplier, PvE power, free-roll weight, Stars price)
# Legend has no direct price: it only comes from the Stars wheel.
TIERS = {
    "n": ("🍀 عادی", 1.0, 1.0, 75, 0),
    "e": ("💎 اپیک", 1.5, 1.08, 0, 7),
    "l": ("👑 لجند", 2.0, 1.15, 0, 0),
    "m": ("🔮 متیک", 2.5, 1.22, 0, 20),
    "x": ("🌟 افسانه‌ای", 3.0, 1.3, 0, 30),
}
# Chance (percent) of each rarity when the tower hands out the first grimoire.
GIFT_ODDS = {"n": 56, "e": 29, "l": 13, "m": 1.5, "x": 0.5}
WHEEL_PRICE = 15
# Abilities: name + kind. a=attack h=heavy s=shield c=control r=heal
# d=drain g=guarded strike b=blessing
_DATA = """
fire|n|🔥|آتش • فانا|گلوله آتش a,نیزه آتش h,دیوار آتش s,انفجار آتش h,طوفان سالاماندر h
water|n|💧|آب • نوئل|گلوله آب a,اژدهای آبی h,زره آب s,نیزه آب h,غرش اژدهای دریا h
wind|n|🌪|باد • یونو|تیغه باد a,گردباد c,پرواز باد s,گلوله باد h,طوفان بزرگ h
earth|n|🪨|زمین • سول|مشت سنگی a,دیوار سنگی s,ستون زمین h,زلزله c,خشم زمین h
plant|n|🌿|گیاه • میموزا|گلوله گیاهی a,ریشه گیرنده c,گل درمانگر r,باغ محافظ s,باغ جادویی r
cotton|n|☁️|پنبه • چارمی|گوسفند پنبه‌ای a,زره پنبه‌ای s,مشت پنبه‌ای h,گوسفند آشپز r,لشکر گوسفندها h
thread|n|🧵|نخ • ونسا|نخ گیرنده c,تیغه نخ a,سپر نخ s,کنترل نخ h,نخ سرنوشت r
ash|n|🌫|خاکستر • زورا|گلوله خاکستر a,پرده خاکستر s,تله خاکستر c,بازتاب جادو h,تله بزرگ h
sound|n|🔊|صدا • کاهونو|موج صوتی a,فریاد بلند h,نغمه آرامش r,صدای گیج‌کننده c,سمفونی h
bolt|e|⚡|برق • لاک|صاعقه سریع a,توپ رعد h,زره برق s,میدان الکتریکی c,خدای رعد h
ice|e|❄️|یخ • هیث|نیزه یخی a,دیوار یخی s,زندان یخی c,طوفان یخ h,عصر یخ c
mirror|e|🪞|آینه • گاش|پرتو آینه a,آینه دوقلو h,بازتاب جادو s,پرتو چندگانه h,تالار آینه h
steel|e|⚙️|فولاد • کلاوس|نیزه فولادی a,زره فولادی s,باران فولاد h,دیوار فولادی s,قلعه فولادی h
mercury|e|☿|جیوه • نوزل|نیزه جیوه a,زره جیوه s,گلوله جیوه h,موج جیوه h,عقاب نقره‌ای h
poison|e|☠️|سم • گوردون|گلوله سمی a,مه سمی h,زنجیر سمی c,نفرین سمی c,دریای سم h
crystal|e|🔷|کریستال • مارس|نیزه کریستالی a,زره کریستالی s,باران کریستال h,زندان کریستالی c,غول کریستالی h
beast|e|🐺|جانور • وتو|پنجه وحشی a,غرش جانور c,قدرت وحشی h,بدن هیولایی r,خشم وحشی h
smoke|e|💨|دود • نیرون|مشت دود a,پرده دود s,بند دود c,موج دود h,زندان دود c
dark|l|🖤|تاریکی • یامی|برش بعدی a,سیاه‌چاله s,ماه سیاه c,برش امپراتور h,برش جهان h
light|l|✨|نور • پاتری|شمشیر نور a,پیکان نور h,باران شمشیر h,انفجار نور c,شمشیرهای آسمانی h
spatial|l|🌀|فضا • فینرال|دروازه حمله a,دروازه گریز s,سقوط فضایی h,دروازه گیج‌کننده c,دروازه بزرگ h
dream|l|💤|رؤیا • دوروتی|حباب رؤیا a,خواب‌آلودگی c,رؤیای شفا r,دنیای رؤیا s,قلمرو رؤیا h
paint|l|🎨|نقاشی • ریل|ضربه رنگ a,نقاشی آتش h,نقاشی سپر s,نقاشی یخ c,شاهکار h
blood|l|🩸|خون • ونیکا|تیغه خون a,زره خون s,نیزه خون h,مکش خون r,اقیانوس خون h
seal|l|🔒|مهر و موم • سکری|مهر ضربه a,مهر حرکت c,حصار مهر s,مهر شفا r,مهر بزرگ c
sword|l|🗡|شمشیر • لیخت|برش سریع a,شمشیر دفاعی s,برش سنگین h,رقص شمشیر h,شمشیر نهایی h
tree|l|🌳|درخت جهان • ویلیام|شاخه کوبنده a,ریشه‌بند c,پوسته درخت s,شیره حیات r,ریشه سلطه h
copy|l|🪄|کپی • ریا|کپی جادو a,کپی سپر s,کپی طلسم h,کپی درمان r,کپی ترکیبی h
time|m|⏳|زمان • جولیس|گلوله زمان a,حباب زمان c,جذب زمان r,توقف زمان c,امپراتوری زمان h
gravity|m|🪐|جاذبه • دانته|گوی جاذبه a,میدان جاذبه c,پرتاب جاذبه h,سقوط آسمانی h,جهان سنگین h
star|m|🌌|ستاره • یونو|ستاره شلیک‌شونده a,میدان ستاره‌ای s,انتقال ستاره‌ای c,باران ستاره h,صورت فلکی h
soul|m|👁|روح • لوسیوس|لمس روح a,زنجیر روح c,سپر روح s,تغییر روح r,بازآفرینی روح h
word|m|🗣|کلام روح • زاگرید|نیزه کلام a,شمشیر کلام h,زنجیر کلام c,دروازه کلام s,فرمان مطلق h
ruin|m|💥|فضای نابودگر • لنگریس|کره فضایی a,موج فضایی h,دیوار فضایی s,باران فضایی h,پاک‌سازی فضایی h
body|m|💪|بدن • دانته|مشت تقویت‌شده a,بازسازی بدن r,پوست سخت s,یورش h,بدن شیطانی h
anti|x|⚫|ضد جادو • آستا و لیبی|برش قاتل شیطان a,گلوله ضد جادو c,برش دوربرد h,شاخ شیطان r,اتحاد شیطان h
sylph|x|🧚|روح باد • بل|تیغه روح a,سپر باد s,گردباد روح c,کمان باد h,اتحاد با بل h
salamander|x|🦎|روح آتش • سالاماندر|شعله روح a,دم سالاماندر h,زره شعله s,انفجار سرخ h,خورشید سالاماندر h
undine|x|🧜|روح آب • اوندین|موج روح a,حباب شفا r,سپر دریا s,نیزه اوندین h,دریای مقدس h
gnome|x|🗿|روح زمین • گنوم|سنگ روح a,قلعه گنوم s,لرزش c,غول سنگی h,خشم گنوم h
curse|x|🕯|نفرین‌زدایی • ونیکا|ضربه پاک‌ساز a,شکستن نفرین c,حصار پاکی s,شفای نفرین r,پاک‌سازی بزرگ h
"""  # noqa: E501

BOOKS = {}
for _line in _DATA.strip().splitlines() + EXTRA:
    _key, _tier, _icon, _name, _skills = _line.split("|")
    BOOKS[_key] = {
        "tier": _tier, "icon": _icon, "name": _name,
        "skills": [tuple(s.rsplit(" ", 1)) for s in _skills.split(",")],
    }

COSTS = (15, 25, 35, 45, 80)  # mana per slot, the last one is the ultimate
MASTERY = (0, 5, 15, 35, 100)  # wins needed before the rarity multiplier


def needed(book: str, slot: int) -> int:
    return round(MASTERY[slot] * TIERS[BOOKS[book]["tier"]][1])


def unlocked(book: str, wins: int) -> list[int]:
    return [slot for slot in range(5) if wins >= needed(book, slot)]


def roll(rng=None) -> str:
    rng = rng or secrets.SystemRandom()
    tier = rng.choices(list(TIERS), [t[3] for t in TIERS.values()])[0]
    return rng.choice([k for k, b in BOOKS.items() if b["tier"] == tier])


def draw(picks: list[str], rng=None) -> str:
    """First grimoire: roll a rarity, then a book. Childhood picks count double."""
    rng = rng or secrets.SystemRandom()
    tier = rng.choices(list(GIFT_ODDS), list(GIFT_ODDS.values()))[0]
    pool = [k for k, b in BOOKS.items() if b["tier"] == tier]
    return rng.choices(pool, [2 if k in picks else 1 for k in pool])[0]


def wheel_pool(owned: list[str]) -> list[str]:
    """Legend books the player does not have yet: the wheel never repeats."""
    return [k for k, b in BOOKS.items() if b["tier"] == "l" and k not in owned]


def starter(old: dict | None) -> str:
    """Old players keep their affinity; rare leaves map to rarer tiers."""
    if not old:
        return roll()
    rarity = old.get("rarity_key") or old.get("rarity")
    rarity = rarity.get("key") if isinstance(rarity, dict) else rarity
    tier = {"five_leaf": "l", "four_leaf": "e"}.get(rarity)
    if tier:
        return random.choice([k for k, b in BOOKS.items() if b["tier"] == tier])
    affinity = old.get("affinity_key") or old.get("affinity")
    affinity = "bolt" if affinity == "lightning" else affinity
    return affinity if affinity in BOOKS else roll()


def effect(kind: str, base: int, max_hp: int) -> tuple[int, int, int]:
    """Return (damage, heal, percent of incoming damage blocked)."""
    return {
        "a": (base, 0, 0),
        "h": (base * 8 // 5, 0, 0),
        "s": (base // 2, 0, 75),
        "c": (base * 3 // 5, 0, 100),
        "r": (0, max_hp * 3 // 10, 0),
        "d": (base, base // 2, 0),
        "g": (base, 0, 40),
        "b": (0, max_hp * 3 // 20, 60),
    }[kind]


def cast(battle: dict, book: str, slot: int, level: int, max_hp: int, rng=random):
    """One PvE ability turn. Returns (battle, log, status)."""
    b = dict(battle)
    if b["mana"] < COSTS[slot]:
        return b, "مانا کافی نیست.", "refused"
    name, kind = BOOKS[book]["skills"][slot]
    base = int((20 + level * 4 + rng.randint(0, 5)) * TIERS[BOOKS[book]["tier"]][2])
    if slot == 4:
        base *= 2
    damage, heal, block = effect(kind, base, max_hp)
    if b["intent"] == "open":
        damage = damage * 3 // 2
    b["mana"] -= COSTS[slot]
    b["turn"] += 1
    b["enemy_hp"] = max(0, b["enemy_hp"] - damage)
    b["hp"] = min(max_hp, b["hp"] + heal)
    log = f"«{name}»: {damage} آسیب" + (f"، +{heal} جان" if heal else "")
    if b["enemy_hp"] == 0:
        return b, log, "won"
    hit = {"hit": 8 + b["foe_level"] * 2, "heavy": 24 + b["foe_level"] * 4, "open": 0}
    taken = hit[b["intent"]] * (100 - block) // 100
    b["hp"] = max(0, b["hp"] - taken)
    if taken:
        log += f"\n{b['enemy']} {taken} آسیب زد."
    b["intent"] = rng.choices(("hit", "heavy", "open"), weights=(5, 3, 2))[0]
    return b, log, "lost" if b["hp"] == 0 else "fight"
