import sqlite3
import os
import re
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'bot_database.db')

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Registered Team Groups
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS registered_groups (
            group_id INTEGER PRIMARY KEY,
            group_title TEXT,
            added_at TEXT
        )
    ''')

    # Sequential Domains Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS domains (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prefix TEXT,
            number INTEGER,
            full_domain TEXT UNIQUE,
            is_active INTEGER DEFAULT 0,
            is_tib INTEGER DEFAULT 0,
            is_safenet_clean INTEGER DEFAULT 1,
            is_virustotal_clean INTEGER DEFAULT 1,
            virustotal_malicious_count INTEGER DEFAULT 0,
            last_checked_at TEXT
        )
    ''')

    # Channel Boost Tracker Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS boost_history (
            channel_username TEXT PRIMARY KEY,
            current_level INTEGER DEFAULT 0,
            previous_level INTEGER DEFAULT 0,
            last_alerted_level INTEGER DEFAULT 0,
            updated_at TEXT
        )
    ''')

    # Logs Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            level TEXT,
            message TEXT
        )
    ''')

    conn.commit()

    # Seed default domain if database empty (e.g. fixbet727.com)
    cursor.execute('SELECT COUNT(*) as count FROM domains')
    if cursor.fetchone()['count'] == 0:
        seed_initial_domain_sequence("fixbet", 727, count=10)

    conn.close()

def seed_initial_domain_sequence(prefix, start_num, count=10):
    conn = get_connection()
    cursor = conn.cursor()
    for i in range(count):
        num = start_num + i
        full = f"{prefix}{num}.com"
        is_active = 1 if i == 0 else 0
        cursor.execute('''
            INSERT OR IGNORE INTO domains (prefix, number, full_domain, is_active, last_checked_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (prefix, num, full, is_active, datetime.now().isoformat()))
    conn.commit()
    conn.close()

# REGISTERED GROUPS
def register_group(group_id, group_title):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO registered_groups (group_id, group_title, added_at)
        VALUES (?, ?, ?)
    ''', (group_id, group_title, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_registered_groups():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM registered_groups')
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# DOMAINS MANAGEMENT
def get_active_domain():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM domains WHERE is_active = 1 LIMIT 1')
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_next_domain():
    active = get_active_domain()
    if not active:
        return None
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM domains 
        WHERE prefix = ? AND number > ?
        ORDER BY number ASC LIMIT 1
    ''', (active['prefix'], active['number']))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def set_active_domain(full_domain):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE domains SET is_active = 0')
    cursor.execute('UPDATE domains SET is_active = 1 WHERE full_domain = ?', (full_domain,))
    conn.commit()
    conn.close()

def update_domain_status(full_domain, is_tib, is_safenet_clean, is_virustotal_clean, vt_count=0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE domains 
        SET is_tib = ?, is_safenet_clean = ?, is_virustotal_clean = ?, virustotal_malicious_count = ?, last_checked_at = ?
        WHERE full_domain = ?
    ''', (1 if is_tib else 0, 1 if is_safenet_clean else 0, 1 if is_virustotal_clean else 0, vt_count, datetime.now().isoformat(), full_domain))
    conn.commit()
    conn.close()

def add_custom_domain(domain_str):
    # Parse e.g. fixbet727.com -> prefix='fixbet', number=727
    match = re.match(r'([a-zA-Z]+)(\d+)\.([a-zA-Z]+)', domain_str.strip())
    conn = get_connection()
    cursor = conn.cursor()
    if match:
        prefix = match.group(1)
        num = int(match.group(2))
        full = f"{prefix}{num}.com"
        seed_initial_domain_sequence(prefix, num, count=10)
        set_active_domain(full)
    else:
        full = domain_str.strip().lower()
        cursor.execute('''
            INSERT OR REPLACE INTO domains (prefix, number, full_domain, is_active, last_checked_at)
            VALUES (?, ?, ?, 1, ?)
        ''', ("custom", 0, full, datetime.now().isoformat()))
        conn.commit()
    conn.close()

# BOOST HISTORY
def get_boost_data(channel_username):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM boost_history WHERE channel_username = ?', (channel_username.replace("@", ""),))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def update_boost_data(channel_username, current_level):
    channel = channel_username.replace("@", "")
    existing = get_boost_data(channel)
    prev_level = existing['current_level'] if existing else current_level
    last_alerted = existing['last_alerted_level'] if existing else 0

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO boost_history (channel_username, current_level, previous_level, last_alerted_level, updated_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (channel, current_level, prev_level, last_alerted, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def set_last_alerted_boost_level(channel_username, level):
    channel = channel_username.replace("@", "")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE boost_history SET last_alerted_level = ? WHERE channel_username = ?', (level, channel))
    conn.commit()
    conn.close()

# LOGS
def add_log(level, message):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO logs (timestamp, level, message)
        VALUES (?, ?, ?)
    ''', (datetime.now().isoformat(), level, message))
    conn.commit()
    conn.close()

# Initialize DB on module import
init_db()
