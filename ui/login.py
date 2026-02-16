"""ui/login.py

Widok logowania.
"""

from __future__ import annotations

import streamlit as st

from core.models import User
from core.session import set_flash, show_flash
from core.config import APP_TITLE


def render_login() -> None:
    """Ekran logowania."""
    st.title(APP_TITLE)
    st.caption("Wersja demonstracyjna: SQLite + Streamlit")

    left, center, right = st.columns([1, 2, 1])
    with center:
        with st.container():
            st.info("Dane demo:\n- Kierownik: `kierownik` / `admin123`\n- Klient: `klient` / `user123`")

            with st.form("login_form", clear_on_submit=False):
                login_inp = st.text_input("Login", placeholder="Wpisz login")
                pass_inp = st.text_input("Hasło", type="password", placeholder="Wpisz hasło")
                submit = st.form_submit_button("Zaloguj")

            if submit:
                user = User.login_user(login_inp.strip(), pass_inp)
                if user:
                    st.session_state.logged_user = user
                    st.session_state.page = "manager" if user.role == "manager" else "client"
                    set_flash("success", f"Zalogowano jako: {user.name} {user.surname}")
                    st.rerun()
                else:
                    st.error("Nieprawidłowe dane logowania.")


# ------------------------- WIDOKI KIEROWNIKA ----------------------------------


