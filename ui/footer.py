"""ui/footer.py

Stopka aplikacji (fixed footer).
"""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from core.config import APP_TITLE, APP_VERSION


def render_footer() -> None:
    """Renderuje prostą stopkę (widoczną na każdej podstronie).

    W Streamlit nie ma klasycznego „layoutu” jak w frameworkach WWW,
    więc stopkę wstrzykujemy jako HTML z pozycjonowaniem fixed.
    """
    u = st.session_state.get("logged_user")
    if u:
        role_pl = "Kierownik" if getattr(u, "role", "") == "manager" else "Klient"
        user_label = f"{u.name} {u.surname} ({role_pl})"
    else:
        user_label = "Niezalogowany"

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    st.markdown(
        f"""
        <div class="app-footer">
            <strong>{APP_TITLE}</strong>
            <span class="muted">v{APP_VERSION}</span>
            <span class="muted"> • Użytkownik: {user_label} • {now}</span>
            <span class="muted" style="float:right;">Demo • Wiadomości i harmonogram: wersja podstawowa</span>
        </div>
        """,
        unsafe_allow_html=True,
    )






# ==============================================================================
# 3.1 FUNKCJE WSPÓLNE: WIADOMOŚCI + HARMONOGRAM
# ==============================================================================


