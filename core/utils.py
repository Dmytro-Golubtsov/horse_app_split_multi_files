"""core/utils.py

Narzędzia pomocnicze (formatowanie, bezpieczeństwo, HTML).
"""

from __future__ import annotations

import hashlib
import html


def hash_password(password: str) -> str:
    """Zwraca skrót SHA-256 dla hasła (do porównań i zapisu w DB)."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()



def pln(value: float) -> str:
    """Formatowanie kwoty w PLN."""
    try:
        return f"{float(value):,.2f} PLN".replace(",", " ")
    except Exception:
        return f"{value} PLN"


def to_safe_html(s: object) -> str:
    """Bezpieczne formatowanie tekstu do HTML (ucieka znaki specjalne)."""
    return html.escape(str(s), quote=True)
