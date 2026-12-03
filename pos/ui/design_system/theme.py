"""Tema: genera el stylesheet QSS a partir de los tokens."""

from __future__ import annotations

from .tokens import DARK_TOKENS, LIGHT_TOKENS, DesignTokens


def build_stylesheet(tokens: DesignTokens) -> str:
    """Construye el QSS completo a partir de un conjunto de tokens.

    Args:
        tokens: Conjunto de tokens (claro o oscuro).

    Retorna:
        Texto QSS listo para ``QApplication.setStyleSheet``.
    """
    c = tokens.colors
    s = tokens.spacing
    r = tokens.radius
    t = tokens.type
    f = tokens.fonts

    def radius(value: int) -> str:
        return f"{value}px"

    family = f.family
    base_font = f"font-family: {family}; font-size: {t.base}px; font-weight: {f.regular};"
    medium_font = f"font-family: {family}; font-size: {t.base}px; font-weight: {f.medium};"
    tabular = "font-feature-settings: 'tnum';" if f.tabular else ""

    return f"""
    * {{ outline: none; }}
    QWidget {{
        background: {c.background.hex};
        color: {c.text.hex};
        {base_font}
    }}

    /* ---------- Superficies y tarjetas ---------- */
    QFrame#Surface, QFrame#Card, QFrame#Panel {{
        background: {c.surface.hex};
        border: 1px solid {c.border.hex};
        border-radius: {radius(r.md)};
    }}
    QFrame#SurfaceAlt {{
        background: {c.surface_alt.hex};
        border: 1px solid {c.border.hex};
        border-radius: {radius(r.sm)};
    }}

    /* ---------- Tipografía ---------- */
    QLabel#Title {{ font-size: {t.xl}px; font-weight: {f.medium}; color: {c.text.hex}; }}
    QLabel#Heading {{ font-size: {t.lg}px; font-weight: {f.medium}; color: {c.text.hex}; }}
    QLabel#Body {{ font-size: {t.base}px; color: {c.text.hex}; }}
    QLabel#Subtitle {{ font-size: {t.sm}px; color: {c.text_secondary.hex}; }}
    QLabel#Muted {{ font-size: {t.xs}px; color: {c.text_muted.hex}; }}
    QLabel#Total {{ font-size: {t.lg}px; font-weight: {f.medium}; color: {c.accent.hex}; {tabular} }}
    QLabel#Price {{ font-size: {t.md}px; font-weight: {f.medium}; {tabular} }}

    /* ---------- Botones ---------- */
    QPushButton {{
        background: {c.surface.hex};
        color: {c.text.hex};
        border: 1px solid {c.border_strong.hex};
        border-radius: {radius(r.sm)};
        padding: {s.md}px {s.lg}px;
        {medium_font}
        min-height: 20px;
    }}
    QPushButton:hover {{
        background: {c.surface_alt.hex};
        border-color: {c.accent.hex};
    }}
    QPushButton:pressed {{
        background: {c.accent_soft.hex};
    }}
    QPushButton:disabled {{
        color: {c.text_muted.hex};
        border-color: {c.border.hex};
        background: {c.surface_alt.hex};
    }}
    QPushButton#Primary {{
        background: {c.accent.hex};
        color: {c.text_inverse.hex};
        border: none;
        border-radius: {radius(r.sm)};
        padding: {s.lg}px {s.xl}px;
        {medium_font}
    }}
    QPushButton#Primary:hover {{ background: {c.accent_hover.hex}; }}
    QPushButton#Primary:pressed {{ background: {c.accent_pressed.hex}; }}
    QPushButton#Primary:disabled {{
        background: {c.border_strong.hex};
        color: {c.text_muted.hex};
    }}
    QPushButton#Ghost {{
        background: transparent;
        border: none;
        color: {c.text_secondary.hex};
    }}
    QPushButton#Ghost:hover {{ background: {c.surface_alt.hex}; color: {c.text.hex}; }}
    QPushButton#Danger {{
        background: {c.error.hex};
        color: {c.text_inverse.hex};
        border: none;
        border-radius: {radius(r.sm)};
        padding: {s.md}px {s.lg}px;
    }}

    /* ---------- Entradas ---------- */
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        background: {c.surface.hex};
        color: {c.text.hex};
        border: 1px solid {c.border_strong.hex};
        border-radius: {radius(r.sm)};
        padding: {s.sm}px {s.md}px;
        {base_font}
        min-height: 20px;
        selection-background-color: {c.accent.hex};
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
        border: 1px solid {c.accent.hex};
    }}
    QComboBox::drop-down {{ border: none; width: 28px; }}
    QComboBox QAbstractItemView {{
        background: {c.surface.hex};
        border: 1px solid {c.border.hex};
        selection-background-color: {c.accent_soft.hex};
        selection-color: {c.accent.hex};
        outline: none;
    }}

    /* ---------- Tablas ---------- */
    QTableWidget, QTableView {{
        background: {c.surface.hex};
        alternate-background-color: {c.surface_alt.hex};
        border: 1px solid {c.border.hex};
        border-radius: {radius(r.sm)};
        gridline-color: {c.border.hex};
        selection-background-color: {c.accent_soft.hex};
        selection-color: {c.text.hex};
        outline: none;
    }}
    QTableWidget::item, QTableView::item {{ padding: {s.sm}px; }}
    QHeaderView::section {{
        background: {c.surface_alt.hex};
        color: {c.text_secondary.hex};
        border: none;
        border-right: 1px solid {c.border.hex};
        border-bottom: 1px solid {c.border.hex};
        padding: {s.md}px;
        {medium_font}
    }}

    /* ---------- Barras de desplazamiento ---------- */
    QScrollBar:vertical {{
        background: transparent; width: 10px; margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {c.border_strong.hex}; border-radius: 5px; min-height: 32px;
    }}
    QScrollBar::handle:vertical:hover {{ background: {c.text_muted.hex}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QScrollBar:horizontal {{
        background: transparent; height: 10px; margin: 0;
    }}
    QScrollBar::handle:horizontal {{
        background: {c.border_strong.hex}; border-radius: 5px; min-width: 32px;
    }}
    QScrollBar::handle:horizontal:hover {{ background: {c.text_muted.hex}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; }}
    """


def light_stylesheet() -> str:
    """Stylesheet del tema claro."""
    return build_stylesheet(LIGHT_TOKENS)


def dark_stylesheet() -> str:
    """Stylesheet del tema oscuro."""
    return build_stylesheet(DARK_TOKENS)
