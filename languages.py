# languages.py
TRANSLATIONS = {
    "uz": {
        # Welcome messages
        "welcome_private": "🎮 <b>Mafia Online Bot</b>\n\nAssalomu alaykum {name}!\n\nGuruhlarda mafiya o'ynang va eng kuchli o'yinchi bo'ling!\n\n🔹 /start - Botni ishga tushirish\n🔹 Guruhda /start - O'yin boshlash\n🔹 Quyidagi tugmalar orqali profil va statistika",
        
        # Buttons
        "profile_btn": "Profil",
        "daily_btn": "Kunlik bonus",
        "shop_btn": "Do'kon",
        "top_btn": "Top 10",
        "lang_btn": "Til",
        "join_btn": "✋ Qo'shilish",
        "leave_btn": "🚪 Chiqish",
        "start_btn": "🚀 Boshlash",
        "rules_btn": "📜 Qoidalar",
        "skip_btn": "O'tkazish",
        
        # Game messages
        "game_in_progress": "❌ O'yin davom etmoqda! Keyingi o'yinni kuting.",
        "joined_game": "✅ O'yinga qo'shildingiz!",
        "left_game": "🚪 O'yindan chiqdingiz!",
        "game_full": "❌ O'yin to'lib ketgan!",
        "already_joined": "❌ Siz allaqachon o'yindasiz!",
        "not_enough_players": "❌ O'yin boshlash uchun {min} ta o'yinchi kerak! Hozir {current} ta",
        "not_in_game": "❌ Siz o'yinda emassiz!",
        "game_started": "❌ O'yin allaqachon boshlangan!",
        "no_game": "❌ Bu guruhda faol o'yin yo'q! /start - bosing",
        "not_vote_time": "❌ Hozir ovoz berish vaqti emas!",
        "not_alive": "❌ Siz o'liksiz! Ovoz bera olmaysiz.",
        "not_night_time": "❌ Hozir tun emas!",
        "invalid_target": "❌ Noto'g'ri tanlov!",
        "cannot_vote_self": "❌ O'zingizga ovoz bera olmaysiz!",
        "vote_skipped": "⏭️ Ovoz berishni o'tkazib yubordingiz",
        "vote_cast": "✅ {target} ga ovoz berdingiz",
        
        # Profile
        "profile": """👤 <b>PROFIL</b>

━━━━━━━━━━━━━━━━━━━━━
🆔 <b>Ism:</b> {name}
⭐ <b>Daraja:</b> {level_name} (Lv.{level})
💰 <b>Coin:</b> {coins}
⭐ <b>XP:</b> {xp}

📊 <b>Statistika:</b>
🎮 O'yinlar: {played}
🏆 G'alabalar: {won}
🔪 Mafia g'alabalari: {mafia_wins}
━━━━━━━━━━━━━━━━━━━━━""",
        
        # Daily bonus
        "daily_bonus": """🎁 <b>KUNLIK BONUS!</b>

━━━━━━━━━━━━━━━━━━━━━
✅ <b>+{amount} coin</b>
🔥 <b>Streak:</b> {streak} kun

📅 Ertaga yana kelib bonus oling!""",
        
        "already_claimed": "❌ Bugungi bonusni allaqachon olgansiz!\n⏰ Keyingi bonus: {time}",
        
        # Shop
        "shop": """🛒 <b>DO'KON</b>

━━━━━━━━━━━━━━━━━━━━━
💰 <b>Sizda:</b> {coins} coin

🎨 <b>Rangli nick</b> - 100 coin
   Nikingiz rangli bo'ladi

👤 <b>Maxsus rol</b> - 500 coin
   O'yinda maxsus rol olish imkoniyati

━━━━━━━━━━━━━━━━━━━━━
👇 <b>Kerakli tugmani bosing:</b>""",
        
        # Rules
        "rules": """📜 <b>MAFIA O'YIN QOIDALARI</b>

━━━━━━━━━━━━━━━━━━━━━
🎯 <b>Maqsad:</b>
• ⚪ Oq tomon: Barcha mafiyalarni topib chiqarish
• ⚫ Qora tomon: Barcha fuqarolarni o'ldirish
• 🔪 Maniac: Hammani o'ldirib yolg'iz qolish

━━━━━━━━━━━━━━━━━━━━━
👥 <b>Rollar va qobiliyatlar:</b>

🔴 <b>Mafiya</b> - Har tunda bir odam o'ldiradi
👑 <b>Don</b> - Mafiya lideri, detektivga ko'rinmaydi
💊 <b>Doktor</b> - Har tunda bir odamni davolaydi
🔍 <b>Detektiv</b> - Har tunda bir odamni tekshiradi
⭐ <b>Sherif</b> - Bir marta otish mumkin
🛡️ <b>Bodyguard</b> - Himoya qiladi, hujumchi o'ladi
👤 <b>Fuqaro</b> - Oddiy fuqaro

━━━━━━━━━━━━━━━━━━━━━
📋 <b>O'yin jarayoni:</b>

1️⃣ <b>Tun</b> - Maxsus rollar harakat qiladi (DM orqali)
2️⃣ <b>Kun</b> - Muhokama va ovoz berish
3️⃣ Chiqarilgan o'yinchi o'ldi hisoblanadi

━━━━━━━━━━━━━━━━━━━━━
🏆 <b>G'alaba sharti:</b>
Qarama-qarshi tomondagi barcha o'yinchilar o'lsa

💡 <b>Maslahat:</b>
• Mafiyalarni topish uchun ularning gapiga e'tibor bering
• Ovoz berishda shoshilmang
• Rolingizni hech kimga aytmang!""",
        
        # Stats header
        "stats_header": "📊 <b>STATISTIKA</b>\n━━━━━━━━━━━━━━━━━━━━━\n",
        
        # Errors
        "error": "❌ Xatolik yuz berdi. Qaytadan urinib ko'ring!",
        
        # Winners
        "team_white": "⚪ OQ TOMON (Fuqarolar)",
        "team_black": "⚫ QORA TOMON (Mafiya)",
        "team_neutral": "🔪 MANIAC"
    },
    
    "ru": {
        "welcome_private": "🎮 <b>Mafia Online Bot</b>\n\nЗдравствуйте {name}!\n\nИграйте в мафию в группах и станьте лучшим игроком!\n\n🔹 /start - Запустить бота\n🔹 /start в группе - Начать игру",
        
        "profile_btn": "Профиль",
        "daily_btn": "Ежедневный бонус",
        "shop_btn": "Магазин",
        "top_btn": "Топ 10",
        "lang_btn": "Язык",
        "join_btn": "✋ Присоединиться",
        "leave_btn": "🚪 Выйти",
        "start_btn": "🚀 Начать",
        "rules_btn": "📜 Правила",
        "skip_btn": "Пропустить",
        
        "game_in_progress": "❌ Игра уже идет! Ждите следующую.",
        "joined_game": "✅ Вы присоединились к игре!",
        "left_game": "🚪 Вы вышли из игры!",
        "game_full": "❌ Игра заполнена!",
        "already_joined": "❌ Вы уже в игре!",
        "not_enough_players": "❌ Нужно {min} игроков для начала! Сейчас {current}",
        "not_in_game": "❌ Вы не в игре!",
        "game_started": "❌ Игра уже началась!",
        "no_game": "❌ Нет активной игры! Нажмите /start",
        "not_vote_time": "❌ Сейчас не время для голосования!",
        "not_alive": "❌ Вы мертвы! Не можете голосовать.",
        "not_night_time": "❌ Сейчас не ночь!",
        "invalid_target": "❌ Неверный выбор!",
        "cannot_vote_self": "❌ Нельзя голосовать за себя!",
        "vote_skipped": "⏭️ Вы пропустили голосование",
        "vote_cast": "✅ Вы проголосовали за {target}",
        
        "profile": """👤 <b>ПРОФИЛЬ</b>

━━━━━━━━━━━━━━━━━━━━━
🆔 <b>Имя:</b> {name}
⭐ <b>Уровень:</b> {level_name} (Lv.{level})
💰 <b>Монет:</b> {coins}
⭐ <b>XP:</b> {xp}

📊 <b>Статистика:</b>
🎮 Игр: {played}
🏆 Побед: {won}
🔪 Побед мафией: {mafia_wins}
━━━━━━━━━━━━━━━━━━━━━""",
        
        "daily_bonus": """🎁 <b>ЕЖЕДНЕВНЫЙ БОНУС!</b>

━━━━━━━━━━━━━━━━━━━━━
✅ <b>+{amount} монет</b>
🔥 <b>Серия:</b> {streak} дней

📅 Приходите завтра снова!""",
        
        "already_claimed": "❌ Вы уже получили сегодняшний бонус!\n⏰ Следующий бонус: {time}",
        
        "shop": """🛒 <b>МАГАЗИН</b>

━━━━━━━━━━━━━━━━━━━━━
💰 <b>У вас:</b> {coins} монет

🎨 <b>Цветной ник</b> - 100 монет
   Ваш ник станет цветным

👤 <b>Особая роль</b> - 500 монет
   Шанс получить особую роль в игре

━━━━━━━━━━━━━━━━━━━━━
👇 <b>Нажмите нужную кнопку:</b>""",
        
        "rules": """📜 <b>ПРАВИЛА ИГРЫ МАФИЯ</b>

━━━━━━━━━━━━━━━━━━━━━
🎯 <b>Цель:</b>
• ⚪ Мирные: Найти и исключить всех мафиози
• ⚫ Мафия: Убить всех мирных жителей
• 🔪 Маниак: Убить всех и остаться одному

━━━━━━━━━━━━━━━━━━━━━
👥 <b>Роли и способности:</b>

🔴 <b>Мафия</b> - Убивает каждую ночь
👑 <b>Дон</b> - Лидер мафии, невидим для детектива
💊 <b>Доктор</b> - Лечит одного человека каждую ночь
🔍 <b>Детектив</b> - Проверяет одного человека каждую ночь
⭐ <b>Шериф</b> - Может выстрелить один раз
🛡️ <b>Бодигард</b> - Защищает, нападающий умирает
👤 <b>Мирный</b> - Обычный гражданин

━━━━━━━━━━━━━━━━━━━━━
📋 <b>Ход игры:</b>

1️⃣ <b>Ночь</b> - Особые роли действуют (в ЛС)
2️⃣ <b>День</b> - Обсуждение и голосование
3️⃣ Исключенный игрок считается мертвым

━━━━━━━━━━━━━━━━━━━━━
🏆 <b>Условие победы:</b>
Когда все игроки противоположной команды мертвы

💡 <b>Совет:</b>
• Слушайте речь игроков, чтобы найти мафию
• Не спешите с голосованием
• Никому не говорите свою роль!""",
        
        "stats_header": "📊 <b>СТАТИСТИКА</b>\n━━━━━━━━━━━━━━━━━━━━━\n",
        
        "error": "❌ Ошибка! Попробуйте еще раз!",
        
        "team_white": "⚪ МИРНЫЕ ЖИТЕЛИ",
        "team_black": "⚫ МАФИЯ",
        "team_neutral": "🔪 МАНИАК"
    },
    
    "en": {
        "welcome_private": "🎮 <b>Mafia Online Bot</b>\n\nHello {name}!\n\nPlay Mafia in groups and become the best player!\n\n🔹 /start - Start the bot\n🔹 /start in group - Start a game",
        
        "profile_btn": "Profile",
        "daily_btn": "Daily bonus",
        "shop_btn": "Shop",
        "top_btn": "Top 10",
        "lang_btn": "Language",
        "join_btn": "✋ Join",
        "leave_btn": "🚪 Leave",
        "start_btn": "🚀 Start",
        "rules_btn": "📜 Rules",
        "skip_btn": "Skip",
        
        "game_in_progress": "❌ Game in progress! Wait for the next game.",
        "joined_game": "✅ You joined the game!",
        "left_game": "🚪 You left the game!",
        "game_full": "❌ Game is full!",
        "already_joined": "❌ You are already in the game!",
        "not_enough_players": "❌ Need {min} players to start! Currently {current}",
        "not_in_game": "❌ You are not in the game!",
        "game_started": "❌ Game already started!",
        "no_game": "❌ No active game! Type /start",
        "not_vote_time": "❌ Not voting time!",
        "not_alive": "❌ You are dead! Cannot vote.",
        "not_night_time": "❌ Not night time!",
        "invalid_target": "❌ Invalid choice!",
        "cannot_vote_self": "❌ Cannot vote for yourself!",
        "vote_skipped": "⏭️ You skipped voting",
        "vote_cast": "✅ You voted for {target}",
        
        "profile": """👤 <b>PROFILE</b>

━━━━━━━━━━━━━━━━━━━━━
🆔 <b>Name:</b> {name}
⭐ <b>Level:</b> {level_name} (Lv.{level})
💰 <b>Coins:</b> {coins}
⭐ <b>XP:</b> {xp}

📊 <b>Statistics:</b>
🎮 Games: {played}
🏆 Wins: {won}
🔪 Mafia wins: {mafia_wins}
━━━━━━━━━━━━━━━━━━━━━""",
        
        "daily_bonus": """🎁 <b>DAILY BONUS!</b>

━━━━━━━━━━━━━━━━━━━━━
✅ <b>+{amount} coins</b>
🔥 <b>Streak:</b> {streak} days

📅 Come back tomorrow for more!""",
        
        "already_claimed": "❌ You already claimed today's bonus!\n⏰ Next bonus: {time}",
        
        "shop": """🛒 <b>SHOP</b>

━━━━━━━━━━━━━━━━━━━━━
💰 <b>You have:</b> {coins} coins

🎨 <b>Colored nickname</b> - 100 coins
   Your nickname becomes colored

👤 <b>Special role</b> - 500 coins
   Chance to get a special role in game

━━━━━━━━━━━━━━━━━━━━━
👇 <b>Click the button:</b>""",
        
        "rules": """📜 <b>MAFIA GAME RULES</b>

━━━━━━━━━━━━━━━━━━━━━
🎯 <b>Goal:</b>
• ⚪ Town: Find and eliminate all mafia members
• ⚫ Mafia: Kill all town members
• 🔪 Maniac: Kill everyone and be the last one

━━━━━━━━━━━━━━━━━━━━━
👥 <b>Roles and abilities:</b>

🔴 <b>Mafia</b> - Kills one person every night
👑 <b>Don</b> - Mafia leader, invisible to detective
💊 <b>Doctor</b> - Heals one person every night
🔍 <b>Detective</b> - Checks one person every night
⭐ <b>Sheriff</b> - Can shoot once
🛡️ <b>Bodyguard</b> - Protects, attacker dies
👤 <b>Civilian</b> - Ordinary citizen

━━━━━━━━━━━━━━━━━━━━━
📋 <b>Game flow:</b>

1️⃣ <b>Night</b> - Special roles act (via DM)
2️⃣ <b>Day</b> - Discussion and voting
3️⃣ Eliminated player is considered dead

━━━━━━━━━━━━━━━━━━━━━
🏆 <b>Victory condition:</b>
When all players of the opposing team are dead

💡 <b>Tip:</b>
• Listen to players' speech to find mafia
• Don't rush to vote
• Don't tell anyone your role!""",
        
        "stats_header": "📊 <b>STATISTICS</b>\n━━━━━━━━━━━━━━━━━━━━━\n",
        
        "error": "❌ Error! Please try again!",
        
        "team_white": "⚪ TOWN",
        "team_black": "⚫ MAFIA",
        "team_neutral": "🔪 MANIAC"
    }
}

def t(user_id: int, key: str, lang: str = None, **kwargs) -> str:
    """Translate text for user"""
    if lang is None:
        from database import get_user
        user = get_user(user_id)
        lang = user['lang'] if user else 'uz'
    
    text = TRANSLATIONS.get(lang, TRANSLATIONS['uz']).get(key, key)
    
    if kwargs:
        try:
            text = text.format(**kwargs)
        except:
            pass
    
    return text