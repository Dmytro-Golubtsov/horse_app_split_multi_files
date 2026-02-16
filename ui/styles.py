"""ui/styles.py

Style globalne dla aplikacji Streamlit.
"""

from __future__ import annotations

import streamlit as st


def apply_global_styles() -> None:
    """Wstrzykuje CSS poprawiający spójność UI (kafelki, stopka, czat itp.)."""
    st.markdown(
        """
<style>
    /* wyrównanie nagłówków sekcji + margines na stopkę */
    .block-container { padding-top: 2rem; padding-bottom: 5rem; }

    /* przyciski na pełną szerokość wyglądają lepiej przy dashboardach */
    .stButton > button { width: 100%; }

    /* delikatne „karty” dla sekcji */
    div[data-testid="stVerticalBlockBorderWrapper"]{
        border-radius: 14px;
    }

    /* prosta stopka przyklejona do dołu strony */
    .app-footer{
        position: fixed;
        left: 0; right: 0; bottom: 0;
        padding: 0.55rem 1rem;
        background: rgba(0, 0, 0, 0.95);
        border-top: 1px solid rgba(49, 51, 63, 0.15);
        font-size: 0.85rem;
        z-index: 999;
    }
    .app-footer .muted { opacity: 0.70; }
    .app-footer a { text-decoration: none; }

    /* „dymki” wiadomości */
    .msg-wrap { display: flex; margin: 0.25rem 0; }
    .msg-me { justify-content: flex-end; }
    .msg-them { justify-content: flex-start; }
    .msg-bubble {
        max-width: 82%;
        padding: 0.55rem 0.75rem;
        border-radius: 14px;
        border: 1px solid rgba(49, 51, 63, 0.12);
        background: rgba(240, 242, 246, 0.70);
    }
    .msg-me .msg-bubble { background: rgba(200, 230, 201, 0.35); }
    .msg-meta { font-size: 0.72rem; opacity: 0.70; margin-top: 0.15rem; }

</style>
""",
        unsafe_allow_html=True,
    )
