# game.py
import asyncio
import random
from datetime import datetime, timedelta
from typing import Dict, List, Set, Optional
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ParseMode

from database import (
    get_user, create_user, update_user_coins, update_user_xp, 
    add_game_event, save_active_game, delete_active_game,
    get_group_settings, update_group_settings, get_db
)
from languages import t

# Global dictionaries
active_games = {}
lobby_messages = {}


class GameEngine:
    def __init__(self, bot: Bot, group_id: int, game_id: int = None):
        self.bot = bot
        self.group_id = group_id
        self.game_id = game_id or int(datetime.now().timestamp())
        
        self.players: Dict[int, Dict] = {}
        self.roles: Dict[int, str] = {}
        self.teams: Dict[int, str] = {}
        self.alive_players: Set[int] = set()
        
        self.state = "waiting"  # waiting, night_0, day, vote, night, finished
        self.day = 0
        
        self.votes: Dict[int, int] = {}
        self.night_actions: Dict[int, int] = {}
        self.protected: Set[int] = set()
        
        self.lobby_message_id = None
        self.game_message_id = None
        self.last_action = datetime.now()
        
        self.settings = get_group_settings(group_id)
        
        # Rollar
        self.role_emojis = {
            "mafia": "🔴", "don": "👑", "civilian": "👤",
            "doctor": "💊", "detective": "🔍", "sheriff": "⭐",
            "bodyguard": "🛡️", "witch": "🧙", "watcher": "👁️",
            "journalist": "📰", "spy": "🕵️", "maniac": "🔪"
        }
        
        self.role_names = {
            "mafia": "Mafiya", "don": "Don", "civilian": "Fuqaro",
            "doctor": "Doktor", "detective": "Detektiv", "sheriff": "Sherif",
            "bodyguard": "Bodyguard", "witch": "Jodugar", "watcher": "Kuzatuvchi",
            "journalist": "Jurnalist", "spy": "Ayg'oqchi", "maniac": "Maniak"
        }
        
        self.role_descriptions = {
            "mafia": "🌙 Har tunda bir odam o'ldirasiz. Mafiyalar bilan hamkorlik qiling!",
            "don": "👑 Mafiyalar lideri. Detektiv sizni ko'ra olmaydi. Tunda o'ldirish buyrug'i bering!",
            "civilian": "👤 Oddiy fuqaro. Hech qanday maxsus qobiliyatingiz yo'q. Ovoz berish orqali mafiyalarni toping!",
            "doctor": "💊 Har tunda bir odamni davolay olasiz (o'zingizdan tashqari).",
            "detective": "🔍 Har tunda bir odamning tomonini tekshirasiz (Oq/Qora).",
            "sheriff": "⭐ Har tunda bir odamni otib o'ldira olasiz. Faqat 1 marta!",
            "bodyguard": "🛡️ Har tunda bir odamni himoya qilasiz. Hujumchi o'ladi!",
            "witch": "🧙 Bir marta o'ldirish va bir marta tiriltirish qobiliyati.",
            "watcher": "👁️ Bir odamga kim tashrif buyurganini ko'rasiz.",
            "journalist": "📰 Tunda bir odamning rolini oshkor qilasiz.",
            "spy": "🕵️ Mafiyalarning tun suhbatlarini o'qiy olasiz.",
            "maniac": "🔪 Yolg'iz neytral. Hammani o'ldirib, yolg'iz yutishingiz kerak!"
        }
    
    def get_player_name(self, user_id: int) -> str:
        """O'yinchining ismini qaytaradi (nick yoki username)"""
        if user_id in self.players:
            player = self.players[user_id]
            name = player.get('name', f"User{user_id}")
            if not player.get('is_alive', True):
                name = f"💀 {name}"
            return name
        return f"User{user_id}"
    
    async def add_player(self, user_id: int, username: str, full_name: str) -> bool:
        """O'yinchini qo'shadi"""
        if len(self.players) >= self.settings['max_players']:
            return False
        
        if user_id in self.players:
            return False
        
        create_user(user_id, username, full_name)
        
        self.players[user_id] = {
            "user_id": user_id,
            "name": username or full_name or f"User{user_id}",
            "is_alive": True,
            "night_action": None,
            "action_target": None,
            "protected": False,
            "kills": 0,
            "correct_votes": 0,
            "joined_at": datetime.now().isoformat()
        }
        
        self.last_action = datetime.now()
        return True
    
    async def remove_player(self, user_id: int) -> bool:
        """O'yinchini o'chiradi"""
        if user_id in self.players:
            del self.players[user_id]
            self.last_action = datetime.now()
            return True
        return False
    
    async def distribute_roles(self):
        """Rolllarni tarqatadi"""
        player_ids = list(self.players.keys())
        random.shuffle(player_ids)
        
        num_players = len(player_ids)
        
        # Rol sonlarini aniqlash
        num_mafia = max(1, num_players // 4)
        if num_players >= 12:
            num_mafia = 4
        elif num_players >= 9:
            num_mafia = 3
        elif num_players >= 6:
            num_mafia = 2
        
        roles_list = []
        
        # Mafia rollari
        for i in range(num_mafia):
            if i == 0 and num_players >= 6:
                roles_list.append("don")
            else:
                roles_list.append("mafia")
        
        # Maxsus rollar (oq tomon)
        special_roles = []
        if num_players >= 5:
            special_roles.append("doctor")
        if num_players >= 6:
            special_roles.append("detective")
        if num_players >= 8:
            special_roles.append("sheriff")
        if num_players >= 9:
            special_roles.append("bodyguard")
        if num_players >= 10:
            special_roles.append("watcher")
        if num_players >= 11:
            special_roles.append("journalist")
        
        # Neytral rol (maniac) - kamdan-kam
        if num_players >= 7 and random.random() < 0.3:
            special_roles.append("maniac")
        
        roles_list.extend(special_roles)
        
        # Qolganlari fuqaro
        while len(roles_list) < num_players:
            roles_list.append("civilian")
        
        random.shuffle(roles_list)
        
        # Rollarni tarqatish
        mafia_members = []
        
        for i, user_id in enumerate(player_ids):
            role = roles_list[i]
            self.roles[user_id] = role
            
            if role in ["mafia", "don"]:
                self.teams[user_id] = "black"
                mafia_members.append(user_id)
            elif role == "maniac":
                self.teams[user_id] = "neutral"
            else:
                self.teams[user_id] = "white"
            
            self.players[user_id]["is_alive"] = True
            self.alive_players.add(user_id)
        
        # Mafiyalarga bir-birlarini ko'rsatish
        for user_id in mafia_members:
            mafia_names = [self.get_player_name(mid) for mid in mafia_members if mid != user_id]
            self.mafia_list[user_id] = mafia_names
    
    async def send_role_message(self, user_id: int):
        """Rolni DM orqali yuboradi"""
        role = self.roles[user_id]
        team = self.teams[user_id]
        
        emoji = self.role_emojis.get(role, "❓")
        name = self.role_names.get(role, role)
        description = self.role_descriptions.get(role, "")
        
        text = f"""{emoji} <b>Sizning rolingiz: {name}</b>

{description}

━━━━━━━━━━━━━━━━━━━━━
💡 <b>Maslahat:</b>
• Kun davomida muhokama qiling va ovoz bering
• Tunda maxsus qobiliyatingizdan foydalaning
• Mafiyalarni topib, ularga qarshi ovoz bering
━━━━━━━━━━━━━━━━━━━━━

📜 <b>Qoidalar:</b> /rules
❓ <b>Yordam:</b> /help"""
        
        # Mafiyalar ro'yxati
        if role in ["mafia", "don"] and hasattr(self, 'mafia_list'):
            mafia_names = self.mafia_list.get(user_id, [])
            if mafia_names:
                text += f"\n\n👥 <b>Sizning mafiyalar:</b>\n"
                for name in mafia_names:
                    text += f"• {name}\n"
        
        try:
            await self.bot.send_message(user_id, text, parse_mode=ParseMode.HTML)
        except Exception as e:
            print(f"DM yuborib bo'lmadi {user_id}: {e}")
    
    async def start_game(self):
        """O'yinni boshlaydi"""
        self.state = "starting"
        self.day = 0
        
        # Boshlanish xabari
        start_text = f"""🎲 <b>MAFIA O'YINI BOSHLANDI!</b>

━━━━━━━━━━━━━━━━━━━━━
👥 <b>Ishtirokchilar:</b> {len(self.players)} ta
🎭 <b>Rollar:</b> Tarqatilmoqda...

⚡ <b>Diqqat!</b> Rollingizni <b>shaxsiy xabarda</b> ko'rasiz!

━━━━━━━━━━━━━━━━━━━━━
<i>O'yin qoidalarini bilmaganlar /rules - ni bosing</i>"""
        
        if self.lobby_message_id:
            try:
                await self.bot.edit_message_text(
                    start_text,
                    self.group_id,
                    self.lobby_message_id,
                    parse_mode=ParseMode.HTML
                )
            except:
                msg = await self.bot.send_message(self.group_id, start_text)
                self.game_message_id = msg.message_id
        else:
            msg = await self.bot.send_message(self.group_id, start_text)
            self.game_message_id = msg.message_id
        
        await asyncio.sleep(2)
        
        # Rollarni tarqatish
        await self.distribute_roles()
        
        for user_id in self.players.keys():
            await self.send_role_message(user_id)
        
        await asyncio.sleep(3)
        
        await self.bot.send_message(
            self.group_id,
            "✅ <b>Barcha rollar tarqatildi!</b>\n\n🌙 <b>1-TUN</b> boshlanmoqda...\nMafiyalar o'zaro tanishadi.",
            parse_mode=ParseMode.HTML
        )
        
        await asyncio.sleep(5)
        
        # Birinchi kunga o'tish
        await self.start_day()
    
    async def start_day(self):
        """Kun boshlanadi"""
        self.day += 1
        self.state = "day"
        self.votes.clear()
        
        alive_count = len([p for p in self.players.values() if p["is_alive"]])
        alive_list = [uid for uid, p in self.players.items() if p["is_alive"]]
        
        # O'lim xabari (agar o'lim bo'lsa)
        if self.day > 1:
            killed = self.last_killed if hasattr(self, 'last_killed') else None
            if killed:
                killed_name = self.get_player_name(killed)
                await self.bot.send_message(
                    self.group_id,
                    f"💀 <b>{killed_name}</b> tunda o'ldirildi!\n\n☀️ <b>KUN {self.day}</b> boshlandi!",
                    parse_mode=ParseMode.HTML
                )
        
        text = f"""☀️ <b>KUN {self.day}</b>

━━━━━━━━━━━━━━━━━━━━━
👥 <b>Tirik o'yinchilar:</b> {alive_count} ta

📋 <b>Ishtirokchilar:</b>
"""
        
        for uid in alive_list:
            text += f"• {self.get_player_name(uid)}\n"
        
        text += f"""
━━━━━━━━━━━━━━━━━━━━━
💬 <b>Muhokama vaqti:</b> {self.settings.get('day_time', 60)} sekund

⚡ <b>Vazifa:</b> Mafiyalarni toping va ularga qarshi ovoz bering!"""
        
        keyboard = InlineKeyboardMarkup()
        keyboard.add(InlineKeyboardButton("📜 Qoidalar", callback_data="show_rules"))
        
        if self.game_message_id:
            try:
                await self.bot.edit_message_text(
                    text,
                    self.group_id,
                    self.game_message_id,
                    parse_mode=ParseMode.HTML,
                    reply_markup=keyboard
                )
            except:
                msg = await self.bot.send_message(self.group_id, text, reply_markup=keyboard)
                self.game_message_id = msg.message_id
        else:
            msg = await self.bot.send_message(self.group_id, text, reply_markup=keyboard)
            self.game_message_id = msg.message_id
        
        await self.save_state()
        
        # Muhokama vaqti
        await asyncio.sleep(self.settings.get('day_time', 60))
        
        if self.state == "day":
            await self.start_vote()
    
    async def start_vote(self):
        """Ovoz berish boshlanadi"""
        self.state = "vote"
        self.votes.clear()
        
        alive_players = [uid for uid, p in self.players.items() if p["is_alive"]]
        
        if len(alive_players) <= 1:
            await self.end_game()
            return
        
        text = f"""🗳️ <b>OVOZ BERISH!</b>

━━━━━━━━━━━━━━━━━━━━━
⏱️ <b>Vaqt:</b> {self.settings.get('vote_time', 30)} sekund

👥 <b>Kim chiqarilsin?</b>

👇 <b>Quyidagi tugmalardan birini bosing:</b>"""
        
        # Ovoz berish tugmalari
        keyboard = InlineKeyboardMarkup(row_width=2)
        for uid in alive_players:
            name = self.get_player_name(uid)
            keyboard.add(InlineKeyboardButton(f"🗳️ {name}", callback_data=f"vote_{uid}"))
        keyboard.add(InlineKeyboardButton("⏭️ O'tkazish", callback_data="vote_skip"))
        
        try:
            await self.bot.edit_message_text(
                text,
                self.group_id,
                self.game_message_id,
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard
            )
        except:
            msg = await self.bot.send_message(self.group_id, text, reply_markup=keyboard)
            self.game_message_id = msg.message_id
        
        await self.save_state()
        
        await asyncio.sleep(self.settings.get('vote_time', 30))
        
        if self.state == "vote":
            await self.process_votes()
    
    async def process_votes(self):
        """Ovoz natijalarini hisoblaydi"""
        alive_players = [uid for uid, p in self.players.items() if p["is_alive"]]
        
        if not self.votes:
            await self.bot.send_message(
                self.group_id,
                "⏭️ Hech kim ovoz bermadi! Tun boshlanadi.",
                parse_mode=ParseMode.HTML
            )
            await self.start_night()
            return
        
        # Ovozlarni hisoblash
        vote_count = {}
        for target_id in self.votes.values():
            if target_id != -1:
                vote_count[target_id] = vote_count.get(target_id, 0) + 1
        
        if not vote_count:
            await self.bot.send_message(
                self.group_id,
                "⏭️ Hech kim ovoz bermadi! Tun boshlanadi.",
                parse_mode=ParseMode.HTML
            )
            await self.start_night()
            return
        
        # Eng ko'p ovoz olganni topish
        max_votes = max(vote_count.values())
        eliminated = [uid for uid, count in vote_count.items() if count == max_votes]
        
        # Tenglik bo'lsa hech kim chiqmaydi
        if len(eliminated) > 1:
            await self.bot.send_message(
                self.group_id,
                f"⚖️ <b>Tenglik!</b> Hech kim chiqarilmadi.\nOvozlar: {max_votes} dan",
                parse_mode=ParseMode.HTML
            )
            await self.start_night()
            return
        
        eliminated_id = eliminated[0]
        eliminated_name = self.get_player_name(eliminated_id)
        
        # Chiqarilgan o'yinchining o'limi
        self.players[eliminated_id]["is_alive"] = False
        self.alive_players.discard(eliminated_id)
        
        # To'g'ri ovoz berganlarga bonus
        for voter_id, target_id in self.votes.items():
            if target_id == eliminated_id and self.teams.get(voter_id) == "white":
                update_user_coins(voter_id, 15)
                update_user_xp(voter_id, 10)
                if voter_id in self.players:
                    self.players[voter_id]["correct_votes"] += 1
        
        # Ovoz natijalarini ko'rsatish
        votes_text = ""
        for voter_id, target_id in list(self.votes.items())[:10]:
            voter_name = self.get_player_name(voter_id)
            if target_id == -1:
                votes_text += f"• {voter_name} → ⏭️ O'tkazish\n"
            else:
                target_name = self.get_player_name(target_id)
                votes_text += f"• {voter_name} → {target_name}\n"
        
        if len(self.votes) > 10:
            votes_text += f"... va {len(self.votes) - 10} ta ovoz"
        
        result_text = f"""📊 <b>OVOZ NATIJALARI</b>

━━━━━━━━━━━━━━━━━━━━━
{votes_text}
━━━━━━━━━━━━━━━━━━━━━
🚫 <b>Chiqarilgan:</b> {eliminated_name}

💀 <b>O'lim:</b> {eliminated_name} chiqarib tashlandi!"""
        
        await self.bot.send_message(self.group_id, result_text, parse_mode=ParseMode.HTML)
        
        add_game_event(self.game_id, "vote", self.day, "elimination",
                      eliminated_id, None, "voted_out")
        
        # G'alabani tekshirish
        winner = self.check_winner()
        if winner:
            await self.end_game(winner)
            return
        
        await self.start_night()
    
    async def start_night(self):
        """Tun boshlanadi"""
        self.state = "night"
        self.night_actions.clear()
        self.protected.clear()
        
        alive_players = [uid for uid, p in self.players.items() if p["is_alive"]]
        
        if len(alive_players) <= 1:
            await self.end_game()
            return
        
        text = f"""🌙 <b>TUN {self.day}</b>

━━━━━━━━━━━━━━━━━━━━━
⏱️ <b>Vaqt:</b> {self.settings.get('night_time', 45)} sekund

🎭 <b>Maxsus rollar:</b>
• 🔴 Mafiya - o'ldirish
• 💊 Doktor - davolash
• 🔍 Detektiv - tekshirish
• ⭐ Sherif - otish
• 🛡️ Bodyguard - himoya qilish

⚡ <b>Harakatlaringizni shaxsiy xabarda qiling!</b>"""
        
        try:
            await self.bot.edit_message_text(
                text,
                self.group_id,
                self.game_message_id,
                parse_mode=ParseMode.HTML
            )
        except:
            msg = await self.bot.send_message(self.group_id, text)
            self.game_message_id = msg.message_id
        
        await self.save_state()
        
        # Har bir rolga DM yuborish
        night_tasks = []
        for user_id, role in self.roles.items():
            if not self.players[user_id]["is_alive"]:
                continue
            
            if role in ["mafia", "don"]:
                night_tasks.append(self.ask_mafia_kill(user_id))
            elif role == "doctor":
                night_tasks.append(self.ask_doctor_heal(user_id))
            elif role == "detective":
                night_tasks.append(self.ask_detective_check(user_id))
            elif role == "sheriff":
                night_tasks.append(self.ask_sheriff_shoot(user_id))
            elif role == "bodyguard":
                night_tasks.append(self.ask_bodyguard_protect(user_id))
        
        await asyncio.gather(*night_tasks)
        
        await asyncio.sleep(self.settings.get('night_time', 45))
        
        if self.state == "night":
            await self.process_night_actions()
    
    async def ask_mafia_kill(self, user_id: int):
        """Mafiyadan o'ldirish uchun kimni tanlashni so'raydi"""
        alive_targets = [uid for uid, p in self.players.items() 
                        if p["is_alive"] and uid != user_id]
        
        if not alive_targets:
            return
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        for target in alive_targets[:10]:
            name = self.get_player_name(target)
            keyboard.add(InlineKeyboardButton(f"🔪 {name}", callback_data=f"night_kill_{target}"))
        
        try:
            await self.bot.send_message(
                user_id,
                f"🌙 <b>MAFIYA TUNI</b>\n\nKim o'ldirilsin?\n\n👇 Quyidagi tugmalardan birini bosing:",
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            print(f"Mafiya DM yuborib bo'lmadi {user_id}: {e}")
    
    async def ask_doctor_heal(self, user_id: int):
        """Doktordan kimni davolashni so'raydi"""
        alive_targets = [uid for uid, p in self.players.items() 
                        if p["is_alive"] and uid != user_id]
        
        if not alive_targets:
            return
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        for target in alive_targets[:10]:
            name = self.get_player_name(target)
            keyboard.add(InlineKeyboardButton(f"💊 {name}", callback_data=f"night_heal_{target}"))
        
        try:
            await self.bot.send_message(
                user_id,
                f"🌙 <b>DOKTOR TUNI</b>\n\nKim davolansin?\n\n👇 Quyidagi tugmalardan birini bosing:",
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            print(f"Doktor DM yuborib bo'lmadi {user_id}: {e}")
    
    async def ask_detective_check(self, user_id: int):
        """Detektivdan kimni tekshirishni so'raydi"""
        alive_targets = [uid for uid, p in self.players.items() 
                        if p["is_alive"] and uid != user_id]
        
        if not alive_targets:
            return
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        for target in alive_targets[:10]:
            name = self.get_player_name(target)
            keyboard.add(InlineKeyboardButton(f"🔍 {name}", callback_data=f"night_check_{target}"))
        
        try:
            await self.bot.send_message(
                user_id,
                f"🌙 <b>DETEKTIV TUNI</b>\n\nKim tekshirilsin?\n\n👇 Quyidagi tugmalardan birini bosing:",
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            print(f"Detektiv DM yuborib bo'lmadi {user_id}: {e}")
    
    async def ask_sheriff_shoot(self, user_id: int):
        """Sherifdan kimni otishni so'raydi"""
        alive_targets = [uid for uid, p in self.players.items() 
                        if p["is_alive"] and uid != user_id]
        
        if not alive_targets:
            return
        
        # Sherif faqat bir marta otish mumkin
        if hasattr(self, 'sheriff_shot') and user_id in self.sheriff_shot:
            return
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        for target in alive_targets[:10]:
            name = self.get_player_name(target)
            keyboard.add(InlineKeyboardButton(f"⭐ {name}", callback_data=f"night_shoot_{target}"))
        
        try:
            await self.bot.send_message(
                user_id,
                f"🌙 <b>SHERIF TUNI</b>\n\n⚠️ <b>DIQQAT!</b> Faqat <b>1 marta</b> otish mumkin!\n\nKim otilsin?\n\n👇 Quyidagi tugmalardan birini bosing:",
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            print(f"Sherif DM yuborib bo'lmadi {user_id}: {e}")
    
    async def ask_bodyguard_protect(self, user_id: int):
        """Bodyguarddan kimni himoya qilishni so'raydi"""
        alive_targets = [uid for uid, p in self.players.items() 
                        if p["is_alive"]]
        
        if not alive_targets:
            return
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        for target in alive_targets[:10]:
            name = self.get_player_name(target)
            keyboard.add(InlineKeyboardButton(f"🛡️ {name}", callback_data=f"night_protect_{target}"))
        
        try:
            await self.bot.send_message(
                user_id,
                f"🌙 <b>BODYGUARD TUNI</b>\n\nKim himoyalansin?\n\n👇 Quyidagi tugmalardan birini bosing:",
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            print(f"Bodyguard DM yuborib bo'lmadi {user_id}: {e}")
    
    async def process_night_actions(self):
        """Tun harakatlarini bajaradi"""
        self.state = "night_processing"
        
        killed = None
        healed = None
        checked = None
        
        # Doktor davolash
        doctor_id = None
        for uid, role in self.roles.items():
            if role == "doctor" and self.players[uid]["is_alive"]:
                if uid in self.night_actions:
                    healed = self.night_actions[uid]
                    doctor_id = uid
                    self.protected.add(healed)
        
        # Mafiya o'ldirishi
        mafia_kill = None
        for uid, role in self.roles.items():
            if role in ["mafia", "don"] and self.players[uid]["is_alive"]:
                if uid in self.night_actions:
                    mafia_kill = self.night_actions[uid]
                    break
        
        # Detektiv tekshirishi
        detective_id = None
        for uid, role in self.roles.items():
            if role == "detective" and self.players[uid]["is_alive"]:
                if uid in self.night_actions:
                    checked = self.night_actions[uid]
                    detective_id = uid
        
        # Sherif otishi
        sheriff_kill = None
        for uid, role in self.roles.items():
            if role == "sheriff" and self.players[uid]["is_alive"]:
                if uid in self.night_actions:
                    sheriff_kill = self.night_actions[uid]
                    if not hasattr(self, 'sheriff_shot'):
                        self.sheriff_shot = set()
                    self.sheriff_shot.add(uid)
                    break
        
        # O'limni aniqlash
        if sheriff_kill:
            killed = sheriff_kill
            killer = "sheriff"
        elif mafia_kill:
            killed = mafia_kill
            killer = "mafia"
        
        # Davolash bilan o'limni bekor qilish
        if killed and healed == killed:
            killed = None
            await self.bot.send_message(
                self.group_id,
                f"💊 <b>Doktor</b> {self.get_player_name(healed)} ni qutqardi!",
                parse_mode=ParseMode.HTML
            )
        
        # O'ldirish
        if killed:
            if killed in self.players and self.players[killed]["is_alive"]:
                self.players[killed]["is_alive"] = False
                self.alive_players.discard(killed)
                self.last_killed = killed
                
                # Mafiya o'ldirgan bo'lsa
                if killer == "mafia":
                    for uid, role in self.roles.items():
                        if role in ["mafia", "don"] and self.players[uid]["is_alive"]:
                            update_user_coins(uid, 10)
                            update_user_xp(uid, 15)
                            if uid in self.players:
                                self.players[uid]["kills"] += 1
                
                add_game_event(self.game_id, "night", self.day, "kill", 
                              None, killed, f"killed_by_{killer}")
        
        # Detektiv natijasi
        if checked and detective_id:
            team = self.teams.get(checked, "white")
            team_text = "⚫ QORA (Mafia)" if team == "black" else "⚪ OQ (Fuqaro)"
            await self.bot.send_message(
                detective_id,
                f"🔍 <b>Tekshiruv natijasi:</b>\n\n{self.get_player_name(checked)} - {team_text}",
                parse_mode=ParseMode.HTML
            )
            update_user_xp(detective_id, 10)
        
        # G'alabani tekshirish
        winner = self.check_winner()
        if winner:
            await self.end_game(winner)
        else:
            await self.start_day()
    
    def check_winner(self) -> str:
        """G'olibni aniqlaydi"""
        alive_teams = {}
        
        for uid, player in self.players.items():
            if player["is_alive"]:
                team = self.teams.get(uid)
                if team:
                    alive_teams[team] = alive_teams.get(team, 0) + 1
        
        # Maniac yolg'iz qolsa
        if "neutral" in alive_teams and len(alive_teams) == 1:
            return "neutral"
        
        # Faqat oq tomon qolsa
        if "black" not in alive_teams:
            return "white"
        
        # Faqat qora tomon qolsa
        if "white" not in alive_teams:
            return "black"
        
        # O'yin davom etadi
        return None
    
    async def end_game(self, winner: str = None):
        """O'yinni tugatadi"""
        self.state = "finished"
        
        if not winner:
            winner = self.check_winner()
        
        # G'olibni aniqlash
        winner_text = ""
        if winner == "white":
            winner_text = "⚪ OQ TOMON (Fuqarolar)"
            team_bonus = 50
        elif winner == "black":
            winner_text = "⚫ QORA TOMON (Mafiya)"
            team_bonus = 80
        elif winner == "neutral":
            winner_text = "🔪 MANIAC"
            team_bonus = 120
        else:
            winner_text = "❓ Aniqlanmadi"
            team_bonus = 25
        
        # Statistika tayyorlash
        stats_text = ""
        mvp_candidates = []
        
        for uid, player in self.players.items():
            role = self.roles.get(uid, "civilian")
            team = self.teams.get(uid, "white")
            is_winner = (winner == "white" and team == "white") or \
                       (winner == "black" and team == "black") or \
                       (winner == "neutral" and team == "neutral")
            
            status = "✅ G'olib" if is_winner else "💀"
            if not player["is_alive"]:
                status = "💀 O'ldi"
            
            emoji = self.role_emojis.get(role, "👤")
            name = self.role_names.get(role, role)
            
            stats_text += f"{emoji} {player['name']} — {name} {status}\n"
            
            # MVP uchun ball
            mvp_score = player.get("correct_votes", 0) * 10 + player.get("kills", 0) * 20
            mvp_candidates.append((uid, mvp_score))
            
            # Coin va XP berish
            if player["is_alive"] and is_winner:
                update_user_coins(uid, team_bonus)
                update_user_xp(uid, team_bonus)
            
            update_user_xp(uid, 20)  # O'yinda qatnashganlik
            update_user_coins(uid, 10)
        
        # MVP aniqlash
        if mvp_candidates:
            mvp_candidates.sort(key=lambda x: x[1], reverse=True)
            mvp_id = mvp_candidates[0][0]
            if mvp_candidates[0][1] > 0:
                update_user_coins(mvp_id, 30)
                update_user_xp(mvp_id, 30)
                stats_text += f"\n🏅 <b>MVP:</b> {self.get_player_name(mvp_id)} (+30 coin)"
        
        # O'yin tugadi xabari
        end_text = f"""🏆 <b>O'YIN TUGADI!</b>

━━━━━━━━━━━━━━━━━━━━━
🎉 <b>G'olib:</b> {winner_text}

📊 <b>Statistika:</b>
{stats_text}
━━━━━━━━━━━━━━━━━━━━━

🎮 <b>Yana o'ynash uchun /start - bosing!</b>"""
        
        await self.bot.send_message(self.group_id, end_text, parse_mode=ParseMode.HTML)
        
        # O'yinni tozalash
        add_game_event(self.game_id, "end", self.day, "game_end", None, None, winner)
        delete_active_game(self.game_id)
        
        if self.group_id in active_games:
            del active_games[self.group_id]
    
    async def save_state(self):
        """O'yin holatini saqlaydi"""
        game_data = {
            "players": self.players,
            "roles": self.roles,
            "teams": self.teams,
            "day": self.day,
            "votes": self.votes,
            "night_actions": self.night_actions,
            "protected": list(self.protected),
            "alive_players": list(self.alive_players)
        }
        save_active_game(self.game_id, self.group_id, self.state, game_data)
    
    async def resume_game(self):
        """To'xtatilgan o'yinni davom ettiradi"""
        if self.state == "day":
            await self.start_day()
        elif self.state == "vote":
            await self.start_vote()
        elif self.state == "night":
            await self.start_night()
    
    async def handle_message(self, message):
        """Guruhdagi xabarlarni boshqaradi"""
        # O'yin davomida xabarlarni log qilish yoki kerakli javoblar
        pass