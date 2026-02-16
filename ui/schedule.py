"""ui/schedule.py

Harmonogram aukcji + miejsca na inne wydarzenia (TODO).
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional, Tuple

import pandas as pd
import database_manager as dbm


def fetch_auction_schedule(owner_id: Optional[int] = None, only_active: bool = False) -> pd.DataFrame:
    """Zwraca harmonogram aukcji jako DataFrame.

    owner_id:
        - None -> wszystkie aukcje w systemie (widok klienta)
        - liczba -> aukcje powiązane z końmi danego kierownika
    only_active:
        - True -> tylko aktywne aukcje
    """
    conn = dbm.get_connection()
    where = []
    params: List[object] = []

    if only_active:
        where.append("a.is_active = 1")
    if owner_id is not None:
        where.append("h.owner_id = ?")
        params.append(int(owner_id))

    where_sql = ("WHERE " + " AND ".join(where)) if where else ""
    q = f"""
        SELECT
            a.auction_id,
            a.start_date,
            a.end_date,
            a.is_active,
            a.current_price,
            a.min_bid_increment,
            a.winner_id,
            h.horse_id,
            h.name AS horse_name,
            h.breed
        FROM auctions a
        JOIN horses h ON a.horse_id = h.horse_id
        {where_sql}
        ORDER BY a.end_date ASC
    """
    df = pd.read_sql_query(q, conn, params=params)
    conn.close()

    if df.empty:
        return df

    # Wyliczamy pomocnicze pola „ile zostało czasu” (na podstawie daty końca).
    df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce").dt.date
    df["end_date"] = pd.to_datetime(df["end_date"], errors="coerce").dt.date
    today = date.today()
    df["dni_do_zakonczenia"] = df["end_date"].apply(lambda d: (d - today).days if pd.notnull(d) else None)
    df["status"] = df["is_active"].apply(lambda x: "Aktywna" if int(x) == 1 else "Zakończona")
    df["lider"] = df["winner_id"].apply(lambda x: "Brak ofert" if x is None else f"ID {int(x)}")

    return df


# ==============================================================================
# 4. WIDOKI APLIKACJI
# ==============================================================================


