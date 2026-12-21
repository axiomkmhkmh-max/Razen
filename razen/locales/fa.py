"""Persian player-facing strings."""

MESSAGES = {
    "coop_dungeon_created": "دانجن گروهی ساخته شد: {run_id}\nدانجن: {dungeon}\nمراحل: {stages} | انرژی مصرفی: {energy}\nبرای ورود: عضویت دانجن گروهی {run_id} healer",
    "coop_dungeon_join_format": "قالب: عضویت دانجن گروهی RUN_ID ROLE",
    "coop_dungeon_joined": "به دانجن گروهی {run_id} پیوستی. اعضا: {members}/5",
    "coop_dungeon_action_format": "قالب: حرکت دانجن گروهی RUN_ID strike|guard|heal|mark",
    "coop_dungeon_progress": "پیشروی دانجن گروهی\nمرحله: {stage}/{stages} | نوع: {phase}\nجان موج: {stage_hp} | جان باس: {boss_hp}\nسلامت گروه: {party_hp}",
    "coop_dungeon_cleared": "دانجن گروهی پاک‌سازی شد! هر عضو واجد شرایط {xp} تجربه و {gold} طلا می‌گیرد. ماده: {material}",
    "coop_dungeon_lost": "گروه در دانجن شکست خورد؛ این دور به پایان رسید.",
    "coop_dungeon_failed": "عملیات دانجن گروهی انجام نشد؛ شناسه، نقش یا وضعیت گروه را بررسی کن.",

    "raid_created": "رید ساخته شد: {raid_id}\nباس: {boss}\nبرای ورود: عضویت رید {raid_id} healer",
    "raid_create_failed": "ساخت رید انجام نشد؛ شناسه باس یا شخصیت را بررسی کن.",
    "raid_join_format": "قالب: عضویت رید RAID_ID ROLE (tank/healer/striker/support)",
    "raid_joined": "به رید {raid_id} پیوستی. اعضا: {members}/5",
    "raid_join_failed": "عضویت ممکن نیست؛ رید بسته، پر یا شناسه نقش نامعتبر است.",
    "raid_action_format": "قالب: حرکت رید RAID_ID strike|guard|heal|mark",
    "raid_action_result": "وضعیت رید | دور {round}\nجان باس: {boss_hp}\nسلامت گروه: {party_hp}\nاعضا: {members}",
    "raid_cleared": "پیروزی در Raid! هر عضو واجد شرایط {xp} تجربه و {gold} طلا می‌گیرد. آیتم: {drop}",
    "raid_action_failed": "حرکت رید ثبت نشد؛ عضویت، شناسه و حرکت را بررسی کن.",
    "dungeon_branch_chosen": "مسیر انتخاب شد. گره بعدی: {node}\nاثر مسیر: {modifier}",
    "branch_unavailable": "این دانجن مسیر شاخه‌ای فعالی ندارد.",
    "branch_invalid": "این انتخاب در گره فعلی معتبر نیست.",

    "welcome": "به RAZEN خوش اومدی، جادوگر جوان! ✨\nپشت این دروازه، سرزمینی پر از گریمورها، قلمروهای اسرارآمیز و ماجراجویی‌های بزرگ منتظرته.\nهر وقت آماده‌ای، روی «شروع ماجراجویی» بزن تا داستان جادویی خودت رو آغاز کنیم.",
    "registration_name": "✨ عالیه! حالا نوبت انتخاب نام جادویی توئه.\nنامی انتخاب کن که در سرزمین‌های RAZEN به یاد بمونه.\n\nنام باید بین ۲ تا ۲۴ نویسه باشه؛ همین‌جا برام بفرست.",
    "registration_intro": "🍀 دروازه گریمورها به روت باز شده!\n\nجادوگر، پیش از ورود باید مشخص کنی از کدام قلمرو می‌آیی. هر پادشاهی رازها و مسیر خودش را دارد.\n\nقلمروت را انتخاب کن؛ ماجراجویی تو از همین‌جا شروع می‌شود.",
    "registration_region": "🌍 قلمروت انتخاب شد! حالا سبک مبارزه‌ات رو مشخص کن؛ قدرتت رو چطور به میدان می‌آری؟",
    "registration_region_invalid": "این سرزمین معتبر نیست. یکی از چهار سرزمین پیشنهادی را بفرست.",
    "registration_style": "⚔️ حالا سبک مبارزه‌ات رو انتخاب کن:\nتهاجمی — تمرکز بر قدرت ضربه\nدفاعی — پایداری و مقاومت بیشتر\nتاکتیکی — تعادل و انعطاف در جادو\n\nهر مسیر، شیوه متفاوتی برای رشدت می‌سازه.",
    "registration_style_invalid": "سبک معتبر نیست. «تهاجمی»، «دفاعی» یا «تاکتیکی» را بفرست.",
    "registration_preview": "📜 پیمان جادوگر\n\nنام: {name}\nقلمرو: {region}\nسبک مبارزه: {style}\n\nاین هویت رو تأیید می‌کنی؟ با تأیید، جایگاهت در جهان RAZEN ثبت می‌شه. اگر خواستی هنوز می‌تونی برگردی و تغییرش بدی.",
    "registration_confirm_required": "برای ساخت شخصیت، «تأیید» را بفرست یا برای اصلاح «بازگشت» را انتخاب کن.",
    "registration_cancelled": "🌙 فعلاً از مراسم کنار کشیدی؛ هیچ مشکلی نیست. هر زمان دلت خواست، دروازه RAZEN دوباره به روت بازه. برای شروع دوباره، «شروع ماجراجویی» رو بفرست.",
    "registration_missing": "نشست ثبت‌نام پیدا نشد. دوباره «شروع ماجراجویی» را بفرست.",
    "region_clover": "پادشاهی شبدر",
    "region_heart": "پادشاهی قلب",
    "region_diamond": "پادشاهی الماس",
    "region_spade": "پادشاهی خاج",
    "style_aggressive": "تهاجمی",
    "style_defensive": "دفاعی",
    "style_tactical": "تاکتیکی",

    "registration_complete": "🌟 پیمان بسته شد، جادوگر {name}!\n\nقلمرو: {region}\nسبک مبارزه: {style}\n\nبه جهان RAZEN خوش اومدی. ماجراجویی تازه‌ات آغاز شده؛ حالا وقتشه به تالار گریمورها بری و گریمور مخصوص خودت رو دریافت کنی. 📖",
    "profile_missing": "هنوز هویت جادویی‌ات در جهان RAZEN ثبت نشده. بیا از دروازه عبور کنیم؛ «شروع ماجراجویی» رو بفرست تا شخصیتت رو بسازیم. ✨",
    "profile": "🌍 دنیای من\nنام: {name}\nسرزمین: {region}\nسبک مبارزه: {style}\nسطح: {level}\nتجربه: {xp}\nتوکن: {tokens}\nگریمور: {grimoire}\nاستعداد: {affinity}",
    "unknown": "این عبارت را نشناختم. برای راهنمایی بنویس «راهنما».",
    "help": (
        "راهنمای RAZEN\n"
        "شروع ماجراجویی — ساخت شخصیت\n"
        "دنیای من — مشاهده شخصیت\n"
        "مراسم گریمور — دریافت گریمور تصادفی\n"
        "تمرین جادو — کسب تجربه\n"
        "دفتر جادو — مشاهده جادوهای بازشده\n"
        "شروع نبرد — آغاز نبرد متناسب با سطح\n"
        "ضربه / دفاع / جا خالی / جادو fire_bolt — انتخاب حرکت نبرد\n"
        "اکتشاف / جنگل زمرد / ویرانه‌های باستانی — سفر\n"
        "جمع‌آوری جنگل زمرد — جمع‌آوری منابع\n"
        "سیاه‌چال جنگل / خزانه باستانی — دریافت پاداش سیاه‌چال\n"
        "کیف من — مشاهده منابع و طلا\n"
        "ساخت آیتم mana_potion — ساخت آیتم\n"
        "بازار / فروش ITEM تعداد قیمت / خرید LISTING_ID — تجارت\n"
        "ساخت جوخه نام / عضویت جوخه نام / جوخه من — سیستم گروه\n"
        "وضعیت باس جهانی / حمله به باس جهانی — باس مشترک\n"
        "ساخت تجهیزات rookie_staff / تجهیز rookie_staff — تجهیزات\n"
        "رتبه‌بندی / رتبه‌بندی جوخه‌ها — رقابت\n"
        "رویداد جهانی — رویدادهای زمان‌دار\n"
        "فعال‌سازی رویداد mana_surge / وضعیت مدیریت — مدیران\n"
        "مینی‌گیم روزانه — چالش روزانه و جایزه\n"
        "پاسخ مینی‌گیم عدد — ارسال پاسخ چالش\n"
        "فهرست باس‌ها 2 / فهرست دانجن‌ها 2 / فهرست آیتم‌ها 2 — مرور صفحات محتوا\n"
        "مشخصات باس boss_0001 / مشخصات سیاه‌چال dungeon_0001 / مشخصات آیتم item_0001\n"
        "شروع نبرد باس boss_0001 / ضربه به باس / دفاع در برابر باس / جا خالی از باس / جادو روی باس fire_bolt\n"
        "ساخت رید boss_0001 / عضویت رید RAID_ID healer / حرکت رید RAID_ID strike — رید گروهی\n"
        "ساخت دانجن گروهی dungeon_0008 / عضویت دانجن گروهی RUN_ID healer / حرکت دانجن گروهی RUN_ID strike / وضعیت دانجن گروهی RUN_ID\n"
        "انتخاب مسیر left / middle / right — انتخاب مسیر دانجن شاخه‌ای\n"
        "مدیریت تعمیرات روشن یا خاموش / تنظیم سطح ID LEVEL / اعلان همگانی متن — ابزار مدیر\n"
        "راهنما — نمایش این پیام"
    ),
    "name_invalid": "نام باید بین ۲ تا ۲۴ نویسه باشد. نام دیگری بفرست.",
    "name_taken": "این نام در حال حاضر قابل استفاده نیست. نام دیگری انتخاب کن.",
    "grimoire_awarded": "📖 مراسم گریمور کامل شد!\nنوع گریمور: {rarity}\nاستعداد جادویی: {affinity}",
    "grimoire_existing": "گریمور تو قبلاً ثبت شده و قابل قرعه‌کشی دوباره نیست.",
    "grimoire_retry": "ثبت گریمور کامل نشد. دوباره تلاش کن.",
    "trained": "تمرین کامل شد. {gained} تجربه گرفتی.\nسطح: {level} | تجربه فعلی: {xp}",
    "spellbook_empty": "هنوز هیچ جادویی برای استفاده باز نشده است. ابتدا گریمور بگیر.",
    "spellbook_title": "📖 دفتر جادوهای تو:",
    "battle_started": "نبرد با {enemy} آغاز شد!\nجان تو: {hp}\nجان حریف: {enemy_hp}\nحرکت: ضربه، دفاع، جا خالی یا جادو",
    "battle_exists": "نبرد فعالی داری. جان حریف: {hp}. حرکت بعدی را انتخاب کن.",
    "no_battle": "در حال حاضر نبرد فعالی نداری. بنویس «شروع نبرد».",
    "unknown_spell": "این جادو برای گریمور یا سطح فعلی تو در دسترس نیست.",
    "battle_strike": "ضربه انجام شد.\nجان تو: {hp} | جان حریف: {enemy_hp} | مانا: {mana}",
    "battle_guard": "حالت دفاعی فعال شد.\nجان تو: {hp} | جان حریف: {enemy_hp} | مانا: {mana}",
    "battle_dodge": "از حمله جاخالی دادی.\nجان تو: {hp} | جان حریف: {enemy_hp} | مانا: {mana}",
    "battle_spell": "جادو اجرا شد.\nجان تو: {hp} | جان حریف: {enemy_hp} | مانا: {mana}",
    "battle_low_mana": "مانای کافی برای اجرای این جادو نداری.",
    "battle_healed": "جادوی ترمیم اجرا شد.\nجان تو: {hp} | جان حریف: {enemy_hp} | مانا: {mana}",
    "battle_victory": "پیروزی! حریف شکست خورد و پاداش نبرد دریافت کردی.",
    "battle_defeat": "این نبرد را باختی. برای تلاش دوباره «شروع نبرد» را بفرست.",
    "explored": "به {region} سفر کردی.\nاکتشاف‌های ثبت‌شده در جهان مشترک: {total}\nسطح فعلی: {level}",
    "squad_created": "جوخه ساخته شد و تو رهبر آن هستی.",
    "squad_joined": "به جوخه پیوستی.",
    "squad_failed": "ساخت یا عضویت در جوخه انجام نشد. نام را بررسی کن یا ظرفیت جوخه را در نظر بگیر.",
    "no_squad": "هنوز عضو هیچ جوخه‌ای نیستی.",
    "squad_info": "جوخه: {name}\nاعضا: {members}/5\nاعتبار: {reputation}",
    "inventory_title": "موجودی و کیف پول | طلا: {gold} | توکن: {tokens}\nمنابع و آیتم‌ها:",
    "gathered": "در {region} منابع جمع‌آوری کردی: {resource} × {amount}\nسطح فعلی: {level}",
    "dungeon_cleared": "سیاه‌چال {dungeon} پاک‌سازی شد!\nتجربه: +{xp} | طلا: +{gold}",
    "level_low": "سطح تو برای ورود به این سیاه‌چال کافی نیست.",
    "energy_low": "انرژی کافی برای ورود به سیاه‌چال نداری.",
    "unknown_dungeon": "این سیاه‌چال وجود ندارد.",
    "crafted": "ساخت آیتم انجام شد: {item}",
    "materials_low": "مواد اولیه کافی برای ساخت این آیتم نداری.",
    "unknown_recipe": "دستور ساخت شناخته نشد.",
    "market_empty": "در حال حاضر آگهی فعالی در بازار وجود ندارد.",
    "market_title": "آگهی‌های فعال بازار:",
    "listing_created": "آگهی فروش ثبت شد.",
    "listing_failed": "آیتم یا تعداد موجودی برای ثبت آگهی کافی نیست.",
    "listing_format": "قالب: فروش ITEM_KEY تعداد قیمت",
    "craft_help": "ساخت آیتم mana_potion یا ساخت آیتم reinforced_core",
    "purchase_ok": "خرید با موفقیت انجام شد.",
    "purchase_failed": "خرید انجام نشد؛ آگهی یا موجودی طلا را بررسی کن.",

    "no_character": "ابتدا شخصیتت را بساز.",
    "boss_missing": "باس جهانی در دسترس نیست.",
    "boss_status": "وضعیت باس جهانی\\nجان: {hp} / {maximum}\\nوضعیت: {status}",
    "boss_hit": "حمله ثبت شد! آسیب: {damage}\\nجان باقی‌مانده باس: {hp} / {maximum}",
    "boss_defeated": "این باس در این چرخه شکست خورده است.",
    "cooldown": "این حرکت هنوز در زمان انتظار است؛ کمی بعد دوباره تلاش کن.",
    "leaderboard_empty": "هنوز بازیکنی برای رتبه‌بندی وجود ندارد.",
    "leaderboard_title": "رتبه‌بندی جادوگران",
    "event_none": "در حال حاضر رویداد فعالی وجود ندارد.",
    "event_active": "رویداد فعال جهان: {event}",
    "event_started": "رویداد جهانی فعال شد.",
    "admin_denied": "این عملیات فقط برای مدیر مجاز است.",
    "unknown_equipment": "این تجهیزات شناخته‌شده نیست.",
    "forged": "تجهیزات با موفقیت ساخته شد.",
    "item_missing": "این آیتم در موجودی تو نیست.",
    "equipped": "تجهیزات با موفقیت فعال شد.",
    "squad_rank_empty": "هنوز جوخه‌ای برای رتبه‌بندی وجود ندارد.",
    "squad_rank_title": "رتبه‌بندی جوخه‌های شوالیه جادو",
    "battle_conflict": "حرکت هم‌زمان دیگری ثبت شد؛ وضعیت نبرد را دوباره بررسی کن.",
    "minigame_prompt": "چالش روزانه RAZEN\\nالگو یا مسئله زیر را حل کن و پاسخ عددی را بفرست: پاسخ مینی‌گیم عدد\\n{prompt}",
    "minigame_no_game": "ابتدا «مینی‌گیم روزانه» را اجرا کن.",
    "minigame_wrong": "پاسخ درست نیست؛ دوباره تلاش کن.",
    "minigame_completed": "جایزه امروزت را قبلاً دریافت کرده‌ای.",
    "minigame_reward": "درست بود! پاداش روزانه: {xp} تجربه و {gold} طلا.",
    "boss_fight_started": "نبرد با {boss} آغاز شد!\\nجان باس: {hp} | جان تو: {player_hp}",
    "boss_fight_exists": "نبرد فعالی با {boss} داری. جان باس: {hp}",
    "boss_fight_turn": "نوبت انجام شد.\\nجان باس: {boss_hp} | جان تو: {player_hp} | مانا: {mana}\\nمهارت باس: {skill}",
    "boss_fight_victory": "پیروزی! باس شکست خورد.\\nجان باس: {boss_hp} | جان تو: {player_hp} | مانا: {mana}\\nآیتم دریافت‌شده: {drop}",
    "boss_fight_lost": "این نبرد را باختی.\\nجان باس: {boss_hp} | جان تو: {player_hp}",
    "no_fight": "نبرد باس فعالی نداری.",
    "low_mana": "مانای کافی نداری.",
    "unknown_boss": "این باس در کاتالوگ وجود ندارد.",
    "dungeon_run_started": "ورود به {dungeon} ثبت شد.\\nمراحل: {stages} | جان: {hp} | انرژی مصرف‌شده: {energy}",
    "dungeon_run_exists": "در حال حاضر دانجن {dungeon} را در مرحله {stage}/{stages} پیش می‌بری.",
    "dungeon_run_turn": "پیشروی دانجن {dungeon}\\nمرحله: {stage}/{stages} | جان مرحله: {stage_hp}\\nمکانیک مرحله: {mechanic}\\nجان باس نهایی: {boss_hp} | جان تو: {hp} | مانا: {mana}",
    "dungeon_run_cleared": "دانجن {dungeon} کامل شد!\\nپاداش: {xp} تجربه، {gold} طلا و {material}.",
    "dungeon_run_lost": "در دانجن {dungeon} شکست خوردی. مرحله: {stage}/{stages}.",
    "no_run": "دانجن فعالی نداری.",
    "run_exists": "از قبل یک دانجن فعال داری.",
    "catalogue_kind_boss": "باس‌ها",
    "catalogue_kind_dungeon": "دانجن‌ها",
    "catalogue_kind_item": "آیتم‌ها",
    "catalogue_page_invalid": "شماره صفحه معتبر نیست. بازه صفحات: ۱ تا {pages}.",
    "catalogue_list_header": "فهرست {kind} | صفحه {page}/{pages} | تعداد کل: {total}",
    "catalogue_list_boss": "{id} — {name} | سطح {level} | HP {hp} | ATK {attack}",
    "catalogue_list_dungeon": "{id} — {name} | سطح {level} | مراحل {stages} | {kind}",
    "catalogue_list_item": "{id} — {name} | {rank} | {slot} | {family} | اثر: {effect}",
    "catalogue_missing": "شناسه‌ای با این مشخصات پیدا نشد.",
    "catalogue_boss": "باس: {name}\\nسطح: {level} | HP: {hp} | ATK: {attack} | DEF: {defense}\\nسبک هوش مصنوعی: {style}\\nتوانایی‌ها:",
    "catalogue_dungeon": "سیاه‌چال: {name}\\nسطح ورود: {level} | مراحل: {stages} | نوع: {kind}\\nآسیب محیطی: {hazard}\\nپاداش: {xp} XP / {gold} Gold\\nباس نهایی: {boss}\\nمکانیک‌ها: {mechanics}",
    "catalogue_item": "آیتم: {item}\\nرده: {rank} | جایگاه: {slot} | خانواده: {family}\\nویژگی: {stat} +{value}\\nاثر ویژه: {effect} ({power})\\nهزینه ساخت: {cost}\\nارزش فروش: {sell} طلا.",
    "player_banned": "دسترسی این حساب به بازی موقتاً مسدود شده است.",
    "admin_updated": "عملیات مدیریتی با موفقیت انجام شد.",
    "admin_invalid_amount": "شناسه یا مقدار واردشده معتبر نیست.",
    "equipment_title": "تجهیزات فعال شخصیت:",
    "equipment_empty": "هنوز هیچ تجهیزاتی فعال نکرده‌ای.",
    "broadcast_result": "اعلان همگانی ارسال شد: {sent} از {total} حساب.",
    "maintenance_active": "جهان بازی موقتاً در حالت تعمیرات است؛ کمی بعد بازگرد.",
    "maintenance_format": "قالب: مدیریت تعمیرات روشن یا مدیریت تعمیرات خاموش",
    "admin_status": "مرکز مدیریت RAZEN\\nبازیکنان: {players}\\nباس‌های فعال: {bosses}\\nرویدادهای فعال: {events}\\nگزارش‌های ثبت‌شده: {audits}",

    "admin_panel": "مرکز عملیات RAZEN | سطح دسترسی: {role}\nمالک اصلی: {owner}\nبازیکنان: {players}\nباس‌های فعال: {bosses}\nرویدادهای فعال: {events}\nسوابق مدیریتی: {audits}\n\nدستورها:\nفهرست آیتم‌های مدیریت\nجستجوی آیتم نام یا شناسه\nدادن آیتم ID ITEM_ID تعداد\nدادن توکن PLAYER_ID تعداد\nساخت کد هدیه CODE TOKENS GOLD USES [HOURS]\nدریافت کد CODE (برای بازیکنان)\nتنظیم سطح PLAYER_ID LEVEL\nاعلان همگانی متن\nمدیریت تعمیرات روشن/خاموش",
    "admin_token_format": "قالب: دادن توکن PLAYER_ID AMOUNT",
    "admin_gift_format": "قالب: ساخت کد هدیه CODE TOKENS GOLD USES [HOURS]\nحداقل یکی از توکن یا طلا باید بیشتر از صفر باشد.",
    "admin_item_format": "قالب: دادن آیتم PLAYER_ID ITEM_ID AMOUNT",
    "admin_items_title": "فهرست آیتم‌های RAZEN:",
    "admin_items_empty": "آیتمی با این مشخصات پیدا نشد.",
    "gift_code_exists": "این کد هدیه قبلاً ساخته شده است.",
    "gift_code_created": "کد هدیه با موفقیت ساخته شد.",
    "gift_code_invalid": "کد هدیه نامعتبر، منقضی یا تمام‌شده است؛ یا قبلاً از آن استفاده کرده‌ای.",
    "gift_code_redeemed": "کد هدیه با موفقیت فعال شد و پاداش به حسابت اضافه شد.",

}
