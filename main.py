# main.py
import asyncio
import logging
from datetime import datetime
from typing import Dict
import random

from aiogram import Bot, Dispatcher, types
from aiogram.contrib.middlewares.logging import LoggingMiddleware
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters import ChatTypeFilter
from aiogram.types import ParseMode, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.utils import executor

from database import init_db, get_user, create_user, update_user_coins, update_user_xp, save_active_game, get_active_games, delete_active_game, add_game_event, get_group_settings, update_group_settings
from languages import t
from game import GameEngine, active_games, lobby_messages

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

TOKEN = "8474338376:AAFb0m-q03ChOwVAVtLs3lXOi_gfkNFQcps"  # O'z tokeningizni qo'ying
ADMIN_IDS = [5668810530]  # Admin ID larini qo'ying

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

# Global variables
active_games: Dict[int, GameEngine] = {}
lobby_messages: Dict[int, Dict] = {}
game_timers: Dict[int, asyncio.Task] = {}


@dp.message_handler(commands=['start'], chat_type=[types.ChatType.PRIVATE])
async def start_private(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    full_name = message.from_user.full_name
    
    create_user(user_id, username, full_name)
    
    user = get_user(user_id)
    lang = user['lang']
    
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("👤 " + t(user_id, "profile_btn"), callback_data="show_profile"),
        InlineKeyboardButton("🎁 " + t(user_id, "daily_btn"), callback_data="daily_bonus"),
        InlineKeyboardButton("🛒 " + t(user_id, "shop_btn"), callback_data="show_shop"),
        InlineKeyboardButton("🏆 " + t(user_id, "top_btn"), callback_data="show_top"),
        InlineKeyboardButton("🌐 " + t(user_id, "lang_btn"), callback_data="change_lang"),
        InlineKeyboardButton("📜 " + t(user_id, "rules_btn"), callback_data="show_rules")
    )
    
    await message.answer(
        t(user_id, "welcome_private", name=full_name),
        reply_markup=keyboard
    )


@dp.message_handler(commands=['start'], chat_type=[types.ChatType.GROUP, types.ChatType.SUPERGROUP])
async def start_group(message: types.Message):
    group_id = message.chat.id
    group_title = message.chat.title
    user_id = message.from_user.id
    
    create_user(user_id, message.from_user.username or message.from_user.first_name, message.from_user.full_name)
    
    settings = get_group_settings(group_id)
    lang = settings['lang']
    
    if group_id in active_games and active_games[group_id].state != "finished":
        await message.answer(t(user_id, "game_in_progress"))
        return
    
    if group_id not in active_games:
        active_games[group_id] = GameEngine(bot, group_id)
        active_games[group_id].settings = settings
    
    game = active_games[group_id]
    
    # Lobby xabarini yaratish
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton(t(user_id, "join_btn"), callback_data="lobby_join"),
        InlineKeyboardButton(t(user_id, "rules_btn"), callback_data="show_rules")
    )
    
    players_text = "\n".join([f"• {game.get_player_name(uid)}" for uid in game.players.keys()]) or "❌ Hali o'yinchi yo'q"
    
    text = f"""🎮 <b>MAFIA ONLINE</b>
    
━━━━━━━━━━━━━━━━━━━━━
👥 <b>O'yinchilar:</b> {len(game.players)}/{game.settings['max_players']}
⏱️ <b>Boshlash uchun:</b> {game.settings['min_players']} ta o'yinchi kerak

📋 <b>Ishtirokchilar:</b>
{players_text}
━━━━━━━━━━━━━━━━━━━━━

⚡ <b>Qo'shilish uchun tugmani bosing!</b>"""

    msg = await message.answer(text, reply_markup=keyboard)
    lobby_messages[group_id] = {
        "message_id": msg.message_id,
        "chat_id": group_id
    }
    game.lobby_message_id = msg.message_id


@dp.callback_query_handler(lambda c: c.data and c.data.startswith('lobby_'))
async def handle_lobby(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    group_id = callback_query.message.chat.id
    action = callback_query.data.replace('lobby_', '')
    
    create_user(user_id, callback_query.from_user.username or callback_query.from_user.first_name, callback_query.from_user.full_name)
    
    if group_id not in active_games:
        settings = get_group_settings(group_id)
        active_games[group_id] = GameEngine(bot, group_id)
        active_games[group_id].settings = settings
    
    game = active_games[group_id]
    
    if action == "join":
        if game.state != "waiting":
            await callback_query.answer(t(user_id, "game_started"), show_alert=True)
            return
        
        success = await game.add_player(user_id, callback_query.from_user.username or callback_query.from_user.first_name, callback_query.from_user.full_name)
        
        if success:
            await callback_query.answer(t(user_id, "joined_game"))
        else:
            await callback_query.answer(t(user_id, "game_full") if len(game.players) >= game.settings['max_players'] else t(user_id, "already_joined"), show_alert=True)
            return
    
    elif action == "leave":
        if game.state != "waiting":
            await callback_query.answer(t(user_id, "game_started"), show_alert=True)
            return
        
        await game.remove_player(user_id)
        await callback_query.answer(t(user_id, "left_game"))
    
    elif action == "start":
        if game.state != "waiting":
            await callback_query.answer(t(user_id, "game_started"), show_alert=True)
            return
        
        if len(game.players) < game.settings['min_players']:
            await callback_query.answer(t(user_id, "not_enough_players", min=game.settings['min_players']), show_alert=True)
            return
        
        if callback_query.from_user.id not in game.players:
            await callback_query.answer(t(user_id, "not_in_game"), show_alert=True)
            return
        
        await callback_query.answer("🎲 O'yin boshlanmoqda...")
        await game.start_game()
        return
    
    # Lobby xabarini yangilash
    keyboard = InlineKeyboardMarkup(row_width=2)
    buttons = []
    
    if game.state == "waiting":
        if user_id in game.players:
            buttons.append(InlineKeyboardButton(t(user_id, "leave_btn"), callback_data="lobby_leave"))
        else:
            buttons.append(InlineKeyboardButton(t(user_id, "join_btn"), callback_data="lobby_join"))
        
        if len(game.players) >= game.settings['min_players'] and user_id in game.players:
            buttons.append(InlineKeyboardButton(t(user_id, "start_btn"), callback_data="lobby_start"))
        
        buttons.append(InlineKeyboardButton(t(user_id, "rules_btn"), callback_data="show_rules"))
    
    keyboard.add(*buttons)
    
    players_text = "\n".join([f"• {game.get_player_name(uid)}" for uid in game.players.keys()]) or "❌ Hali o'yinchi yo'q"
    
    text = f"""🎮 <b>MAFIA ONLINE</b>
    
━━━━━━━━━━━━━━━━━━━━━
👥 <b>O'yinchilar:</b> {len(game.players)}/{game.settings['max_players']}
⏱️ <b>Boshlash uchun:</b> {game.settings['min_players']} ta o'yinchi kerak

📋 <b>Ishtirokchilar:</b>
{players_text}
━━━━━━━━━━━━━━━━━━━━━

⚡ <b>{'Oʻyin boshlanishini kuting...' if len(game.players) >= game.settings['min_players'] else 'Qoʻshilish uchun tugmani bosing!'}</b>"""
    
    try:
        await bot.edit_message_text(
            text,
            group_id,
            callback_query.message.message_id,
            reply_markup=keyboard
        )
    except:
        pass
    
    await callback_query.answer()


@dp.callback_query_handler(lambda c: c.data and c.data.startswith('vote_'))
async def handle_vote(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    group_id = callback_query.message.chat.id
    target = callback_query.data.replace('vote_', '')
    
    if group_id not in active_games:
        await callback_query.answer(t(user_id, "no_game"), show_alert=True)
        return
    
    game = active_games[group_id]
    
    if game.state != "vote":
        await callback_query.answer(t(user_id, "not_vote_time"), show_alert=True)
        return
    
    if user_id not in game.players or not game.players[user_id]["is_alive"]:
        await callback_query.answer(t(user_id, "not_alive"), show_alert=True)
        return
    
    if target == "skip":
        game.votes[user_id] = -1
        await callback_query.answer(t(user_id, "vote_skipped"))
    else:
        target_id = int(target)
        if target_id not in game.players or not game.players[target_id]["is_alive"]:
            await callback_query.answer(t(user_id, "invalid_target"), show_alert=True)
            return
        
        if target_id == user_id:
            await callback_query.answer(t(user_id, "cannot_vote_self"), show_alert=True)
            return
        
        game.votes[user_id] = target_id
        await callback_query.answer(t(user_id, "vote_cast", target=game.get_player_name(target_id)))
    
    # Ovoz berish tugmalarini yangilash
    alive_players = [uid for uid, p in game.players.items() if p["is_alive"]]
    voted_users = list(game.votes.keys())
    
    keyboard = InlineKeyboardMarkup(row_width=2)
    for uid in alive_players:
        name = game.get_player_name(uid)
        voted = "✅ " if uid in voted_users else "🗳️ "
        keyboard.add(InlineKeyboardButton(f"{voted}{name}", callback_data=f"vote_{uid}"))
    keyboard.add(InlineKeyboardButton("⏭️ " + t(user_id, "skip_btn"), callback_data="vote_skip"))
    
    await bot.edit_message_reply_markup(group_id, callback_query.message.message_id, reply_markup=keyboard)


@dp.callback_query_handler(lambda c: c.data and c.data.startswith('night_'))
async def handle_night_action(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    action_data = callback_query.data.split('_')
    action = action_data[1]
    target_id = int(action_data[2]) if len(action_data) > 2 else None
    
    if user_id not in active_games:
        await callback_query.answer("Xatolik", show_alert=True)
        return
    
    # O'yinni topish
    game = None
    for g in active_games.values():
        if user_id in g.players and g.state == "night":
            game = g
            break
    
    if not game:
        await callback_query.answer(t(user_id, "not_night_time"), show_alert=True)
        return
    
    role = game.roles.get(user_id)
    
    if action == "kill":
        if role in ["mafia", "don"]:
            game.night_actions[user_id] = target_id
            await callback_query.answer(f"🔪 {game.get_player_name(target_id)} o'ldirish uchun tanlandi")
            await bot.delete_message(callback_query.message.chat.id, callback_query.message.message_id)
    
    elif action == "heal":
        if role == "doctor":
            game.night_actions[user_id] = target_id
            await callback_query.answer(f"💊 {game.get_player_name(target_id)} davolanadi")
            await bot.delete_message(callback_query.message.chat.id, callback_query.message.message_id)
    
    elif action == "check":
        if role == "detective":
            game.night_actions[user_id] = target_id
            target_team = game.teams.get(target_id, "white")
            team_text = "⚫ QORA (Mafia)" if target_team == "black" else "⚪ OQ (Fuqaro)"
            await bot.send_message(user_id, f"🔍 {game.get_player_name(target_id)} - {team_text}")
            await callback_query.answer(f"🔍 Tekshirildi: {game.get_player_name(target_id)}")
            await bot.delete_message(callback_query.message.chat.id, callback_query.message.message_id)


@dp.callback_query_handler(lambda c: c.data == "show_profile")
async def show_profile(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    user = get_user(user_id)
    
    level_names = {1: "🥉 Rookie", 2: "🥈 Suspect", 3: "🥇 Detective", 4: "💎 Godfather", 5: "👑 Don"}
    level_name = level_names.get(user['level'], "🥉 Rookie")
    
    text = t(user_id, "profile",
             name=user['full_name'] or user['username'] or f"User{user_id}",
             level=user['level'],
             level_name=level_name,
             coins=user['coins'],
             xp=user['xp'],
             played=user['games_played'],
             won=user['games_won'],
             mafia_wins=user['mafia_wins'])
    
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("🔙 Orqaga", callback_data="back_to_menu"))
    
    await callback_query.message.edit_text(text, reply_markup=keyboard)


@dp.callback_query_handler(lambda c: c.data == "daily_bonus")
async def daily_bonus(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    user = get_user(user_id)
    
    last_daily = datetime.fromisoformat(user['last_daily']) if user['last_daily'] else None
    now = datetime.now()
    
    if last_daily and (now - last_daily).days < 1:
        next_daily = last_daily + timedelta(days=1)
        time_left = next_daily - now
        hours = time_left.seconds // 3600
        minutes = (time_left.seconds % 3600) // 60
        
        await callback_query.answer(t(user_id, "already_claimed", time=f"{hours}h {minutes}m"), show_alert=True)
        return
    
    # Streak hisoblash
    streak = user['daily_streak']
    if last_daily and (now - last_daily).days == 1:
        streak = min(streak + 1, 7)
    else:
        streak = 1
    
    # Bonus miqdori
    bonus_amounts = {1: 20, 2: 30, 3: 50, 4: 75, 5: 100, 6: 150, 7: 300}
    amount = bonus_amounts.get(streak, 20)
    
    update_user_coins(user_id, amount)
    
    conn = get_db()
    conn.execute("UPDATE users SET daily_streak = ?, last_daily = ? WHERE user_id = ?", 
                 (streak, now.isoformat(), user_id))
    conn.commit()
    conn.close()
    
    await callback_query.message.edit_text(
        t(user_id, "daily_bonus", amount=amount, streak=streak),
        reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Orqaga", callback_data="back_to_menu"))
    )


@dp.callback_query_handler(lambda c: c.data == "show_shop")
async def show_shop(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    user = get_user(user_id)
    
    text = t(user_id, "shop", coins=user['coins'])
    
    keyboard = InlineKeyboardMarkup(row_width=1)
    keyboard.add(
        InlineKeyboardButton("🎨 Rangli nick - 100 coin", callback_data="buy_color_nick"),
        InlineKeyboardButton("👤 Maxsus rol - 500 coin", callback_data="buy_special_role"),
        InlineKeyboardButton("🔙 Orqaga", callback_data="back_to_menu")
    )
    
    await callback_query.message.edit_text(text, reply_markup=keyboard)


@dp.callback_query_handler(lambda c: c.data == "show_top")
async def show_top(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    
    conn = get_db()
    top_by_coins = conn.execute(
        "SELECT full_name, username, coins FROM users ORDER BY coins DESC LIMIT 10"
    ).fetchall()
    conn.close()
    
    text = "🏆 <b>TOP 10 BOYLAR</b>\n\n"
    for i, user in enumerate(top_by_coins, 1):
        name = user['full_name'] or user['username'] or f"User{i}"
        text += f"{i}. {name} — 💰 {user['coins']} coin\n"
    
    keyboard = InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Orqaga", callback_data="back_to_menu"))
    await callback_query.message.edit_text(text, reply_markup=keyboard)


@dp.callback_query_handler(lambda c: c.data == "show_rules")
async def show_rules(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    
    await callback_query.message.edit_text(
        t(user_id, "rules"),
        reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Orqaga", callback_data="back_to_menu"))
    )


@dp.callback_query_handler(lambda c: c.data == "change_lang")
async def change_lang(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    
    keyboard = InlineKeyboardMarkup(row_width=3)
    keyboard.add(
        InlineKeyboardButton("🇺🇿 O'zbek", callback_data="set_lang_uz"),
        InlineKeyboardButton("🇷🇺 Русский", callback_data="set_lang_ru"),
        InlineKeyboardButton("🇬🇧 English", callback_data="set_lang_en"),
        InlineKeyboardButton("🔙 Orqaga", callback_data="back_to_menu")
    )
    
    await callback_query.message.edit_text("🌐 <b>Tilni tanlang:</b>", reply_markup=keyboard)


@dp.callback_query_handler(lambda c: c.data and c.data.startswith("set_lang_"))
async def set_lang(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    lang = callback_query.data.replace("set_lang_", "")
    
    conn = get_db()
    conn.execute("UPDATE users SET lang = ? WHERE user_id = ?", (lang, user_id))
    conn.commit()
    conn.close()
    
    await callback_query.answer(f"Til o'zgartirildi: {lang.upper()}")
    await start_private(callback_query.message)


@dp.callback_query_handler(lambda c: c.data == "back_to_menu")
async def back_to_menu(callback_query: CallbackQuery):
    await start_private(callback_query.message)


@dp.callback_query_handler(lambda c: c.data == "show_stats")
async def show_stats(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    user = get_user(user_id)
    
    win_rate = (user['games_won'] / user['games_played'] * 100) if user['games_played'] > 0 else 0
    
    text = t(user_id, "stats_header")
    text += f"🎮 Umumiy o'yin: {user['games_played']}\n"
    text += f"🏆 G'alaba: {user['games_won']} ({win_rate:.1f}%)\n"
    text += f"🔪 Mafia g'alabasi: {user['mafia_wins']}\n"
    text += f"⭐ XP: {user['xp']}\n"
    text += f"💰 Coin: {user['coins']}\n"
    
    keyboard = InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Orqaga", callback_data="back_to_menu"))
    await callback_query.message.edit_text(text, reply_markup=keyboard)


async def check_inactive_games():
    """Har 5 daqiqada tekshirib, inactive o'yinlarni to'xtatish"""
    while True:
        await asyncio.sleep(300)
        now = datetime.now()
        
        for group_id, game in list(active_games.items()):
            if game.state != "finished" and game.last_action:
                if (now - game.last_action).seconds > 3600:  # 1 soat harakatsiz
                    logger.info(f"Stopping inactive game in {group_id}")
                    await game.end_game("timeout")
                    del active_games[group_id]


@dp.message_handler(commands=['admin'], chat_type=[types.ChatType.PRIVATE])
async def admin_panel(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("📊 Statistika", callback_data="admin_stats"),
        InlineKeyboardButton("🎮 Faol o'yinlar", callback_data="admin_games"),
        InlineKeyboardButton("💵 Coin berish", callback_data="admin_add_coins"),
        InlineKeyboardButton("🔚 O'yinni to'xtatish", callback_data="admin_stop_game"),
        InlineKeyboardButton("📢 Xabar yuborish", callback_data="admin_broadcast")
    )
    
    await message.answer("👑 <b>Admin panel</b>", reply_markup=keyboard)


@dp.callback_query_handler(lambda c: c.data and c.data.startswith('admin_'))
async def admin_actions(callback_query: CallbackQuery):
    if callback_query.from_user.id not in ADMIN_IDS:
        await callback_query.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    
    action = callback_query.data.replace('admin_', '')
    
    if action == "stats":
        conn = get_db()
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_games = conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        active_games_count = len([g for g in active_games.values() if g.state != "finished"])
        conn.close()
        
        text = f"📊 <b>Bot statistikasi</b>\n\n"
        text += f"👥 Foydalanuvchilar: {total_users}\n"
        text += f"🎮 O'yinlar: {total_games}\n"
        text += f"🟢 Faol o'yinlar: {active_games_count}\n"
        
        await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Orqaga", callback_data="admin_back")))
    
    elif action == "games":
        if not active_games:
            await callback_query.message.edit_text("❌ Faol o'yinlar yo'q", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Orqaga", callback_data="admin_back")))
            return
        
        text = "🎮 <b>Faol o'yinlar</b>\n\n"
        for group_id, game in active_games.items():
            text += f"📌 Guruh: {group_id}\n"
            text += f"📊 Holat: {game.state}\n"
            text += f"👥 O'yinchilar: {len(game.players)}\n"
            text += f"━━━━━━━━━━━━━━━\n"
        
        await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Orqaga", callback_data="admin_back")))
    
    elif action == "back":
        await admin_panel(callback_query.message)


@dp.message_handler()
async def handle_all_messages(message: types.Message):
    """Guruhdagi barcha xabarlarni o'yin davomida log qilish"""
    if message.chat.type in ["group", "supergroup"]:
        if message.chat.id in active_games:
            game = active_games[message.chat.id]
            if game.state in ["day", "vote"]:
                # Xabarlarni log qilish yoki kerakli handlerlarga yuborish
                pass


async def on_startup(dp):
    init_db()
    logger.info("Bot ishga tushdi!")
    
    # Avvalgi o'yinlarni tiklash
    saved_games = get_active_games()
    for game_data in saved_games:
        try:
            game_id = game_data['game_id']
            group_id = game_data['group_id']
            game_state = game_data['game_state']
            game_info = eval(game_data['game_data']) if isinstance(game_data['game_data'], str) else game_data['game_data']
            
            game = GameEngine(bot, group_id, game_id)
            game.state = game_state
            game.players = game_info.get('players', {})
            game.roles = game_info.get('roles', {})
            game.teams = game_info.get('teams', {})
            game.day = game_info.get('day', 0)
            game.votes = game_info.get('votes', {})
            game.night_actions = game_info.get('night_actions', {})
            game.protected = set(game_info.get('protected', []))
            game.alive_players = set(game_info.get('alive_players', []))
            
            active_games[group_id] = game
            logger.info(f"O'yin tiklandi: {group_id}")
        except Exception as e:
            logger.error(f"O'yin tiklashda xato: {e}")
            delete_active_game(game_data['game_id'])


async def on_shutdown(dp):
    for group_id, game in active_games.items():
        if game.state not in ["finished", "waiting"]:
            await game.save_state()
    logger.info("Bot to'xtadi!")


if __name__ == '__main__':
    from aiogram import executor
    executor.start_polling(dp, on_startup=on_startup, on_shutdown=on_shutdown)