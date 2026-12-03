"""Tokens de diseño: la única fuente de verdad para colores, espaciado, tipografía.

Nada en la UI debe definir colores o tamaños sueltos; todo consume estos
tokens. Un segundo conjunto de tokens define el tema oscuro, intercambiable
en caliente.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ColorToken:
    """Un color del sistema."""

    hex: str

    def q(self):  # pragma: no cover - import Qt en UI
        """Convierte a QColor cuando se importa en la UI."""
        from PySide6.QtGui import QColor

        return QColor(self.hex)


@dataclass(frozen=True)
class Colors:
    """Paleta de colores del tema claro."""

    background: ColorToken = ColorToken("#F6F7F9")
    surface: ColorToken = ColorToken("#FFFFFF")
    surface_alt: ColorToken = ColorToken("#FAFBFC")
    border: ColorToken = ColorToken("#E5E7EB")
    border_strong: ColorToken = ColorToken("#D1D5DB")
    text: ColorToken = ColorToken("#111827")
    text_secondary: ColorToken = ColorToken("#6B7280")
    text_muted: ColorToken = ColorToken("#9CA3AF")
    text_inverse: ColorToken = ColorToken("#FFFFFF")

    accent: ColorToken = ColorToken("#2563EB")
    accent_hover: ColorToken = ColorToken("#1D4ED8")
    accent_pressed: ColorToken = ColorToken("#1E40AF")
    accent_soft: ColorToken = ColorToken("#DBEAFE")

    success: ColorToken = ColorToken("#16A34A")
    success_soft: ColorToken = ColorToken("#DCFCE7")
    warning: ColorToken = ColorToken("#D97706")
    warning_soft: ColorToken = ColorToken("#FEF3C7")
    error: ColorToken = ColorToken("#DC2626")
    error_soft: ColorToken = ColorToken("#FEE2E2")


@dataclass(frozen=True)
class Spacing:
    """Escala de espaciado de 4 px."""

    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24
    xxl: int = 32


@dataclass(frozen=True)
class Radius:
    """Radios de esquina."""

    sm: int = 8
    md: int = 12
    pill: int = 999


@dataclass(frozen=True)
class Shadow:
    """Sombra suave de dos capas (offset, blur, alpha)."""

    sm: tuple = (0, 2, 8)
    md: tuple = (0, 4, 12)
    lg: tuple = (0, 8, 24)


@dataclass(frozen=True)
class TypeScale:
    """Escala tipográfica en px: 12, 13, 14, 16, 20, 28."""

    xs: int = 12
    sm: int = 13
    base: int = 14
    md: int = 16
    lg: int = 20
    xl: int = 28


@dataclass(frozen=True)
class Fonts:
    """Tipografía: Inter con respaldo Segoe UI, solo pesos 400 y 500."""

    family: str = "Inter, Segoe UI, sans-serif"
    regular: int = 400
    medium: int = 500
    tabular: bool = True  # cifras tabulares en precios


@dataclass(frozen=True)
class Motion:
    """Animaciones cortas y sobrias (duración ms y curva ease-out)."""

    fast_ms: int = 120
    base_ms: int = 160
    slow_ms: int = 200
    curve: str = "OutCubic"


@dataclass(frozen=True)
class DesignTokens:
    """Conjunto completo de tokens para un tema."""

    colors: Colors = field(default_factory=Colors)
    spacing: Spacing = field(default_factory=Spacing)
    radius: Radius = field(default_factory=Radius)
    shadow: Shadow = field(default_factory=Shadow)
    type: TypeScale = field(default_factory=TypeScale)
    fonts: Fonts = field(default_factory=Fonts)
    motion: Motion = field(default_factory=Motion)


#: Tema claro (principal).
LIGHT_TOKENS = DesignTokens()

#: Tema oscuro (segundo juego de tokens).
DARK_COLORS = Colors(
    background=ColorToken("#0F172A"),
    surface=ColorToken("#1E293B"),
    surface_alt=ColorToken("#243044"),
    border=ColorToken("#334155"),
    border_strong=ColorToken("#475569"),
    text=ColorToken("#F1F5F9"),
    text_secondary=ColorToken("#94A3B8"),
    text_muted=ColorToken("#64748B"),
    text_inverse=ColorToken("#0F172A"),
    accent=ColorToken("#3B82F6"),
    accent_hover=ColorToken("#60A5FA"),
    accent_pressed=ColorToken("#2563EB"),
    accent_soft=ColorToken("#1E3A5F"),
    success=ColorToken("#22C55E"),
    success_soft=ColorToken("#14532D"),
    warning=ColorToken("#F59E0B"),
    warning_soft=ColorToken("#78350F"),
    error=ColorToken("#EF4444"),
    error_soft=ColorToken("#7F1D1D"),
)

DARK_TOKENS = DesignTokens(colors=DARK_COLORS)
