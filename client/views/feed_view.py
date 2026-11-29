"""M8 Smart Feed View with 4 Preference Checkboxes, Priority Badges, and Pagination."""

from typing import Any

import customtkinter as ctk

from controllers import feed_admin_client_ctrl as ctrl
from views.ui_theme import (
    BLUE,
    CARD_BG,
    CARD_BORDER,
    EMERALD,
    PRIMARY,
    PRIMARY_HOVER,
    SURFACE_BG,
    TEXT_MUTED,
    TEXT_PRIMARY,
    format_iso_dt,
    show_error,
    show_info,
)

BADGE_COLORS = {
    "Class": EMERALD,
    "Course": BLUE,
    "Major": "#7C3AED",
    "Faculty": "#D97706",
    "School": "#475569",
}


class FeedView(ctk.CTkFrame):
    """Smart aggregated newsfeed prioritized by Class -> Course -> Major -> Faculty -> School."""

    def __init__(self, master: Any) -> None:
        super().__init__(master, fg_color=SURFACE_BG)
        self.page = 1
        self.limit = 8
        self.total = 0

        self.var_study = ctk.BooleanVar(value=True)
        self.var_community = ctk.BooleanVar(value=True)
        self.var_activity = ctk.BooleanVar(value=True)
        self.var_opportunity = ctk.BooleanVar(value=True)

        self._build_ui()
        self.load_preferences_and_feed()

    def _build_ui(self) -> None:
        # Filter Bar
        filter_bar = ctk.CTkFrame(
            self, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=CARD_BORDER
        )
        filter_bar.pack(fill="x", padx=16, pady=(14, 10))

        ctk.CTkLabel(
            filter_bar,
            text="Bộ lọc Bảng tin thông minh:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=(14, 10), pady=12)

        for label, var in [
            ("Học tập", self.var_study),
            ("Cộng đồng", self.var_community),
            ("Hoạt động", self.var_activity),
            ("Cơ hội", self.var_opportunity),
        ]:
            ctk.CTkCheckBox(
                filter_bar,
                text=label,
                variable=var,
                command=self._on_filter_changed,
                width=90,
            ).pack(side="left", padx=6, pady=10)

        ctk.CTkButton(
            filter_bar,
            text="Làm mới",
            width=85,
            fg_color="#E2E8F0",
            text_color=TEXT_PRIMARY,
            hover_color="#CBD5E1",
            command=self.refresh_data,
        ).pack(side="right", padx=(6, 14), pady=10)

        ctk.CTkButton(
            filter_bar,
            text="Lưu tùy chọn",
            width=110,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            command=self._save_preferences,
        ).pack(side="right", padx=4, pady=10)

        # Feed Cards Scroll Area
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=12, pady=4)

        # Pagination Footer
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=16, pady=(6, 12))

        self.prev_btn = ctk.CTkButton(
            footer, text="← Trang trước", width=110, command=self._prev_page
        )
        self.prev_btn.pack(side="left")

        self.page_label = ctk.CTkLabel(
            footer,
            text="Trang 1",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=TEXT_PRIMARY,
        )
        self.page_label.pack(side="left", expand=True)

        self.next_btn = ctk.CTkButton(
            footer, text="Trang sau →", width=110, command=self._next_page
        )
        self.next_btn.pack(side="right")

    def load_preferences_and_feed(self) -> None:
        ok, pref = ctrl.get_feed_preferences()
        if ok and isinstance(pref, dict):
            self.var_study.set(bool(pref.get("show_study", True)))
            self.var_community.set(bool(pref.get("show_community", True)))
            self.var_activity.set(bool(pref.get("show_activity", True)))
            self.var_opportunity.set(bool(pref.get("show_opportunity", True)))
        self.refresh_data()

    def _on_filter_changed(self) -> None:
        self.page = 1
        self.refresh_data()

    def _save_preferences(self) -> None:
        ok, data = ctrl.update_feed_preferences(
            {
                "show_study": self.var_study.get(),
                "show_community": self.var_community.get(),
                "show_activity": self.var_activity.get(),
                "show_opportunity": self.var_opportunity.get(),
            }
        )
        if not ok:
            show_error("Lỗi lưu tùy chọn", data)
            return
        show_info("Thành công", "Đã lưu cấu hình Bảng tin thông minh.")
        self.refresh_data()

    def refresh_data(self) -> None:
        for child in self.scroll.winfo_children():
            child.destroy()

        ok, data = ctrl.get_feed(
            page=self.page,
            limit=self.limit,
            show_study=self.var_study.get(),
            show_community=self.var_community.get(),
            show_activity=self.var_activity.get(),
            show_opportunity=self.var_opportunity.get(),
        )
        if not ok:
            ctk.CTkLabel(self.scroll, text=f"Không tải được bảng tin: {data}").pack(pady=30)
            return

        items = data.get("items", [])
        self.total = data.get("total", 0)
        total_pages = max(1, (self.total + self.limit - 1) // self.limit)
        self.page_label.configure(text=f"Trang {self.page} / {total_pages} ({self.total} mục)")
        self.prev_btn.configure(state="normal" if self.page > 1 else "disabled")
        self.next_btn.configure(state="normal" if self.page < total_pages else "disabled")

        if not items:
            ctk.CTkLabel(
                self.scroll,
                text="Chưa có nội dung phù hợp với bộ lọc hiện tại.",
                font=ctk.CTkFont(size=14),
                text_color=TEXT_MUTED,
            ).pack(pady=40)
            return

        for item in items:
            self._render_card(item)

    def _render_card(self, item: dict[str, Any]) -> None:
        card = ctk.CTkFrame(
            self.scroll,
            fg_color=CARD_BG,
            corner_radius=12,
            border_width=1,
            border_color=CARD_BORDER,
        )
        card.pack(fill="x", padx=4, pady=6)

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=(12, 4))

        scope_level = item.get("scope_level", "School")
        badge_color = BADGE_COLORS.get(scope_level, "#475569")
        ctk.CTkLabel(
            top,
            text=item.get("scope_label", "[Cộng đồng]"),
            fg_color=badge_color,
            text_color="#FFFFFF",
            corner_radius=6,
            font=ctk.CTkFont(size=11, weight="bold"),
            padx=8,
            pady=2,
        ).pack(side="left")

        ctk.CTkLabel(
            top,
            text=f"  •  {item.get('author_name', '')}  •  {format_iso_dt(item.get('created_at'))}",
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
        ).pack(side="left")

        ctk.CTkLabel(
            card,
            text=item.get("title", ""),
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
            wraplength=760,
            justify="left",
        ).pack(fill="x", padx=14, pady=(2, 4))

        ctk.CTkLabel(
            card,
            text=item.get("content", ""),
            font=ctk.CTkFont(size=13),
            text_color=TEXT_PRIMARY,
            anchor="w",
            wraplength=760,
            justify="left",
        ).pack(fill="x", padx=14, pady=(0, 12))

    def _prev_page(self) -> None:
        if self.page > 1:
            self.page -= 1
            self.refresh_data()

    def _next_page(self) -> None:
        total_pages = max(1, (self.total + self.limit - 1) // self.limit)
        if self.page < total_pages:
            self.page += 1
            self.refresh_data()
