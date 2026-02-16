"""core/session.py

Operacje na session_state oraz proste narzędzia UI (komunikaty).
"""

from __future__ import annotations

import streamlit as st


def ensure_session_defaults() -> None:
    """Ustawia domyślne wartości w session_state, jeśli ich brakuje."""
    defaults = {
        "logged_user": None,
        "page": "login",  # login / manager / client
        "mgr_nav": "Panel",
        "cli_nav": "Panel",
        "selected_horse_id": None,
        "selected_auction_id": None,
        "flash": None,  # (kind, message)
        "cli_msg_manager_id": None,
        "mgr_msg_client_id": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def set_flash(kind: str, message: str) -> None:
    """Ustawia jednorazowy komunikat (np. success/error/info) do pokazania w UI."""
    st.session_state.flash = (kind, message)


def show_flash() -> None:
    """Wyświetla komunikat flash, jeśli istnieje, i czyści go po pokazaniu."""
    if not st.session_state.flash:
        return

    kind, msg = st.session_state.flash
    if kind == "success":
        st.success(msg)
    elif kind == "error":
        st.error(msg)
    elif kind == "warning":
        st.warning(msg)
    else:
        st.info(msg)

    st.session_state.flash = None


def logout() -> None:
    """Wylogowanie użytkownika (reset stanu)."""
    st.session_state.logged_user = None
    st.session_state.page = "login"
    st.session_state.mgr_nav = "Panel"
    st.session_state.cli_nav = "Panel"
    st.session_state.selected_horse_id = None
    st.session_state.selected_auction_id = None
    st.session_state.cli_msg_manager_id = None
    st.session_state.mgr_msg_client_id = None
    st.session_state.flash = None
    st.rerun()
