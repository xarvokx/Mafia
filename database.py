# database.py
import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, List, Any

DB_PATH = "mafia_bot.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Foydalanuvchilar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            lang TEXT DEFAULT 'uz',
            coins INTEGER DEFAULT 100,
            xp INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1,
            games_played INTEGER DEFAULT 0,
            games_won INTEGER DEFAULT 0,
            mafia_wins INTEGER DEFAULT 0,
            special_wins INTEGER DEFAULT 0,
            daily_streak INTEGER DEFAULT 0,
            last_daily TEXT,
            clan_id INTEGER,
            items TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # O'yinlar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS games (
            game_id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER,
            group_title TEXT,
            status TEXT DEFAULT 'waiting',
            winner_team TEXT,
            player_count INTEGER DEFAULT 0,
            started_at TEXT,
            ended_at TEXT,
            tournament_id INTEGER,
            day_count INTEGER DEFAULT 0,
            message_id INTEGER
        )
    ''')
    
    # O'yin ishtirokchilari jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id INTEGER,
            user_id INTEGER,
            role TEXT,
            team TEXT,
            is_alive INTEGER DEFAULT 1,
            night_action TEXT,
            action_target INTEGER,
            protected INTEGER DEFAULT 0,
            kills INTEGER DEFAULT 0,
            saves INTEGER DEFAULT 0,
            correct_votes INTEGER DEFAULT 0,
            mvp_votes INTEGER DEFAULT 0,
            FOREIGN KEY (game_id) REFERENCES games(game_id)
        )
    ''')
    
    # Ovozlar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id INTEGER,
            day_num INTEGER,
            voter_id INTEGER,
            target_id INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # O'yin voqealari jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id INTEGER,
            phase TEXT,
            day_num INTEGER,
            event_type TEXT,
            actor_id INTEGER,
            target_id INTEGER,
            result TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Klanlar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clans (
            clan_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            tag TEXT UNIQUE,
            owner_id INTEGER,
            members TEXT DEFAULT '[]',
            xp INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1,
            wins INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Turnirlar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tournaments (
            tournament_id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT,
            group_id INTEGER,
            status TEXT DEFAULT 'active',
            started_at TEXT DEFAULT CURRENT_TIMESTAMP,
            ended_at TEXT,
            prize_pool INTEGER DEFAULT 0,
            results TEXT DEFAULT '{}'
        )
    ''')
    
    # Tranzaksiyalar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT,
            amount INTEGER,
            reason TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Guruh sozlamalari jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS groups (
            group_id INTEGER PRIMARY KEY,
            lang TEXT DEFAULT 'uz',
            auto_game_time TEXT DEFAULT '21:00',
            reminder_minutes TEXT DEFAULT '[30,10,5]',
            min_players INTEGER DEFAULT 5,
            max_players INTEGER DEFAULT 15,
            day_time INTEGER DEFAULT 60,
            vote_time INTEGER DEFAULT 30,
            night_time INTEGER DEFAULT 45,
            active INTEGER DEFAULT 1,
            last_game_at TEXT
        )
    ''')
    
    # Faol o'yinlar jadvali (restartdan keyin tiklash uchun)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS active_games (
            game_id INTEGER PRIMARY KEY,
            group_id INTEGER,
            game_state TEXT,
            game_data TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

def get_user(user_id: int) -> Optional[Dict]:
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(user) if user else None

def create_user(user_id: int, username: str = None, full_name: str = None):
    conn = get_db()
    conn.execute(
        "INSERT OR IGNORE INTO users (user_id, username, full_name) VALUES (?, ?, ?)",
        (user_id, username, full_name)
    )
    conn.commit()
    conn.close()

def update_user_coins(user_id: int, amount: int):
    conn = get_db()
    conn.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()
    
    # Tranzaksiyani log qilish
    conn = get_db()
    conn.execute(
        "INSERT INTO transactions (user_id, type, amount, reason) VALUES (?, ?, ?, ?)",
        (user_id, "earn", amount, "game_reward")
    )
    conn.commit()
    conn.close()

def update_user_xp(user_id: int, amount: int):
    conn = get_db()
    conn.execute("UPDATE users SET xp = xp + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()
    
    user = get_user(user_id)
    if user:
        xp = user['xp']
        # Darajani hisoblash
        if xp >= 4000:
            new_level = 5
        elif xp >= 1500:
            new_level = 4
        elif xp >= 600:
            new_level = 3
        elif xp >= 200:
            new_level = 2
        else:
            new_level = 1
        
        if new_level > user['level']:
            conn = get_db()
            conn.execute("UPDATE users SET level = ? WHERE user_id = ?", (new_level, user_id))
            conn.commit()
            conn.close()
            return new_level
    return None

def add_game_event(game_id: int, phase: str, day_num: int, event_type: str, 
                   actor_id: int = None, target_id: int = None, result: str = None):
    conn = get_db()
    conn.execute(
        "INSERT INTO game_events (game_id, phase, day_num, event_type, actor_id, target_id, result) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (game_id, phase, day_num, event_type, actor_id, target_id, result)
    )
    conn.commit()
    conn.close()

def save_active_game(game_id: int, group_id: int, game_state: str, game_data: dict):
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO active_games (game_id, group_id, game_state, game_data) VALUES (?, ?, ?, ?)",
        (game_id, group_id, game_state, json.dumps(game_data, default=str))
    )
    conn.commit()
    conn.close()

def get_active_games() -> List[Dict]:
    conn = get_db()
    games = conn.execute("SELECT * FROM active_games").fetchall()
    conn.close()
    return [dict(g) for g in games]

def delete_active_game(game_id: int):
    conn = get_db()
    conn.execute("DELETE FROM active_games WHERE game_id = ?", (game_id,))
    conn.commit()
    conn.close()

def get_group_settings(group_id: int) -> Dict:
    conn = get_db()
    settings = conn.execute("SELECT * FROM groups WHERE group_id = ?", (group_id,)).fetchone()
    conn.close()
    if settings:
        return dict(settings)
    
    # Default sozlamalar
    default = {
        "group_id": group_id,
        "lang": "uz",
        "auto_game_time": "21:00",
        "reminder_minutes": "[30,10,5]",
        "min_players": 5,
        "max_players": 15,
        "day_time": 60,
        "vote_time": 30,
        "night_time": 45,
        "active": 1,
        "last_game_at": None
    }
    
    conn = get_db()
    conn.execute(
        "INSERT INTO groups (group_id, lang, min_players, max_players, day_time, vote_time, night_time) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (group_id, default["lang"], default["min_players"], default["max_players"], default["day_time"], default["vote_time"], default["night_time"])
    )
    conn.commit()
    conn.close()
    
    return default

def update_group_settings(group_id: int, **kwargs):
    conn = get_db()
    for key, value in kwargs.items():
        conn.execute(f"UPDATE groups SET {key} = ? WHERE group_id = ?", (value, group_id))
    conn.commit()
    conn.close()