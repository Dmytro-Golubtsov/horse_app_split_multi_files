"""app.py

Główny plik uruchomieniowy Streamlit.

Uruchamianie:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

import database_manager as dbm
from core.config import APP_TITLE
from core.session import ensure_session_defaults
from ui.styles import apply_global_styles
from ui.login import render_login
from ui.manager import render_manager
from ui.client import render_client
from ui.footer import render_footer


def main() -> None:
    """Punkt wejścia aplikacji."""
    st.set_page_config(page_title=APP_TITLE, layout="wide")

    # Style globalne (CSS).
    apply_global_styles()

    # Inicjalizacja bazy danych (tabele).
    dbm.init_db()

    # Domyślne wartości w session_state.
    ensure_session_defaults()

    # Router widoków.
    if st.session_state.logged_user is None:
        render_login()
    else:
        u = st.session_state.logged_user
        # Uwaga: obiekt w session_state jest instancją Manager/Client.
        if u.role == "manager":
            render_manager(u)  # type: ignore[arg-type]
        else:
            render_client(u)  # type: ignore[arg-type]

    # Stopka na każdej stronie (na końcu, żeby była „na wierzchu” UI).
    render_footer()


if __name__ == "__main__":
    main()
