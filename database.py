import sqlite3
import re
from datetime import datetime
import config

def get_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Registered Telegram Groups
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS registered_groups (
            group_id INTEGER PRIMARY KEY,
            title TEXT,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Domains Sequence
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS domains (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_domain TEXT UNIQUE NOT NULL,
            sequence_number INTEGER,
            is_active INTEGER DEFAULT 0,
            is_tib INTEGER DEFAULT 0,
            is_safenet_clean INTEGER DEFAULT 1,
            is_virustotal_clean INTEGER DEFAULT 1,
            virustotal_score INTEGER DEFAULT 0,
            last_checked TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Channel Boost History
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS boost_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_username TEXT NOT NULL,
            boost_level INTEGER NOT NULL,
            alert_sent INTEGER DEFAULT 0,
            checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Activity Logs
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            level TEXT,
            message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()

    # Seed Default Fixbet Domain Sequence if table is empty
    try:
        cursor.execute('SELECT COUNT(*) FROM domains')
        row = cursor.fetchone()
        if row and row[0] == 0:
            seed_fixbet_sequence("fixbet727.com")
    except Exception as e:
        print(f"DB Init Seed Error: {e}")

    conn.close()

def seed_fixbet_sequence(start_domain="fixbet727.com"):
    conn = get_db()
    cursor = conn.cursor()

    match = re.match(r'([a-zA-Z]+)(\d+)\.com', start_domain)
    if match:
        prefix = match.group(1)
        start_num = int(match.group(2))

        # Insert active domain first
        cursor.execute('''
            INSERT OR REPLACE INTO domains (full_domain, sequence_number, is_active, is_tib, is_safenet_clean, is_virustotal_clean)
            VALUES (?, ?, 1, 0, 1, 1)
        ''', (f"{prefix}{start_num}.com", start_num))

        # Insert next 15 backup domains in sequence
        for i in range(1, 16):
            num = start_num + i
            cursor.execute('''
                INSERT OR IGNORE INTO domains (full_domain, sequence_number, is_active, is_tib, is_safenet_clean, is_virustotal_clean)
                VALUES (?, ?, 0, 0, 1, 1)
            ''', (f"{prefix}{num}.com", num))

    conn.commit()
    conn.close()

def register_group(group_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO registered_groups (group_id, title)
        VALUES (?, ?)
    ''', (group_id, title))
    conn.commit()
    conn.close()

def get_registered_groups():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM registered_groups')
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_active_domain():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM domains WHERE is_active = 1 LIMIT 1')
    row = cursor.fetchone()
    if not row:
        seed_fixbet_sequence("fixbet727.com")
        cursor.execute('SELECT * FROM domains WHERE is_active = 1 LIMIT 1')
        row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_next_domain():
    conn = get_db()
    cursor = conn.cursor()
    active = get_active_domain()
    if active:
        cursor.execute('''
            SELECT * FROM domains 
            WHERE sequence_number > ? AND is_tib = 0 
            ORDER BY sequence_number ASC LIMIT 1
        ''', (active['sequence_number'],))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    conn.close()
    return None

def set_active_domain(domain_name):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE domains SET is_active = 0')
    cursor.execute('UPDATE domains SET is_active = 1 WHERE full_domain = ?', (domain_name,))
    conn.commit()
    conn.close()

def update_domain_status(domain_name, is_tib, is_safenet_clean, is_virustotal_clean, virustotal_score=0):
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute('''
        UPDATE domains 
        SET is_tib = ?, is_safenet_clean = ?, is_virustotal_clean = ?, virustotal_score = ?, last_checked = ?
        WHERE full_domain = ?
    ''', (1 if is_tib else 0, 1 if is_safenet_clean else 0, 1 if is_virustotal_clean else 0, virustotal_score, now, domain_name))
    conn.commit()
    conn.close()

def add_custom_domain(domain_name):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE domains SET is_active = 0')
    
    match = re.match(r'([a-zA-Z]+)(\d+)\.com', domain_name)
    seq = int(match.group(2)) if match else 9999

    cursor.execute('''
        INSERT OR REPLACE INTO domains (full_domain, sequence_number, is_active, is_tib, is_safenet_clean, is_virustotal_clean)
        VALUES (?, ?, 1, 0, 1, 1)
    ''', (domain_name, seq))

    if match:
        prefix = match.group(1)
        for i in range(1, 16):
            num = seq + i
            cursor.execute('''
                INSERT OR IGNORE INTO domains (full_domain, sequence_number, is_active, is_tib, is_safenet_clean, is_virustotal_clean)
                VALUES (?, ?, 0, 0, 1, 1)
            ''', (f"{prefix}{num}.com", num))

    conn.commit()
    conn.close()

def get_boost_data(channel_username):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM boost_history 
        WHERE channel_username = ? 
        ORDER BY id DESC LIMIT 1
    ''', (channel_username,))
    row = cursor.fetchone()
    conn.close()
    if row:
        r = dict(row)
        return {
            'current_level': r['boost_level'],
            'last_alerted_level': r['boost_level'] if r['alert_sent'] else 0
        }
    return None

def update_boost_data(channel_username, level):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO boost_history (channel_username, boost_level, alert_sent)
        VALUES (?, ?, 0)
    ''', (channel_username, level))
    conn.commit()
    conn.close()

def set_last_alerted_boost_level(channel_username, level):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO boost_history (channel_username, boost_level, alert_sent)
        VALUES (?, ?, 1)
    ''', (channel_username, level))
    conn.commit()
    conn.close()

def add_log(level, message):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO logs (level, message) VALUES (?, ?)', (level, message))
    conn.commit()
    conn.close()

# Initialize DB structure on import
try:
    init_db()
except Exception as err:
    print(f"DB Init Exception: {err}")
