"""database_manager.py

Warstwa dostępu do bazy danych (SQLite) dla aplikacji Streamlit.

Założenia:
- Każde wywołanie otwiera własne połączenie do SQLite i zamyka je po zakończeniu operacji.
  To podejście jest bezpieczne w środowisku Streamlit (wiele rerunów / wątki).
- Tabele są tworzone w init_db() jeśli nie istnieją.
"""

from __future__ import annotations

import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

DB_FILE = str(Path(__file__).with_name("horse_app.db"))
def _sha256(value: str) -> str:
    """Prosty skrót SHA-256 (do haseł demo i porównań).

    Uwaga: w prawdziwej aplikacji produkcyjnej lepiej użyć hashowania z solą i kosztem (np. bcrypt/argon2).
    W tej aplikacji zostawiamy SHA-256, bo to projekt edukacyjny.
    """
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def seed_demo_data_if_empty(conn: sqlite3.Connection) -> None:
    """Wstawia dane demo tylko wtedy, gdy tabela `users` jest pusta.

    Cel:
    - po pierwszym uruchomieniu od razu da się zalogować (kierownik/klient),
    - nie nadpisujemy danych, jeśli baza już zawiera użytkowników.
    """
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    count = int(cur.fetchone()[0] or 0)
    if count > 0:
        return

    # --- Użytkownicy demo ---
    cur.execute(
        """
        INSERT INTO users (login, password_hash, name, surname, role, wallet_balance)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        ("kierownik", _sha256("admin123"), "Jan", "Kowalski", "manager", 0),
    )
    manager_id = int(cur.lastrowid)

    cur.execute(
        """
        INSERT INTO users (login, password_hash, name, surname, role, wallet_balance)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        ("klient", _sha256("user123"), "Anna", "Nowak", "client", 50000),
    )
    client_id = int(cur.lastrowid)

    # --- Konie demo przypisane do kierownika ---
    cur.execute(
        """
        INSERT INTO horses (name, breed, sex, weight, color, birth_date, owner_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        ("Błyskawica", "Arabski", "Klacz", 450, "Siwy", "2019-05-12", manager_id),
    )
    cur.execute(
        """
        INSERT INTO horses (name, breed, sex, weight, color, birth_date, owner_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        ("Grom", "Angielski", "Ogier", 520, "Gniady", "2020-03-01", manager_id),
    )

    # Opcjonalnie: jedna przykładowa wiadomość, żeby UI “Wiadomości” nie było puste.
    cur.execute(
        """
        INSERT INTO messages (sender_id, receiver_id, created_at, content, is_read)
        VALUES (?, ?, ?, ?, ?)
        """,
        (client_id, manager_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Dzień dobry! Czy są dziś jakieś aukcje?", 0),
    )

    conn.commit()


def get_connection() -> sqlite3.Connection:
    """Tworzy i zwraca połączenie do bazy SQLite.

    Ważne:
    - row_factory ustawiamy na sqlite3.Row, aby odczytywać pola po nazwach (jak słownik),
    - w SQLite klucze obce są domyślnie wyłączone, więc włączamy je przez PRAGMA.
    """
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Inicjalizuje schemat bazy danych (tworzy tabele, jeśli nie istnieją)."""
    conn = get_connection()
    c = conn.cursor()

    # --- Tabela UŻYTKOWNIKÓW ---
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE,
            password_hash TEXT,
            name TEXT,
            surname TEXT,
            role TEXT,
            wallet_balance REAL DEFAULT 0
        )
        """
    )

    # --- Tabela KONI ---
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS horses (
            horse_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            breed TEXT,
            sex TEXT,
            weight REAL,
            color TEXT,
            birth_date TEXT,
            is_in_auction BOOLEAN DEFAULT 0,
            owner_id INTEGER,
            FOREIGN KEY(owner_id) REFERENCES users(user_id)
        )
        """
    )

    # --- Tabela AUKCJI ---
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS auctions (
            auction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            horse_id INTEGER,
            start_date TEXT,
            end_date TEXT,
            min_price REAL,
            min_bid_increment REAL,
            current_price REAL,
            winner_id INTEGER NULL,
            is_active BOOLEAN DEFAULT 1,
            FOREIGN KEY(horse_id) REFERENCES horses(horse_id),
            FOREIGN KEY(winner_id) REFERENCES users(user_id)
        )
        """
    )

    # --- Tabela WIADOMOŚCI ---
    # Prosty moduł komunikacji klient <-> kierownik.
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            receiver_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            content TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            FOREIGN KEY(sender_id) REFERENCES users(user_id),
            FOREIGN KEY(receiver_id) REFERENCES users(user_id)
        )
        """
    )
    seed_demo_data_if_empty(conn)
    conn.commit()
    conn.close()


# ==============================================================================
# ODCZYT DANYCH
# ==============================================================================

def get_horses(where_clause: str = "", params: Sequence[object] = ()) -> List[sqlite3.Row]:
    """Zwraca rekordy koni.

    where_clause:
        - puste -> wszystkie konie
        - np. "owner_id = ?" + params -> filtrowanie
    """
    conn = get_connection()
    query = "SELECT * FROM horses"
    if where_clause:
        query += " WHERE " + where_clause
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return rows


def get_users(where_clause: str = "", params: Sequence[object] = ()) -> List[sqlite3.Row]:
    """Zwraca rekordy użytkowników."""
    conn = get_connection()
    query = "SELECT * FROM users"
    if where_clause:
        query += " WHERE " + where_clause
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return rows


# ==============================================================================
# ZAPIS DANYCH (INSERT)
# ==============================================================================

def insert_user(user, password_hash: str) -> int:
    """Dodaje użytkownika do bazy i zwraca jego user_id."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO users (login, password_hash, name, surname, role)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user.login, password_hash, user.name, user.surname, user.role),
    )
    conn.commit()
    user_id = int(cur.lastrowid)
    conn.close()
    return user_id


def insert_horse(horse, owner_id: int) -> int:
    """Dodaje konia do bazy i zwraca horse_id."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO horses (name, breed, sex, weight, color, birth_date, is_in_auction, owner_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            horse.name,
            horse.breed,
            horse.sex,
            horse.weight,
            horse.color,
            horse.birth_date,
            int(horse.is_in_auction),
            int(owner_id),
        ),
    )
    conn.commit()
    horse_id = int(cur.lastrowid)
    conn.close()
    return horse_id


def insert_auction(auction) -> int:
    """Dodaje aukcję do bazy i zwraca auction_id."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO auctions
        (horse_id, start_date, end_date, min_price, min_bid_increment, current_price, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            int(auction.horse_id),
            auction.start_date,
            auction.end_date,
            float(auction.min_price),
            float(auction.min_increment),
            float(auction.current_price),
            int(auction.is_active),
        ),
    )
    conn.commit()
    auction_id = int(cur.lastrowid)
    conn.close()
    return auction_id


# ==============================================================================
# WIADOMOŚCI
# ==============================================================================

def insert_message(sender_id: int, receiver_id: int, content: str, created_at: Optional[str] = None) -> int:
    """Dodaje wiadomość do bazy i zwraca message_id."""
    if created_at is None:
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO messages (sender_id, receiver_id, created_at, content, is_read)
        VALUES (?, ?, ?, ?, 0)
        """,
        (int(sender_id), int(receiver_id), created_at, content),
    )
    conn.commit()
    msg_id = int(cur.lastrowid)
    conn.close()
    return msg_id


def get_messages_between(user_a: int, user_b: int, limit: int = 200) -> List[sqlite3.Row]:
    """Zwraca rozmowę pomiędzy user_a i user_b (chronologicznie)."""
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT message_id, sender_id, receiver_id, created_at, content, is_read
        FROM messages
        WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?)
        ORDER BY created_at ASC, message_id ASC
        LIMIT ?
        """,
        (int(user_a), int(user_b), int(user_b), int(user_a), int(limit)),
    ).fetchall()
    conn.close()
    return rows
