"""Base de datos SQLite local para ACG Live Studio.

Guarda configuración de TTS, filtros, perfiles de voz, alertas, automatizaciones,
sesiones (metadatos). Todo es local, en un archivo .db en la carpeta del proyecto.
"""

import os
import sqlite3
import threading
from typing import Any, Optional


class Database:
    """Wrapper de SQLite para ACG Live Studio."""

    def __init__(self, db_path: str = "acg_live_studio.db"):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._conn: Optional[sqlite3.Connection] = None
        self._connect()
        self._create_tables()

    def _connect(self):
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row

    def _create_tables(self):
        with self._lock:
            c = self._conn.cursor()
            c.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS tts_config (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    voice_model TEXT,
                    length_scale REAL DEFAULT 1.3,
                    noise_scale REAL DEFAULT 0.3,
                    noise_w REAL DEFAULT 0.4,
                    volume REAL DEFAULT 1.0,
                    speaker INTEGER DEFAULT 0,
                    enabled INTEGER DEFAULT 1,
                    max_length INTEGER DEFAULT 200,
                    min_interval REAL DEFAULT 0.5,
                    queue_max_size INTEGER DEFAULT 10,
                    expire_seconds REAL DEFAULT 15.0,
                    burst_threshold INTEGER DEFAULT 5,
                    global_volume REAL DEFAULT 1.0,
                    output_device INTEGER
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS filters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    value TEXT NOT NULL,
                    UNIQUE(type, value)
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS voice_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    voice_model TEXT NOT NULL,
                    length_scale REAL DEFAULT 1.3,
                    noise_scale REAL DEFAULT 0.3,
                    noise_w REAL DEFAULT 0.4,
                    volume REAL DEFAULT 1.0,
                    speaker INTEGER DEFAULT 0,
                    event_type TEXT,
                    username TEXT
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS alert_config (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL UNIQUE,
                    enabled INTEGER DEFAULT 1,
                    sound_file TEXT,
                    voice_enabled INTEGER DEFAULT 1,
                    text_template TEXT,
                    volume REAL DEFAULT 1.0,
                    duration REAL DEFAULT 3.0,
                    priority INTEGER DEFAULT 0
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS automation_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    enabled INTEGER DEFAULT 1,
                    event_type TEXT NOT NULL,
                    condition_type TEXT,
                    condition_value TEXT,
                    actions TEXT,
                    priority INTEGER DEFAULT 0
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    streamer_username TEXT,
                    started_at TEXT,
                    ended_at TEXT,
                    comments INTEGER DEFAULT 0,
                    likes INTEGER DEFAULT 0,
                    gifts INTEGER DEFAULT 0,
                    followers INTEGER DEFAULT 0,
                    shares INTEGER DEFAULT 0
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS platform_tts_config (
                    platform TEXT PRIMARY KEY,
                    enabled INTEGER DEFAULT 1,
                    use_global INTEGER DEFAULT 1,
                    voice_model TEXT,
                    length_scale REAL DEFAULT 1.3,
                    noise_scale REAL DEFAULT 0.3,
                    noise_w REAL DEFAULT 0.4,
                    volume REAL DEFAULT 1.0,
                    speaker INTEGER DEFAULT 0
                )
            """)
            c.execute("INSERT OR IGNORE INTO tts_config (id) VALUES (1)")
            self._conn.commit()

    # --- Settings ---

    def get_setting(self, key: str, default: Any = None) -> Any:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT value FROM settings WHERE key = ?", (key,))
            row = c.fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        with self._lock:
            c = self._conn.cursor()
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
            self._conn.commit()

    # --- TTS config ---

    def get_tts_config(self) -> dict:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT * FROM tts_config WHERE id = 1")
            row = c.fetchone()
            return dict(row) if row else {}

    def save_tts_config(self, **kwargs):
        if not kwargs:
            return
        fields = ", ".join(f"{k} = ?" for k in kwargs.keys())
        values = list(kwargs.values())
        with self._lock:
            c = self._conn.cursor()
            c.execute(f"UPDATE tts_config SET {fields} WHERE id = 1", values)
            self._conn.commit()

    # --- Platform TTS config ---

    def get_platform_tts_config(self, platform: str) -> dict:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT * FROM platform_tts_config WHERE platform = ?", (platform.lower(),))
            row = c.fetchone()
            return dict(row) if row else {}

    def get_all_platform_tts_configs(self) -> list[dict]:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT * FROM platform_tts_config")
            return [dict(row) for row in c.fetchall()]

    def save_platform_tts_config(self, platform: str, **kwargs):
        platform = platform.lower()
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT platform FROM platform_tts_config WHERE platform = ?", (platform,))
            row = c.fetchone()
            if row:
                if not kwargs:
                    return
                fields = ", ".join(f"{k} = ?" for k in kwargs.keys())
                values = list(kwargs.values()) + [platform]
                c.execute(f"UPDATE platform_tts_config SET {fields} WHERE platform = ?", values)
            else:
                cols = ["platform"] + list(kwargs.keys())
                placeholders = ", ".join(["?"] * len(cols))
                c.execute(
                    f"INSERT INTO platform_tts_config ({', '.join(cols)}) VALUES ({placeholders})",
                    [platform] + list(kwargs.values()),
                )
            self._conn.commit()

    # --- Filtros ---

    def get_filters(self, filter_type: str) -> list[str]:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT value FROM filters WHERE type = ?", (filter_type,))
            return [row["value"] for row in c.fetchall()]

    def set_filters(self, filter_type: str, values: list[str]):
        with self._lock:
            c = self._conn.cursor()
            c.execute("DELETE FROM filters WHERE type = ?", (filter_type,))
            for v in values:
                if v.strip():
                    c.execute("INSERT OR IGNORE INTO filters (type, value) VALUES (?, ?)", (filter_type, v.strip()))
            self._conn.commit()

    # --- Voice profiles ---

    def get_voice_profiles(self) -> list[dict]:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT * FROM voice_profiles")
            return [dict(row) for row in c.fetchall()]

    def save_voice_profile(self, name: str, **kwargs):
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT id FROM voice_profiles WHERE name = ?", (name,))
            row = c.fetchone()
            if row:
                fields = ", ".join(f"{k} = ?" for k in kwargs.keys())
                values = list(kwargs.values()) + [name]
                c.execute(f"UPDATE voice_profiles SET {fields} WHERE name = ?", values)
            else:
                cols = ["name"] + list(kwargs.keys())
                placeholders = ", ".join(["?"] * len(cols))
                c.execute(
                    f"INSERT INTO voice_profiles ({', '.join(cols)}) VALUES ({placeholders})",
                    [name] + list(kwargs.values()),
                )
            self._conn.commit()

    def delete_voice_profile(self, name: str):
        with self._lock:
            c = self._conn.cursor()
            c.execute("DELETE FROM voice_profiles WHERE name = ?", (name,))
            self._conn.commit()

    # --- Alert config ---

    def get_alert_config(self, event_type: str) -> dict:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT * FROM alert_config WHERE event_type = ?", (event_type,))
            row = c.fetchone()
            return dict(row) if row else {}

    def get_all_alert_configs(self) -> list[dict]:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT * FROM alert_config")
            return [dict(row) for row in c.fetchall()]

    def save_alert_config(self, event_type: str, **kwargs):
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT id FROM alert_config WHERE event_type = ?", (event_type,))
            row = c.fetchone()
            if row:
                fields = ", ".join(f"{k} = ?" for k in kwargs.keys())
                values = list(kwargs.values()) + [event_type]
                c.execute(f"UPDATE alert_config SET {fields} WHERE event_type = ?", values)
            else:
                cols = ["event_type"] + list(kwargs.keys())
                placeholders = ", ".join(["?"] * len(cols))
                c.execute(
                    f"INSERT INTO alert_config ({', '.join(cols)}) VALUES ({placeholders})",
                    [event_type] + list(kwargs.values()),
                )
            self._conn.commit()

    def delete_alert_config(self, event_type: str):
        with self._lock:
            c = self._conn.cursor()
            c.execute("DELETE FROM alert_config WHERE event_type = ?", (event_type,))
            self._conn.commit()

    # --- Automation rules ---

    def get_all_rules(self) -> list[dict]:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT * FROM automation_rules ORDER BY priority DESC, id ASC")
            return [dict(row) for row in c.fetchall()]

    def get_rule(self, rule_id: int) -> dict:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT * FROM automation_rules WHERE id = ?", (rule_id,))
            row = c.fetchone()
            return dict(row) if row else {}

    def save_rule(self, name: str, **kwargs) -> int:
        with self._lock:
            c = self._conn.cursor()
            rule_id = kwargs.pop("id", None)
            if rule_id:
                fields = ", ".join(f"{k} = ?" for k in kwargs.keys())
                values = list(kwargs.values()) + [rule_id]
                c.execute(f"UPDATE automation_rules SET {fields} WHERE id = ?", values)
                self._conn.commit()
                return rule_id
            else:
                cols = ["name"] + list(kwargs.keys())
                placeholders = ", ".join(["?"] * len(cols))
                c.execute(
                    f"INSERT INTO automation_rules ({', '.join(cols)}) VALUES ({placeholders})",
                    [name] + list(kwargs.values()),
                )
                self._conn.commit()
                return c.lastrowid

    def delete_rule(self, rule_id: int):
        with self._lock:
            c = self._conn.cursor()
            c.execute("DELETE FROM automation_rules WHERE id = ?", (rule_id,))
            self._conn.commit()

    # --- Overlays ---

    def get_overlays_enabled(self) -> dict:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT value FROM settings WHERE key = 'overlays_enabled'")
            row = c.fetchone()
            if not row:
                return {"follower": False, "gift": False, "share": False}
            import json
            try:
                return json.loads(row["value"])
            except Exception:
                return {"follower": False, "gift": False, "share": False}

    def set_overlays_enabled(self, follower: bool, gift: bool, share: bool):
        with self._lock:
            import json
            value = json.dumps({"follower": follower, "gift": gift, "share": share})
            c = self._conn.cursor()
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                      ("overlays_enabled", value))
            self._conn.commit()

    # --- Sessions ---

    def create_session(self, streamer_username: str) -> int:
        from datetime import datetime
        with self._lock:
            c = self._conn.cursor()
            c.execute(
                "INSERT INTO sessions (streamer_username, started_at) VALUES (?, ?)",
                (streamer_username, datetime.now().isoformat()),
            )
            self._conn.commit()
            return c.lastrowid

    def end_session(self, session_id: int, stats: dict):
        from datetime import datetime
        with self._lock:
            c = self._conn.cursor()
            c.execute("""
                UPDATE sessions SET
                    ended_at = ?,
                    comments = ?,
                    likes = ?,
                    gifts = ?,
                    followers = ?,
                    shares = ?
                WHERE id = ?
            """, (
                datetime.now().isoformat(),
                stats.get("comments", 0),
                stats.get("likes", 0),
                stats.get("gifts", 0),
                stats.get("followers", 0),
                stats.get("shares", 0),
                session_id,
            ))
            self._conn.commit()

    def get_sessions(self, limit: int = 50) -> list[dict]:
        with self._lock:
            c = self._conn.cursor()
            c.execute("SELECT * FROM sessions ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(row) for row in c.fetchall()]

    def clear_sessions(self):
        with self._lock:
            c = self._conn.cursor()
            c.execute("DELETE FROM sessions")
            self._conn.commit()

    # --- Reset ---

    def reset_to_defaults(self):
        """Restablece la configuración a valores por defecto.

        - Resetea tts_config a los valores default
        - Borra alert_config (se recrean con defaults al leer)
        - Borra filters
        - Borra overlays_enabled de settings
        - NO toca: sonidos, voces, automation_rules, sessions
        """
        with self._lock:
            c = self._conn.cursor()
            c.execute("""
                UPDATE tts_config SET
                    voice_model = NULL,
                    length_scale = 1.3,
                    noise_scale = 0.3,
                    noise_w = 0.4,
                    volume = 1.0,
                    speaker = 0,
                    enabled = 1,
                    max_length = 200,
                    min_interval = 0.5,
                    queue_max_size = 10,
                    expire_seconds = 15.0,
                    burst_threshold = 5,
                    global_volume = 1.0,
                    output_device = NULL
                WHERE id = 1
            """)
            c.execute("DELETE FROM alert_config")
            c.execute("DELETE FROM filters")
            c.execute("DELETE FROM settings WHERE key = 'overlays_enabled'")
            self._conn.commit()

    def close(self):
        with self._lock:
            if self._conn:
                self._conn.close()
                self._conn = None