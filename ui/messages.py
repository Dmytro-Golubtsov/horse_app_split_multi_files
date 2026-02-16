"""ui/messages.py

Moduł wiadomości (klient <-> kierownik).
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Tuple, List

import streamlit as st

import database_manager as dbm
from core.utils import to_safe_html

def _html(s: object) -> str:
    """Wrapper kompatybilności: bezpieczne formatowanie do HTML."""
    return to_safe_html(s)


def get_user_display_name(user_id: int) -> str:
    """Zwraca czytelną nazwę użytkownika na podstawie user_id."""
    rows = dbm.get_users("user_id = ?", (int(user_id),))
    if not rows:
        return f"Użytkownik {user_id}"
    r = rows[0]
    return f"{r['name']} {r['surname']}"




def fetch_messages(user_a: int, user_b: int) -> List[dict]:
    """Pobiera historię rozmowy (ostatnie wiadomości) pomiędzy dwoma użytkownikami."""
    rows = dbm.get_messages_between(int(user_a), int(user_b), limit=200)
    return [dict(r) for r in rows]




def render_conversation(messages: List[dict], me_id: int, me_name: str, other_name: str) -> None:
    """Renderuje rozmowę jako proste „dymki” (bez użycia st.chat_message)."""
    if not messages:
        st.caption("Brak wiadomości w tej rozmowie.")
        return

    for m in messages:
        is_me = int(m.get("sender_id", -1)) == int(me_id)
        wrap_cls = "msg-me" if is_me else "msg-them"
        sender = me_name if is_me else other_name
        created = m.get("created_at", "")
        content = m.get("content", "")

        st.markdown(
            f"""
            <div class="msg-wrap {wrap_cls}">
              <div class="msg-bubble">
                {_html(content)}
                <div class="msg-meta">{_html(sender)} • {_html(created)}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )




def send_message(sender_id: int, receiver_id: int, content: str) -> Tuple[bool, str]:
    """Wysyła wiadomość (z podstawową walidacją)."""
    content = (content or "").strip()
    if not content:
        return False, "Wiadomość jest pusta."
    if len(content) > 1000:
        return False, "Wiadomość jest za długa (max 1000 znaków)."

    dbm.insert_message(int(sender_id), int(receiver_id), content)
    return True, "Wiadomość została wysłana."



