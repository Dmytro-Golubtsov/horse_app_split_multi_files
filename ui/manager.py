"""ui/manager.py

Widoki i nawigacja dla roli: kierownik.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from typing import Optional

import pandas as pd
import streamlit as st

import database_manager as dbm

from core.models import Manager
from core.session import logout, set_flash, show_flash
from core.utils import pln
from ui.messages import fetch_messages, get_user_display_name, render_conversation, send_message

from ui.schedule import fetch_auction_schedule


def mgr_sidebar(mgr: Manager) -> str:
    """Sidebar kierownika: nawigacja + szybkie informacje."""
    st.sidebar.markdown(f"### {mgr.name} {mgr.surname}")
    st.sidebar.caption("Rola: Kierownik")
    st.sidebar.divider()

    # Mapowanie stron na „logiczne” sekcje UI.
    pages = ["Panel", "Lista koni", "Rejestracja konia", "Nowa aukcja", "Aktywne aukcje", "Wiadomości", "Harmonogram"]
    # Wartość domyślna (np. po zalogowaniu lub po rerun).
    if st.session_state.mgr_nav not in pages:
        st.session_state.mgr_nav = "Panel"

    choice = st.sidebar.radio("Nawigacja", pages, index=pages.index(st.session_state.mgr_nav))
    st.session_state.mgr_nav = choice

    st.sidebar.divider()
    if st.sidebar.button("Wyloguj", key="mgr_logout"):
        logout()

    return choice




def mgr_stats(mgr: Manager) -> Tuple[int, int, int]:
    """Podstawowe statystyki do panelu kierownika."""
    conn = dbm.get_connection()
    total_horses = conn.execute("SELECT COUNT(*) FROM horses WHERE owner_id = ?", (mgr.user_id,)).fetchone()[0]
    in_auction = conn.execute("SELECT COUNT(*) FROM horses WHERE owner_id = ? AND is_in_auction = 1", (mgr.user_id,)).fetchone()[0]
    active_auctions = conn.execute(
        """
        SELECT COUNT(*)
        FROM auctions a JOIN horses h ON a.horse_id = h.horse_id
        WHERE h.owner_id = ? AND a.is_active = 1
        """,
        (mgr.user_id,),
    ).fetchone()[0]
    conn.close()
    return int(total_horses), int(in_auction), int(active_auctions)




def render_manager_panel(mgr: Manager) -> None:
    """Panel główny kierownika.

    W tym widoku pokazujemy:
    - metryki (szybki stan systemu),
    - „kafelki” modułów (jak w pierwotnej wersji UI),
      w tym kilka przycisków celowo zablokowanych (disabled=True) jako miejsca na funkcje „wkrótce”.
    """
    st.header("Panel kierownika")
    show_flash()

    # --- Metryki systemowe ---
    total_horses, in_auction, active_auctions = mgr_stats(mgr)
    c1, c2, c3 = st.columns(3)
    c1.metric("Konie w bazie", total_horses)
    c2.metric("Konie w aukcjach", in_auction)
    c3.metric("Aktywne aukcje", active_auctions)

    st.divider()

    # --- Kafelki nawigacyjne (stary układ „panelu”) ---
    # Zamiast „hacków” typu różne spacje w etykiecie, używamy stabilnych key=...
    row1 = st.columns(3, gap="large")
    with row1[0]:
        st.info("**Zarządzanie końmi**")
        st.write("Rejestracja, lista oraz podgląd danych koni.")
        if st.button("Wejdź", key="mgr_tile_horses"):
            st.session_state.mgr_nav = "Lista koni"
            st.rerun()

    with row1[1]:
        st.info("**Zarządzanie wydarzeniami**")
        st.write("Aukcje (tworzenie i przegląd aktywnych aukcji).")
        if st.button("Wejdź", key="mgr_tile_events"):
            st.session_state.mgr_nav = "Harmonogram"
            st.rerun()

    with row1[2]:
        st.warning("**Zarządzanie placówką**")
        st.caption("Stan boksów, infrastruktury oraz zasobów. (Wkrótce)")
        st.button("Wejdź", key="mgr_tile_facility", disabled=True)

    st.markdown("---")

    row2 = st.columns(3, gap="large")
    with row2[0]:
        st.warning("**Zarządzanie pracownikami**")
        st.caption("Dane pracowników, grafiki oraz wypłaty. (Wkrótce)")
        st.button("Wejdź", key="mgr_tile_staff", disabled=True)

    with row2[1]:
        st.warning("**Raporty finansowe**")
        st.caption("Statystyki wydatków oraz przychodów. (Wkrótce)")
        st.button("Wejdź", key="mgr_tile_finance", disabled=True)

    with row2[2]:
        st.warning("**Moje dane**")
        st.caption("Profil i ustawienia konta. (Wkrótce)")
        st.button("Wejdź", key="mgr_tile_profile", disabled=True)

    st.divider()

    # --- Szybkie akcje (zostawiamy, bo są wygodne) ---
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.subheader("Szybkie akcje")
        if st.button("Dodaj nowego konia", key="mgr_quick_add_horse"):
            st.session_state.mgr_nav = "Rejestracja konia"
            st.rerun()
        if st.button("Utwórz nową aukcję", key="mgr_quick_new_auction"):
            st.session_state.mgr_nav = "Nowa aukcja"
            st.rerun()
        if st.button("Przejrzyj aktywne aukcje", key="mgr_quick_active_auctions"):
            st.session_state.mgr_nav = "Aktywne aukcje"
            st.rerun()

    with right:
        st.subheader("Stan systemu")
        st.write("Baza danych: SQLite")
        st.write(f"Data/czas: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


    st.divider()
    cA, cB = st.columns(2, gap="large")
    with cA:
        render_manager_messages_widget(mgr)
    with cB:
        render_manager_schedule_widget(mgr)




def render_manager_horses_list(mgr: Manager) -> None:
    """Widok: lista koni + szczegóły (w układzie 2-kolumnowym)."""
    st.header("Konie")
    show_flash()

    horses = mgr.get_all_horses()
    if not horses:
        st.info("Brak koni w bazie.")
        return

    df = pd.DataFrame(
        [
            {
                "ID": h.horse_id,
                "Imię": h.name,
                "Rasa": h.breed,
                "Płeć": h.sex,
                "Maść": h.color,
                "Waga (kg)": h.weight,
                "Data ur.": h.birth_date,
                "W aukcji": "Tak" if h.is_in_auction else "Nie",
            }
            for h in horses
        ]
    )

    left, right = st.columns([2, 1], gap="large")

    with left:
        st.subheader("Lista")
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Wybór konia (prostą kontrolką) – stabilne i czytelne.
        options = {h.horse_id: f"{h.name} (ID {h.horse_id})" for h in horses}
        default_id = st.session_state.selected_horse_id or horses[0].horse_id
        if default_id not in options:
            default_id = horses[0].horse_id

        selected_id = st.selectbox(
            "Wybierz konia do podglądu",
            list(options.keys()),
            index=list(options.keys()).index(default_id),
            format_func=lambda x: options[x],
            key="mgr_horse_select",
        )
        st.session_state.selected_horse_id = selected_id

    with right:
        st.subheader("Szczegóły")
        horse = mgr.get_horse_details(int(st.session_state.selected_horse_id))
        if not horse:
            st.error("Nie udało się pobrać danych konia.")
            return

        st.write(f"**ID:** {horse.horse_id}")
        st.write(f"**Imię:** {horse.name}")
        st.write(f"**Rasa:** {horse.breed}")
        st.write(f"**Płeć:** {horse.sex}")
        st.write(f"**Maść:** {horse.color}")
        st.write(f"**Waga:** {horse.weight} kg")
        st.write(f"**Data urodzenia:** {horse.birth_date}")
        st.write(f"**Status aukcji:** {'Wystawiony' if horse.is_in_auction else 'Dostępny'}")

        st.divider()
        st.caption("Akcje")
        can_auction = not bool(horse.is_in_auction)
        if st.button("Wystaw na aukcję", disabled=not can_auction, key="mgr_horse_to_auction"):
            # Przechodzimy do kreatora aukcji, zostawiając zaznaczonego konia.
            st.session_state.mgr_nav = "Nowa aukcja"
            st.rerun()




def render_manager_register_horse(mgr: Manager) -> None:
    """Widok: rejestracja konia."""
    st.header("Rejestracja konia")
    show_flash()

    with st.form("reg_horse_form"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Imię")
            breed = st.text_input("Rasa")
            sex = st.selectbox("Płeć", ["Ogier", "Klacz", "Wałach"])
            color = st.text_input("Maść")
        with c2:
            weight = st.number_input("Waga (kg)", min_value=0.0, max_value=1000.0, step=1.0)
            b_date = st.date_input("Data urodzenia", value=date(2018, 1, 1))
            purchase_price = st.number_input("Cena zakupu (PLN)", min_value=0.0, step=100.0, help="Pole informacyjne (nie jest zapisywane w bazie).")

        submit = st.form_submit_button("Zapisz konia")

    if submit:
        if not name.strip() or not breed.strip():
            st.error("Uzupełnij co najmniej imię i rasę.")
            return

        ok, msg = mgr.register_new_horse(
            name=name.strip(),
            breed=breed.strip(),
            sex=sex,
            weight=float(weight),
            color=color.strip(),
            birth_date=str(b_date),
        )
        if ok:
            set_flash("success", msg)
            st.rerun()
        else:
            st.error(msg)




def render_manager_create_auction(mgr: Manager) -> None:
    """Widok: tworzenie nowej aukcji."""
    st.header("Nowa aukcja")
    show_flash()

    available = mgr.get_available_horses()
    if not available:
        st.info("Brak koni dostępnych do wystawienia na aukcję.")
        return

    # Jeśli użytkownik przyszedł z listy koni, próbujemy ustawić konia domyślnego.
    opts = {h.horse_id: f"{h.name} (Rasa: {h.breed}, ID: {h.horse_id})" for h in available}
    default_id = st.session_state.selected_horse_id if st.session_state.selected_horse_id in opts else available[0].horse_id

    selected_id = st.selectbox(
        "Wybierz konia",
        list(opts.keys()),
        index=list(opts.keys()).index(default_id),
        format_func=lambda x: opts[x],
        key="mgr_auction_horse_select",
    )

    with st.form("auction_create_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            d_start = st.date_input("Start", value=date.today())
        with c2:
            d_end = st.date_input("Koniec", value=date.today() + timedelta(days=7))
        with c3:
            st.caption("Warunki licytacji")
            min_p = st.number_input("Cena minimalna (PLN)", min_value=0.0, step=100.0, value=1000.0)
            min_inc = st.number_input("Minimalne przebicie (PLN)", min_value=0.0, step=50.0, value=100.0)

        submit = st.form_submit_button("Opublikuj aukcję")

    if submit:
        if d_end < d_start:
            st.error("Data zakończenia nie może być wcześniejsza niż data startu.")
            return

        ok, msg = mgr.create_auction(
            horse_id=int(selected_id),
            start_date=str(d_start),
            end_date=str(d_end),
            min_price=float(min_p),
            min_bid_increment=float(min_inc),
        )
        if ok:
            set_flash("success", msg)
            st.rerun()
        else:
            st.error(msg)




def render_manager_active_auctions(mgr: Manager) -> None:
    """Widok: zarządzanie aktywnymi aukcjami."""
    st.header("Aktywne aukcje")
    show_flash()

    auctions = mgr.get_active_auctions()
    if not auctions:
        st.info("Brak aktywnych aukcji.")
        return

    for a in auctions:
        title = f"{a.horse_name or 'Koń'} | Aktualna cena: {pln(a.current_price)} | Koniec: {a.end_date}"
        with st.expander(title, expanded=False):
            st.write(f"**ID aukcji:** {a.auction_id}")
            st.write(f"**Min. cena:** {pln(a.min_price)}")
            st.write(f"**Min. przebicie:** {pln(a.min_increment)}")
            st.write(f"**Lider (ID):** {a.winner_id if a.winner_id is not None else 'Brak ofert'}")

            # Potwierdzenia dla akcji „destrukcyjnych”, żeby UI było bezpieczniejsze.
            confirm = st.checkbox(
                "Potwierdzam wykonanie akcji na tej aukcji",
                key=f"mgr_confirm_{a.auction_id}",
            )

            c1, c2 = st.columns(2)
            with c1:
                if st.button(
                    "Zakończ aukcję",
                    key=f"mgr_end_{a.auction_id}",
                    disabled=not confirm,
                ):
                    ok, msg = mgr.end_auction_now(a.auction_id)
                    if ok:
                        set_flash("success", msg)
                        st.rerun()
                    else:
                        st.error(msg)

            with c2:
                if st.button(
                    "Anuluj aukcję (zwrot środków i odblokowanie konia)",
                    key=f"mgr_cancel_{a.auction_id}",
                    disabled=not confirm,
                ):
                    ok, msg = mgr.cancel_auction(a.auction_id)
                    if ok:
                        set_flash("warning", msg)
                        st.rerun()
                    else:
                        st.error(msg)





def render_manager_messages_widget(mgr: Manager) -> None:
    """Mini-widżet wiadomości na panelu kierownika (szybki podgląd + szybka odpowiedź)."""
    st.subheader("Wiadomości")

    # Pobieramy ostatnie kilka wiadomości do kierownika.
    conn = dbm.get_connection()
    rows = conn.execute(
        """
        SELECT m.created_at, m.content, m.sender_id,
               u.name || ' ' || u.surname AS sender_name
        FROM messages m
        JOIN users u ON u.user_id = m.sender_id
        WHERE m.receiver_id = ?
        ORDER BY m.created_at DESC
        LIMIT 5
        """,
        (mgr.user_id,),
    ).fetchall()
    conn.close()

    if not rows:
        st.caption("Brak wiadomości od klientów.")
    else:
        for r in rows:
            st.write(f"- {r['created_at']} • **{r['sender_name']}**: {r['content'][:80]}")

    st.markdown("")

    # Szybka odpowiedź (bez konieczności wchodzenia do pełnego widoku).
    clients = dbm.get_users("role = 'client'", ())
    if clients:
        client_opts = {int(c["user_id"]): f"{c['name']} {c['surname']} ({c['login']})" for c in clients}
        default_id = st.session_state.mgr_msg_client_id or next(iter(client_opts.keys()))
        if default_id not in client_opts:
            default_id = next(iter(client_opts.keys()))

        target_id = st.selectbox(
            "Adresat (klient)",
            list(client_opts.keys()),
            index=list(client_opts.keys()).index(default_id),
            format_func=lambda x: client_opts[x],
            key="mgr_widget_target_client",
        )
        st.session_state.mgr_msg_client_id = int(target_id)

        with st.form("mgr_quick_reply_form", clear_on_submit=True):
            content = st.text_area("Treść", height=90, placeholder="Napisz krótką wiadomość…")
            send = st.form_submit_button("Wyślij")

        if send:
            ok, msg = send_message(mgr.user_id, int(target_id), content)
            if ok:
                set_flash("success", msg)
                st.rerun()
            else:
                st.error(msg)

    if st.button("Otwórz centrum wiadomości", key="mgr_open_messages"):
        st.session_state.mgr_nav = "Wiadomości"
        st.rerun()




def render_manager_schedule_widget(mgr: Manager) -> None:
    """Mini-widżet harmonogramu na panelu kierownika (najbliższe zakończenia)."""
    st.subheader("Harmonogram aukcji")

    df = fetch_auction_schedule(owner_id=mgr.user_id, only_active=True)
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

    # Proste ostrzeżenie, jeśli coś kończy się bardzo szybko.
    soon = df[df["dni_do_zakonczenia"].notna() & (df["dni_do_zakonczenia"] <= 2)]
    if not soon.empty:
        st.warning("Uwaga: część aukcji kończy się w ciągu najbliższych 48 godzin.")

    if st.button("Przejdź do pełnego harmonogramu", key="mgr_open_schedule"):
        st.session_state.mgr_nav = "Harmonogram"
        st.rerun()




def render_manager_messages(mgr: Manager) -> None:
    """Pełny widok wiadomości dla kierownika (wybór rozmówcy + historia + odpowiedź)."""
    st.header("Wiadomości")
    show_flash()

    # Lista klientów (dla uproszczenia: wszyscy klienci w systemie).
    clients = dbm.get_users("role = 'client'", ())
    if not clients:
        st.info("Brak klientów w bazie.")
        return

    client_opts = {int(c["user_id"]): f"{c['name']} {c['surname']} ({c['login']})" for c in clients}
    default_id = st.session_state.mgr_msg_client_id or next(iter(client_opts.keys()))
    if default_id not in client_opts:
        default_id = next(iter(client_opts.keys()))

    target_id = st.selectbox(
        "Wybierz klienta (rozmowa)",
        list(client_opts.keys()),
        index=list(client_opts.keys()).index(default_id),
        format_func=lambda x: client_opts[x],
        key="mgr_messages_target",
    )
    st.session_state.mgr_msg_client_id = int(target_id)

    # Oznaczamy wiadomości od tego klienta jako przeczytane.
    conn = dbm.get_connection()
    conn.execute(
        "UPDATE messages SET is_read = 1 WHERE receiver_id = ? AND sender_id = ?",
        (mgr.user_id, int(target_id)),
    )
    conn.commit()
    conn.close()

    me_name = f"{mgr.name} {mgr.surname}"
    other_name = get_user_display_name(int(target_id))
    messages = fetch_messages(mgr.user_id, int(target_id))

    st.subheader("Historia rozmowy")
    render_conversation(messages, me_id=mgr.user_id, me_name=me_name, other_name=other_name)

    st.divider()
    with st.form("mgr_send_message_form", clear_on_submit=True):
        content = st.text_area("Nowa wiadomość", height=130, placeholder="Napisz wiadomość do klienta…")
        send = st.form_submit_button("Wyślij")

    if send:
        ok, msg = send_message(mgr.user_id, int(target_id), content)
        if ok:
            set_flash("success", msg)
            st.rerun()
        else:
            st.error(msg)




def render_manager_schedule(mgr: Manager) -> None:
    """Pełny widok harmonogramu dla kierownika."""
    st.header("Harmonogram")
    show_flash()

    tabs = st.tabs(["Aukcje", "Inne wydarzenia (TODO)"])

    with tabs[0]:
        only_active = st.checkbox("Pokaż tylko aktywne aukcje", value=True, disabled=True, key="mgr_sched_only_active")
        df = fetch_auction_schedule(owner_id=mgr.user_id, only_active=bool(only_active))

        if df.empty:
            st.info("Brak aukcji do wyświetlenia.")
        else:
            view = df[
                ["auction_id", "horse_name", "breed", "start_date", "end_date", "status", "dni_do_zakonczenia", "current_price", "min_bid_increment", "lider"]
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
                    "status": "Status",
                }
            )
            st.dataframe(view, use_container_width=True, hide_index=True)

            soon = df[df["dni_do_zakonczenia"].notna() & (df["dni_do_zakonczenia"] <= 2) & (df["status"] == "Aktywna")]
            if not soon.empty:
                st.warning("Część aktywnych aukcji kończy się w ciągu najbliższych 48 godzin.")

    with tabs[1]:
        st.info(
            "TODO: dodać harmonogram innych wydarzeń (np. treningi, wyścigi, wizyty weterynarza) "
            "oraz powiązać je z końmi i personelem."
        )
        demo = pd.DataFrame(
            [
                {"Data": "2026-03-01", "Wydarzenie": "Trening", "Opis": "Przykładowy wpis (nie jest zapisywany)."},
                {"Data": "2026-03-05", "Wydarzenie": "Wizyta weterynarza", "Opis": "Przykładowy wpis (nie jest zapisywany)."},
            ]
        )
        st.dataframe(demo, use_container_width=True, hide_index=True)
        st.button("Dodaj wydarzenie", disabled=True, key="mgr_add_other_event_todo")




def render_manager(mgr: Manager) -> None:
    """Główna funkcja widoków kierownika."""
    choice = mgr_sidebar(mgr)

    if choice == "Panel":
        render_manager_panel(mgr)
    elif choice == "Lista koni":
        render_manager_horses_list(mgr)
    elif choice == "Rejestracja konia":
        render_manager_register_horse(mgr)
    elif choice == "Nowa aukcja":
        render_manager_create_auction(mgr)
    elif choice == "Aktywne aukcje":
        render_manager_active_auctions(mgr)
    elif choice == "Wiadomości":
        render_manager_messages(mgr)
    elif choice == "Harmonogram":
        render_manager_schedule(mgr)


# --------------------------- WIDOKI KLIENTA -----------------------------------


