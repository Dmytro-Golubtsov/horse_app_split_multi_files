"""ui/client.py

Widoki i nawigacja dla roli: klient.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

import pandas as pd
import streamlit as st

import database_manager as dbm

from core.models import Client
from core.session import logout, set_flash, show_flash
from core.utils import pln
from ui.messages import fetch_messages, get_user_display_name, render_conversation, send_message

from ui.schedule import fetch_auction_schedule


def cli_sidebar(cli: Client) -> str:
    """Sidebar klienta: nawigacja + portfel."""
    st.sidebar.markdown(f"### {cli.name} {cli.surname}")
    st.sidebar.caption("Rola: Klient")
    st.sidebar.metric("Portfel", pln(cli.get_wallet_balance()))
    st.sidebar.divider()

    pages = ["Panel", "Aukcje", "Wiadomości", "Harmonogram"]
    if st.session_state.cli_nav not in pages:
        st.session_state.cli_nav = "Panel"

    choice = st.sidebar.radio("Nawigacja", pages, index=pages.index(st.session_state.cli_nav))
    st.session_state.cli_nav = choice

    st.sidebar.divider()
    if st.sidebar.button("Wyloguj", key="cli_logout"):
        logout()

    return choice




def render_client_panel(cli: Client) -> None:
    """Panel klienta.

    Podobnie jak w pierwotnym UI:
    - pokazujemy kafelki modułów,
    - część przycisków jest celowo zablokowana (disabled=True), aby zachować wygląd „panelu”
      mimo braku implementacji funkcji.
    """
    st.header("Strefa klienta")
    show_flash()

    # Informacja o wygranych aukcjach
    won = cli.check_won_auctions()
    if not won.empty:
        st.warning("Masz wygrane aukcje do odebrania w placówce.")
        for _, row in won.iterrows():
            st.write(f"- Koń: **{row['name']}**, kwota: **{pln(row['current_price'])}**")

    st.divider()

    # Kafelki (stary układ)
    row1 = st.columns(3, gap="large")
    with row1[0]:
        st.info("**Aukcje koni**")
        st.write("Przeglądaj aktywne aukcje i licytuj.")
        if st.button("Wejdź", key="cli_tile_auctions"):
            st.session_state.cli_nav = "Aukcje"
            st.rerun()

    with row1[1]:
        st.warning("**Bilety**")
        st.caption("Twoje bilety na wyścigi. (Wkrótce)")
        st.button("Wejdź", key="cli_tile_tickets", disabled=True)

    with row1[2]:
        st.warning("**Zakłady**")
        st.caption("Obstawianie wyścigów. (Wkrótce)")
        st.button("Wejdź", key="cli_tile_bets", disabled=True)

    st.markdown("---")

    row2 = st.columns(3, gap="large")
    with row2[0]:
        st.warning("**Portfel**")
        st.caption("Wpłata i wypłata środków z konta. (Wkrótce)")
        st.button("Wejdź", key="cli_tile_wallet", disabled=True)

    with row2[1]:
        st.info("**Kalendarz wydarzeń**")
        st.caption("Harmonogram aukcji oraz inne wydarzenia (część funkcji w przygotowaniu).")
        if st.button("Wejdź", key="cli_tile_calendar"):
            st.session_state.cli_nav = "Harmonogram"
            st.rerun()

    with row2[2]:
        st.warning("**Ustawienia konta**")
        st.caption("Zmiana hasła lub danych. (Wkrótce)")
        st.button("Wejdź", key="cli_tile_settings", disabled=True)


    st.divider()
    cA, cB = st.columns(2, gap="large")
    with cA:
        render_client_messages_widget(cli)
    with cB:
        render_client_schedule_widget(cli)




def fetch_active_auctions_df() -> pd.DataFrame:
    """Pobiera aktywne aukcje (dla klienta) jako DataFrame."""
    conn = dbm.get_connection()
    q = """
        SELECT a.auction_id, a.current_price, a.min_bid_increment, a.end_date,
               h.horse_id, h.name, h.breed, h.sex, h.birth_date, h.color, h.weight
        FROM auctions a
        JOIN horses h ON a.horse_id = h.horse_id
        WHERE a.is_active = 1
        ORDER BY a.end_date ASC
    """
    df = pd.read_sql_query(q, conn)
    conn.close()
    return df




def render_client_auctions(cli: Client) -> None:
    """Widok: lista aukcji + licytowanie."""
    st.header("Aukcje")
    show_flash()

    df = fetch_active_auctions_df()
    if df.empty:
        st.info("Brak aktywnych aukcji.")
        return

    left, right = st.columns([2, 1], gap="large")

    with left:
        st.subheader("Dostępne aukcje")
        view_df = df[["auction_id", "name", "breed", "current_price", "min_bid_increment", "end_date"]].rename(
            columns={
                "auction_id": "ID aukcji",
                "name": "Koń",
                "breed": "Rasa",
                "current_price": "Aktualna cena",
                "min_bid_increment": "Min. przebicie",
                "end_date": "Koniec",
            }
        )
        st.dataframe(view_df, use_container_width=True, hide_index=True)

        # Wybór aukcji (prostym selectboxem).
        options = {
            int(r["auction_id"]): f"{r['name']} (ID aukcji {int(r['auction_id'])})"
            for _, r in df.iterrows()
        }
        default_id = st.session_state.selected_auction_id or next(iter(options.keys()))
        if default_id not in options:
            default_id = next(iter(options.keys()))

        selected_auction_id = st.selectbox(
            "Wybierz aukcję do licytowania",
            list(options.keys()),
            index=list(options.keys()).index(default_id),
            format_func=lambda x: options[x],
            key="cli_auction_select",
        )
        st.session_state.selected_auction_id = int(selected_auction_id)

    with right:
        st.subheader("Licytowanie")
        row = df[df["auction_id"] == st.session_state.selected_auction_id].iloc[0]

        st.write(f"**Koń:** {row['name']}")
        st.write(f"**Rasa:** {row['breed']}")
        st.write(f"**Płeć:** {row['sex']}")
        st.write(f"**Maść:** {row['color']}")
        st.write(f"**Waga:** {row['weight']} kg")
        st.write(f"**Data ur.:** {row['birth_date']}")
        st.write(f"**Koniec:** {row['end_date']}")

        st.divider()
        st.metric("Aktualna cena", pln(row["current_price"]))
        st.caption(f"Minimalne przebicie: {pln(row['min_bid_increment'])}")

        # Ustalenie minimalnej oferty (na podstawie aktualnego stanu aukcji w DB).
        conn = dbm.get_connection()
        arow = conn.execute("SELECT current_price, min_bid_increment, winner_id FROM auctions WHERE auction_id = ?", (int(row["auction_id"]),)).fetchone()
        conn.close()

        if arow is None:
            st.error("Nie znaleziono aukcji w bazie (błąd danych).")
            return

        if arow["winner_id"] is None:
            min_required = float(arow["current_price"])
        else:
            min_required = float(arow["current_price"]) + float(arow["min_bid_increment"])

        offer = st.number_input(
            "Twoja oferta (PLN)",
            min_value=float(min_required),
            step=float(arow["min_bid_increment"]) if float(arow["min_bid_increment"]) > 0 else 1.0,
            value=float(min_required),
            key="cli_offer_input",
        )

        if st.button("Złóż ofertę", key="cli_place_bid"):
            ok, msg = cli.place_bid(int(row["auction_id"]), float(offer))
            if ok:
                set_flash("success", msg)
                st.rerun()
            else:
                st.error(msg)





def render_client_messages_widget(cli: Client) -> None:
    """Mini-widżet kontaktu z kierownikiem (panel klienta)."""
    st.subheader("Kontakt z kierownikiem")

    managers = dbm.get_users("role = 'manager'", ())
    if not managers:
        st.caption("Brak kierownika w systemie.")
        return

    mgr_opts = {int(m["user_id"]): f"{m['name']} {m['surname']} ({m['login']})" for m in managers}
    default_id = st.session_state.cli_msg_manager_id or next(iter(mgr_opts.keys()))
    if default_id not in mgr_opts:
        default_id = next(iter(mgr_opts.keys()))

    target_id = st.selectbox(
        "Adresat",
        list(mgr_opts.keys()),
        index=list(mgr_opts.keys()).index(default_id),
        format_func=lambda x: mgr_opts[x],
        key="cli_widget_target_manager",
    )
    st.session_state.cli_msg_manager_id = int(target_id)

    # Podgląd ostatnich wiadomości w rozmowie.
    msgs = fetch_messages(cli.user_id, int(target_id))
    if msgs:
        st.caption("Ostatnie wiadomości")
        render_conversation(msgs[-5:], me_id=cli.user_id, me_name=f"{cli.name} {cli.surname}", other_name=get_user_display_name(int(target_id)))
    else:
        st.caption("Brak historii rozmowy.")

    with st.form("cli_quick_message_form", clear_on_submit=True):
        content = st.text_area("Wiadomość", height=90, placeholder="Napisz wiadomość…")
        send = st.form_submit_button("Wyślij")

    if send:
        ok, msg = send_message(cli.user_id, int(target_id), content)
        if ok:
            set_flash("success", msg)
            st.rerun()
        else:
            st.error(msg)

    if st.button("Otwórz centrum wiadomości", key="cli_open_messages"):
        st.session_state.cli_nav = "Wiadomości"
        st.rerun()




def render_client_schedule_widget(cli: Client) -> None:
    """Mini-widżet harmonogramu (panel klienta): najbliższe zakończenia aktywnych aukcji."""
    st.subheader("Harmonogram aukcji")

    df = fetch_auction_schedule(owner_id=None, only_active=True)
    if df.empty:
        st.caption("Brak aktywnych aukcji.")
        return

    view = df[["auction_id", "horse_name", "end_date", "dni_do_zakonczenia", "current_price"]].copy()
    view = view.rename(
        columns={
            "auction_id": "ID",
            "horse_name": "Koń",
            "end_date": "Koniec",
            "dni_do_zakonczenia": "Dni do końca",
            "current_price": "Aktualna cena",
        }
    )
    st.dataframe(view, use_container_width=True, hide_index=True)

    if st.button("Przejdź do pełnego harmonogramu", key="cli_open_schedule"):
        st.session_state.cli_nav = "Harmonogram"
        st.rerun()




def render_client_messages(cli: Client) -> None:
    """Pełny widok wiadomości klienta (rozmowa z kierownikiem)."""
    st.header("Wiadomości")
    show_flash()

    managers = dbm.get_users("role = 'manager'", ())
    if not managers:
        st.info("Brak kierownika w systemie.")
        return

    mgr_opts = {int(m["user_id"]): f"{m['name']} {m['surname']} ({m['login']})" for m in managers}
    default_id = st.session_state.cli_msg_manager_id or next(iter(mgr_opts.keys()))
    if default_id not in mgr_opts:
        default_id = next(iter(mgr_opts.keys()))

    target_id = st.selectbox(
        "Wybierz kierownika (rozmowa)",
        list(mgr_opts.keys()),
        index=list(mgr_opts.keys()).index(default_id),
        format_func=lambda x: mgr_opts[x],
        key="cli_messages_target",
    )
    st.session_state.cli_msg_manager_id = int(target_id)

    # Oznaczamy wiadomości od kierownika jako przeczytane.
    conn = dbm.get_connection()
    conn.execute(
        "UPDATE messages SET is_read = 1 WHERE receiver_id = ? AND sender_id = ?",
        (cli.user_id, int(target_id)),
    )
    conn.commit()
    conn.close()

    me_name = f"{cli.name} {cli.surname}"
    other_name = get_user_display_name(int(target_id))
    messages = fetch_messages(cli.user_id, int(target_id))

    st.subheader("Historia rozmowy")
    render_conversation(messages, me_id=cli.user_id, me_name=me_name, other_name=other_name)

    st.divider()
    with st.form("cli_send_message_form", clear_on_submit=True):
        content = st.text_area("Nowa wiadomość", height=130, placeholder="Napisz wiadomość do kierownika…")
        send = st.form_submit_button("Wyślij")

    if send:
        ok, msg = send_message(cli.user_id, int(target_id), content)
        if ok:
            set_flash("success", msg)
            st.rerun()
        else:
            st.error(msg)




def render_client_schedule(cli: Client) -> None:
    """Pełny widok harmonogramu dla klienta."""
    st.header("Harmonogram")
    show_flash()

    tabs = st.tabs(["Aukcje", "Inne wydarzenia (TODO)"])

    with tabs[0]:
        df = fetch_auction_schedule(owner_id=None, only_active=True)
        if df.empty:
            st.info("Brak aktywnych aukcji.")
        else:
            view = df[
                ["auction_id", "horse_name", "breed", "start_date", "end_date", "dni_do_zakonczenia", "current_price", "min_bid_increment", "lider"]
            ].copy()
            view = view.rename(
                columns={
                    "auction_id": "ID aukcji",
                    "horse_name": "Koń",
                    "breed": "Rasa",
                    "start_date": "Start",
                    "end_date": "Koniec",
                    "dni_do_zakonczenia": "Dni do końca",
                    "current_price": "Aktualna cena",
                    "min_bid_increment": "Min. przebicie",
                    "lider": "Lider",
                }
            )
            st.dataframe(view, use_container_width=True, hide_index=True)

    with tabs[1]:
        st.info(
            "TODO: dodać harmonogram innych wydarzeń (np. wyścigi, imprezy, treningi) "
            "oraz powiązać je z kontem klienta (bilety, zaproszenia, przypomnienia)."
        )
        demo = pd.DataFrame(
            [
                {"Data": "2026-03-10", "Wydarzenie": "Wyścigi", "Opis": "Przykładowy wpis (nie jest zapisywany)."},
                {"Data": "2026-03-14", "Wydarzenie": "Dzień otwarty", "Opis": "Przykładowy wpis (nie jest zapisywany)."},
            ]
        )
        st.dataframe(demo, use_container_width=True, hide_index=True)
        st.button("Kup bilet", disabled=True, key="cli_buy_ticket_todo")




def render_client(cli: Client) -> None:
    """Główna funkcja widoków klienta."""
    choice = cli_sidebar(cli)
    if choice == "Panel":
        render_client_panel(cli)
    elif choice == "Aukcje":
        render_client_auctions(cli)
    elif choice == "Wiadomości":
        render_client_messages(cli)
    elif choice == "Harmonogram":
        render_client_schedule(cli)
