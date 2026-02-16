"""core/models.py

Modele (dataclasses) oraz logika biznesowa dla aplikacji.

Uwaga:
- Funkcje dostępu do bazy są w module database_manager (importowany jako dbm).
- Metody w klasach Manager/Client wykonują zapytania tylko na „swoich” danych.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List, Optional, Tuple

import pandas as pd
import database_manager as dbm

from core.utils import hash_password


@dataclass
class Horse:
    """Model konia używany po stronie aplikacji (warstwa logiki)."""
    horse_id: int
    name: str
    owner: str
    sex: str
    breed: str
    weight: float
    color: str
    birth_date: str
    is_in_auction: int  # 0/1 z SQLite


@dataclass
class Auction:
    """Model aukcji używany po stronie aplikacji."""
    auction_id: int
    horse_id: int
    current_price: float
    min_price: float
    min_increment: float
    start_date: str
    end_date: str
    winner_id: Optional[int]
    is_active: int  # 0/1 z SQLite
    horse_name: Optional[str] = None  # ułatwia UI (opcjonalnie z JOIN)


@dataclass
class User:
    """Model użytkownika + logowanie."""
    user_id: int
    name: str
    surname: str
    login: str
    role: str

    @staticmethod
    def login_user(login: str, password: str) -> Optional["User"]:
        """
        Logowanie:
        - sprawdzamy login i hash hasła w bazie,
        - zwracamy obiekt Manager lub Client.
        """
        rows = dbm.get_users(
            "login = ? AND password_hash = ?",
            (login, hash_password(password)),
        )
        if not rows:
            return None

        u = rows[0]
        if u["role"] == "manager":
            return Manager(u["user_id"], u["name"], u["surname"], u["login"], role="manager")
        return Client(u["user_id"], u["name"], u["surname"], u["login"], role="client", wallet_balance=u["wallet_balance"])


@dataclass
class Manager(User):
    """Kierownik placówki: dodaje konie, tworzy i kontroluje aukcje."""

    def get_all_horses(self) -> List[Horse]:
        """Zwraca wszystkie konie należące do kierownika."""
        rows = dbm.get_horses("owner_id = ?", (self.user_id,))
        return [
            Horse(
                horse_id=r["horse_id"],
                name=r["name"],
                owner=f"{self.name} {self.surname}",
                sex=r["sex"],
                breed=r["breed"],
                weight=r["weight"],
                color=r["color"],
                birth_date=r["birth_date"],
                is_in_auction=r["is_in_auction"],
            )
            for r in rows
        ]

    def get_horse_details(self, horse_id: int) -> Optional[Horse]:
        """Zwraca szczegóły konia (tylko jeśli należy do kierownika)."""
        rows = dbm.get_horses("horse_id = ? AND owner_id = ?", (horse_id, self.user_id))
        if not rows:
            return None
        r = rows[0]
        return Horse(
            horse_id=r["horse_id"],
            name=r["name"],
            owner=f"{self.name} {self.surname}",
            sex=r["sex"],
            breed=r["breed"],
            weight=r["weight"],
            color=r["color"],
            birth_date=r["birth_date"],
            is_in_auction=r["is_in_auction"],
        )

    def get_available_horses(self) -> List[Horse]:
        """Zwraca konie dostępne do wystawienia (nie są w aukcji)."""
        rows = dbm.get_horses("owner_id = ? AND is_in_auction = 0", (self.user_id,))
        return [
            Horse(
                horse_id=r["horse_id"],
                name=r["name"],
                owner=f"{self.name} {self.surname}",
                sex=r["sex"],
                breed=r["breed"],
                weight=r["weight"],
                color=r["color"],
                birth_date=r["birth_date"],
                is_in_auction=r["is_in_auction"],
            )
            for r in rows
        ]

    def get_active_auctions(self) -> List[Auction]:
        """Zwraca aktywne aukcje dla koni kierownika."""
        conn = dbm.get_connection()
        q = """
            SELECT a.*, h.name AS horse_name
            FROM auctions a
            JOIN horses h ON a.horse_id = h.horse_id
            WHERE h.owner_id = ? AND a.is_active = 1
            ORDER BY a.end_date ASC
        """
        rows = conn.execute(q, (self.user_id,)).fetchall()
        conn.close()
        return [
            Auction(
                auction_id=r["auction_id"],
                horse_id=r["horse_id"],
                current_price=r["current_price"],
                min_price=r["min_price"],
                min_increment=r["min_bid_increment"],
                start_date=r["start_date"],
                end_date=r["end_date"],
                winner_id=r["winner_id"],
                is_active=r["is_active"],
                horse_name=r["horse_name"],
            )
            for r in rows
        ]

    def register_new_horse(self, name: str, breed: str, sex: str, weight: float, color: str, birth_date: str) -> Tuple[bool, str]:
        """
        Rejestracja nowego konia.

        Uwaga: w bazie nie przechowujemy ceny zakupu – dlatego nie ma jej w modelu.
        """
        horse = Horse(
            horse_id=-1,
            name=name,
            owner="",
            breed=breed,
            sex=sex,
            weight=weight,
            color=color,
            birth_date=birth_date,
            is_in_auction=0,
        )
        dbm.insert_horse(horse, self.user_id)
        return True, "Koń został zarejestrowany w systemie."

    def create_auction(self, horse_id: int, start_date: str, end_date: str, min_price: float, min_bid_increment: float) -> Tuple[bool, str]:
        """Tworzy aukcję i ustawia flagę is_in_auction=1 dla konia."""
        rows = dbm.get_horses("horse_id = ? AND owner_id = ?", (horse_id, self.user_id))
        if not rows:
            return False, "Nie znaleziono konia o podanym ID."
        if rows[0]["is_in_auction"]:
            return False, "Ten koń jest już wystawiony na aukcję."

        auction = Auction(
            auction_id=-1,
            horse_id=horse_id,
            start_date=start_date,
            end_date=end_date,
            min_price=min_price,
            min_increment=min_bid_increment,
            current_price=min_price,
            is_active=1,
            winner_id=None,
        )
        dbm.insert_auction(auction)

        # Oznaczamy konia jako „w aukcji”.
        conn = dbm.get_connection()
        conn.execute("UPDATE horses SET is_in_auction = 1 WHERE horse_id = ?", (horse_id,))
        conn.commit()
        conn.close()
        return True, "Aukcja została opublikowana."

    def cancel_auction(self, auction_id: int) -> Tuple[bool, str]:
        """
        Anuluje aukcję:
        - zwraca środki aktualnemu liderowi (jeśli istnieje),
        - odblokowuje konia (is_in_auction=0),
        - usuwa rekord aukcji.
        """
        conn = dbm.get_connection()
        cur = conn.cursor()
        try:
            auction = cur.execute("SELECT * FROM auctions WHERE auction_id = ?", (auction_id,)).fetchone()
            if not auction:
                return False, "Aukcja nie istnieje."

            # Jeśli jest lider, zwracamy mu aktualnie „zamrożoną” kwotę.
            if auction["winner_id"] is not None:
                cur.execute(
                    "UPDATE users SET wallet_balance = wallet_balance + ? WHERE user_id = ?",
                    (auction["current_price"], auction["winner_id"]),
                )

            cur.execute("UPDATE horses SET is_in_auction = 0 WHERE horse_id = ?", (auction["horse_id"],))
            cur.execute("DELETE FROM auctions WHERE auction_id = ?", (auction_id,))
            conn.commit()
            return True, "Aukcja anulowana. Środki zwrócone, koń odblokowany."
        except Exception as e:
            conn.rollback()
            return False, f"Błąd bazy danych: {e}"
        finally:
            conn.close()

    def end_auction_now(self, auction_id: int) -> Tuple[bool, str]:
        """Kończy aukcję (ustawia is_active=0)."""
        conn = dbm.get_connection()
        try:
            conn.execute("UPDATE auctions SET is_active = 0 WHERE auction_id = ?", (auction_id,))
            conn.commit()
            return True, "Aukcja została zakończona."
        except Exception as e:
            conn.rollback()
            return False, f"Błąd bazy danych: {e}"
        finally:
            conn.close()


@dataclass
class Client(User):
    """Klient: przegląda aukcje, licytuje, ma portfel."""
    wallet_balance: float = 0.0

    def get_wallet_balance(self) -> float:
        """Pobiera saldo portfela bezpośrednio z bazy (zawsze aktualne)."""
        conn = dbm.get_connection()
        bal = conn.execute("SELECT wallet_balance FROM users WHERE user_id = ?", (self.user_id,)).fetchone()[0]
        conn.close()
        return float(bal)

    def place_bid(self, auction_id: int, bid_amount: float) -> Tuple[bool, str]:
        """
        Składa ofertę:
        - sprawdza minimalną kwotę i saldo,
        - zwraca środki poprzedniemu liderowi,
        - pobiera środki od nowego lidera,
        - aktualizuje current_price i winner_id.
        """
        conn = dbm.get_connection()
        cur = conn.cursor()
        try:
            auction = cur.execute("SELECT * FROM auctions WHERE auction_id = ?", (auction_id,)).fetchone()
            if not auction or not auction["is_active"]:
                return False, "Ta aukcja jest już zakończona."

            current_bal = cur.execute("SELECT wallet_balance FROM users WHERE user_id = ?", (self.user_id,)).fetchone()[0]

            # Minimalna wymagana oferta:
            if auction["winner_id"] is None:
                min_required = float(auction["current_price"])
            else:
                min_required = float(auction["current_price"]) + float(auction["min_bid_increment"])

            if bid_amount < min_required:
                return False, f"Minimalna oferta to {pln(min_required)}."

            if float(current_bal) < float(bid_amount):
                return False, "Masz za mało środków w portfelu."

            # Zwrot poprzedniemu liderowi (jeśli był).
            if auction["winner_id"] is not None:
                prev_winner_id = auction["winner_id"]
                prev_price = auction["current_price"]
                cur.execute(
                    "UPDATE users SET wallet_balance = wallet_balance + ? WHERE user_id = ?",
                    (prev_price, prev_winner_id),
                )

            # Pobieramy środki od nowego lidera.
            cur.execute(
                "UPDATE users SET wallet_balance = wallet_balance - ? WHERE user_id = ?",
                (bid_amount, self.user_id),
            )

            # Aktualizacja aukcji.
            cur.execute(
                "UPDATE auctions SET current_price = ?, winner_id = ? WHERE auction_id = ?",
                (bid_amount, self.user_id, auction_id),
            )
            conn.commit()
            return True, "Oferta została przyjęta."
        except Exception as e:
            conn.rollback()
            return False, f"Błąd bazy danych: {e}"
        finally:
            conn.close()

    def check_won_auctions(self) -> pd.DataFrame:
        """Zwraca zakończone aukcje wygrane przez klienta."""
        conn = dbm.get_connection()
        q = """
            SELECT a.current_price, h.name
            FROM auctions a
            JOIN horses h ON a.horse_id = h.horse_id
            WHERE a.winner_id = ? AND a.is_active = 0
            ORDER BY a.end_date DESC
        """
        df = pd.read_sql_query(q, conn, params=(self.user_id,))
        conn.close()
        return df


# ==============================================================================
