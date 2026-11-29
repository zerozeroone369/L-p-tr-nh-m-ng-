"""Shared CustomTkinter UI Theme, Palette, Dialogs, and Date Formatters."""

from datetime import datetime
from tkinter import messagebox
from typing import Any

# Indigo / Slate / Semantic color palette
PRIMARY = "#4F46E5"
PRIMARY_HOVER = "#4338CA"
SECONDARY = "#0F172A"
SIDEBAR_BG = "#111827"
SIDEBAR_HOVER = "#1F2937"
SURFACE_BG = "#F8FAFC"
CARD_BG = "#FFFFFF"
CARD_BORDER = "#E2E8F0"
TEXT_PRIMARY = "#0F172A"
TEXT_MUTED = "#64748B"

EMERALD = "#10B981"
EMERALD_HOVER = "#059669"
AMBER = "#F59E0B"
ROSE = "#EF4444"
ROSE_HOVER = "#DC2626"
BLUE = "#2563EB"


def format_iso_dt(iso_str: str | None) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return iso_str[:16]


def show_error(title: str, message: Any) -> None:
    messagebox.showerror(title, str(message))


def show_info(title: str, message: Any) -> None:
    messagebox.showinfo(title, str(message))


def ask_confirm(title: str, message: str) -> bool:
    return messagebox.askyesno(title, message)
