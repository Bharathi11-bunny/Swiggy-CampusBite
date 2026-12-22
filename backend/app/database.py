"""SQLite persistence layer for Swiggy CampusBite."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Iterator

from .config import settings


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(settings.database_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create all CampusBite tables if they do not exist."""
    with db_session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS auth_users (
                id TEXT PRIMARY KEY,
                phone TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL DEFAULT 'Campus Student',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS auth_otps (
                phone TEXT PRIMARY KEY,
                otp TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS auth_tokens (
                token TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES auth_users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS user_profiles (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT DEFAULT '',
                campus_name TEXT DEFAULT 'VIT Campus',
                hostel_block TEXT DEFAULT 'Block A (Men)',
                default_budget INTEGER NOT NULL DEFAULT 180,
                dietary_pref TEXT NOT NULL DEFAULT 'all',
                spice_level TEXT NOT NULL DEFAULT 'medium',
                favorite_cuisines TEXT NOT NULL DEFAULT '[]',
                favorite_tags TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS restaurants (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                cuisine TEXT NOT NULL,
                tagline TEXT NOT NULL,
                image_url TEXT NOT NULL,
                rating REAL NOT NULL,
                rating_count INTEGER NOT NULL DEFAULT 120,
                avg_price_for_one INTEGER NOT NULL,
                delivery_mins INTEGER NOT NULL,
                distance_km REAL NOT NULL,
                is_veg_only INTEGER NOT NULL DEFAULT 0,
                is_open_now INTEGER NOT NULL DEFAULT 1,
                is_late_night INTEGER NOT NULL DEFAULT 0,
                open_hours TEXT NOT NULL,
                open_until TEXT NOT NULL,
                hostel_gate_only INTEGER NOT NULL DEFAULT 0,
                offer_badge TEXT DEFAULT '',
                campus_zone TEXT NOT NULL DEFAULT 'Main Gate',
                data_source TEXT NOT NULL DEFAULT 'simulated'
            );

            CREATE TABLE IF NOT EXISTS menu_items (
                id TEXT PRIMARY KEY,
                restaurant_id TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                price INTEGER NOT NULL,
                original_price INTEGER,
                is_veg INTEGER NOT NULL DEFAULT 1,
                is_bestseller INTEGER NOT NULL DEFAULT 0,
                is_late_night INTEGER NOT NULL DEFAULT 0,
                is_student_deal INTEGER NOT NULL DEFAULT 0,
                spice_level TEXT NOT NULL DEFAULT 'medium',
                calories INTEGER NOT NULL DEFAULT 380,
                prep_mins INTEGER NOT NULL DEFAULT 15,
                rating REAL NOT NULL DEFAULT 4.4,
                tags TEXT NOT NULL DEFAULT '[]',
                image_url TEXT NOT NULL,
                FOREIGN KEY (restaurant_id) REFERENCES restaurants(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS hostel_blocks (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                code TEXT NOT NULL,
                gate_name TEXT NOT NULL,
                late_night_cutoff TEXT NOT NULL,
                extra_eta_mins INTEGER NOT NULL DEFAULT 5,
                drop_instructions TEXT NOT NULL,
                is_active_now INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS availability_alerts (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                restaurant_id TEXT NOT NULL,
                hostel_block_id TEXT,
                notify_type TEXT NOT NULL DEFAULT 'back_open',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                FOREIGN KEY (restaurant_id) REFERENCES restaurants(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS groups (
                id TEXT PRIMARY KEY,
                code TEXT UNIQUE NOT NULL,
                share_link TEXT NOT NULL,
                title TEXT NOT NULL,
                host_user_id TEXT NOT NULL,
                restaurant_id TEXT,
                hostel_block_id TEXT,
                status TEXT NOT NULL DEFAULT 'open',
                split_mode TEXT NOT NULL DEFAULT 'itemized',
                delivery_fee INTEGER NOT NULL DEFAULT 25,
                discount_amount INTEGER NOT NULL DEFAULT 0,
                coupon_code TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (restaurant_id) REFERENCES restaurants(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS group_members (
                id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                name TEXT NOT NULL,
                avatar_color TEXT NOT NULL DEFAULT '#FC8019',
                is_host INTEGER NOT NULL DEFAULT 0,
                payment_status TEXT NOT NULL DEFAULT 'pending',
                joined_at TEXT NOT NULL,
                FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS group_cart_items (
                id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                member_id TEXT NOT NULL,
                menu_item_id TEXT,
                restaurant_id TEXT,
                restaurant_name TEXT DEFAULT '',
                item_name TEXT NOT NULL,
                unit_price INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                is_veg INTEGER NOT NULL DEFAULT 1,
                note TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
                FOREIGN KEY (member_id) REFERENCES group_members(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                order_type TEXT NOT NULL DEFAULT 'solo',
                group_id TEXT,
                restaurant_name TEXT NOT NULL,
                items_json TEXT NOT NULL,
                subtotal INTEGER NOT NULL,
                discount INTEGER NOT NULL DEFAULT 0,
                delivery_fee INTEGER NOT NULL DEFAULT 0,
                total INTEGER NOT NULL,
                hostel_block TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'simulated_confirmed',
                is_simulated INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                session_id TEXT NOT NULL DEFAULT 'default',
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                suggested_items_json TEXT NOT NULL DEFAULT '[]',
                context_json TEXT NOT NULL DEFAULT '{}',
                provider TEXT NOT NULL DEFAULT 'local_fallback',
                created_at TEXT NOT NULL
            );
            """
        )


def parse_json_list(raw: str | None) -> list[Any]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return []


def parse_json_dict(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}
