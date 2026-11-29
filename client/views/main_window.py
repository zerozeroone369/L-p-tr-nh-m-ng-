"""Main Application Window: 7-Section Sidebar, Topbar Notification Bell, History Modal, and Realtime Toast."""

from typing import Any, Callable

import customtkinter as ctk

from controllers import feed_admin_client_ctrl as ctrl
from controllers.socket_client import socket_client
from models.session_state import session_state
from views.admin_view import AdminView
from views.doc_qa_view import DocQaView
from views.feed_view import FeedView
from views.group_campus_view import GroupCampusView
from views.post_view import PostView
from views.profile_view import ProfileView
from views.ui_theme import (
    CARD_BG,
    CARD_BORDER,
    EMERALD,
    PRIMARY,
    ROSE,
    SIDEBAR_BG,
    SIDEBAR_HOVER,
    SURFACE_BG,
    TEXT_MUTED,
    TEXT_PRIMARY,
    format_iso_dt,
    show_error,
)


class MainWindow(ctk.CTkFrame):
    """Main desktop shell connecting Sidebar navigation, content frames, and Socket.IO alerts."""

    def __init__(
        self,
        master: Any,
        user: dict[str, Any],
        on_logout: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=SURFACE_BG)
        self.user = user
        self.on_logout = on_logout
        self.unread_count = 0
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._views: dict[str, ctk.CTkFrame] = {}

        self._build_layout()
        self._load_initial_unread_count()
        self._select_section("feed")

        socket_client.start(
            ui_root=self,
            on_notification=self._on_realtime_notification,
            on_status_change=self._on_socket_status,
        )

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- LEFT SIDEBAR ---
        sidebar = ctk.CTkFrame(self, width=220, fg_color=SIDEBAR_BG, corner_radius=0)
        sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(
            sidebar,
            text="StudentLife",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#FFFFFF",
        ).pack(padx=18, pady=(20, 2), anchor="w")

        ctk.CTkLabel(
            sidebar,
            text=f"{self.user.get('full_name', '')} ({self.user.get('role', 'Student')})",
            font=ctk.CTkFont(size=12),
            text_color="#9CA3AF",
            wraplength=185,
            justify="left",
        ).pack(padx=18, pady=(0, 16), anchor="w")

        nav_items = [
            ("feed", "🏠  Bảng tin"),
            ("community", "💬  Cộng đồng"),
            ("documents", "📚  Tài liệu"),
            ("qa", "❓  Hỏi đáp"),
            ("groups", "👥  Nhóm học"),
            ("campus", "🎓  Campus"),
            ("profile", "👤  Hồ sơ cá nhân"),
        ]
        if self.user.get("role") == "Admin":
            nav_items.append(("admin", "🛡️  Quản trị"))

        for key, label in nav_items:
            btn = ctk.CTkButton(
                sidebar,
                text=label,
                anchor="w",
                height=40,
                corner_radius=8,
                fg_color="transparent",
                hover_color=SIDEBAR_HOVER,
                text_color="#E5E7EB",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda k=key: self._select_section(k),
            )
            btn.pack(fill="x", padx=12, pady=3)
            self._nav_buttons[key] = btn

        ctk.CTkButton(
            sidebar,
            text="🚪  Đăng xuất",
            anchor="w",
            height=38,
            fg_color="#7F1D1D",
            hover_color=ROSE,
            text_color="#FFFFFF",
            command=self._handle_logout,
        ).pack(side="bottom", fill="x", padx=12, pady=16)

        # --- TOPBAR ---
        topbar = ctk.CTkFrame(
            self,
            height=58,
            fg_color=CARD_BG,
            corner_radius=0,
            border_width=1,
            border_color=CARD_BORDER,
        )
        topbar.grid(row=0, column=1, sticky="ew")
        topbar.grid_propagate(False)

        self.section_title_lbl = ctk.CTkLabel(
            topbar,
            text="Bảng tin thông minh",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=TEXT_PRIMARY,
        )
        self.section_title_lbl.pack(side="left", padx=20)

        self.bell_btn = ctk.CTkButton(
            topbar,
            text="🔔 Thông báo (0)",
            width=145,
            height=34,
            fg_color="#EEF2FF",
            text_color=PRIMARY,
            hover_color="#E0E7FF",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._open_notifications_dialog,
        )
        self.bell_btn.pack(side="right", padx=(8, 18))

        self.socket_status_lbl = ctk.CTkLabel(
            topbar,
            text="● Realtime: Đang kết nối...",
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
        )
        self.socket_status_lbl.pack(side="right", padx=10)

        # --- CONTENT CONTAINER ---
        self.content_area = ctk.CTkFrame(self, fg_color=SURFACE_BG, corner_radius=0)
        self.content_area.grid(row=1, column=1, sticky="nsew")
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)

    def _get_or_create_view(self, view_key: str) -> ctk.CTkFrame:
        if view_key in self._views:
            return self._views[view_key]

        if view_key == "feed":
            view = FeedView(self.content_area)
        elif view_key == "community":
            view = PostView(self.content_area)
        elif view_key == "doc_qa":
            view = DocQaView(self.content_area)
        elif view_key == "group_campus":
            view = GroupCampusView(self.content_area)
        elif view_key == "profile":
            view = ProfileView(
                self.content_area,
                on_profile_updated=self._on_profile_updated,
            )
        elif view_key == "admin":
            view = AdminView(self.content_area)
        else:
            view = FeedView(self.content_area)

        self._views[view_key] = view
        return view

    def _select_section(self, key: str) -> None:
        titles = {
            "feed": "Bảng tin thông minh",
            "community": "Cộng đồng sinh viên",
            "documents": "Kho Tài liệu học tập",
            "qa": "Hỏi đáp học thuật",
            "groups": "Nhóm học tập",
            "campus": "Tin tức & Sự kiện Campus",
            "profile": "Hồ sơ cá nhân",
            "admin": "Quản trị hệ thống",
        }
        self.section_title_lbl.configure(text=titles.get(key, "StudentLife"))

        for btn_key, btn in self._nav_buttons.items():
            btn.configure(fg_color=PRIMARY if btn_key == key else "transparent")

        for v in self._views.values():
            v.grid_forget()

        if key in ("documents", "qa"):
            view = self._get_or_create_view("doc_qa")
            view.select_tab("Kho Tài liệu" if key == "documents" else "Hỏi đáp học thuật")
        elif key in ("groups", "campus"):
            view = self._get_or_create_view("group_campus")
            view.select_tab("Nhóm học" if key == "groups" else "Tin tức Campus")
        else:
            view = self._get_or_create_view(key)

        view.grid(row=0, column=0, sticky="nsew")
        if hasattr(view, "refresh_data"):
            view.refresh_data()

    def _on_profile_updated(self, updated_user: dict[str, Any]) -> None:
        self.user = updated_user

    def _on_socket_status(self, connected: bool) -> None:
        if connected:
            self.socket_status_lbl.configure(
                text="● Realtime: Đã kết nối", text_color=EMERALD
            )
        else:
            self.socket_status_lbl.configure(
                text="● Realtime: Mất kết nối", text_color=TEXT_MUTED
            )

    def _update_bell_badge(self) -> None:
        self.bell_btn.configure(text=f"🔔 Thông báo ({self.unread_count})")

    def _load_initial_unread_count(self) -> None:
        ok, data = ctrl.get_notifications(page=1, limit=1)
        if ok and isinstance(data, dict):
            self.unread_count = int(data.get("unread_count", 0))
            self._update_bell_badge()

    def _on_realtime_notification(self, payload: dict[str, Any]) -> None:
        self.unread_count += 1
        self._update_bell_badge()
        self._show_toast_popup(payload.get("content", "Bạn có thông báo mới!"))

    def _show_toast_popup(self, message: str) -> None:
        """Display a non-blocking floating toast at bottom-right for 4 seconds."""
        try:
            toast = ctk.CTkToplevel(self)
            toast.overrideredirect(True)
            toast.attributes("-topmost", True)

            root_win = self.winfo_toplevel()
            x = root_win.winfo_rootx() + root_win.winfo_width() - 350
            y = root_win.winfo_rooty() + root_win.winfo_height() - 125
            toast.geometry(f"330x95+{max(20, x)}+{max(20, y)}")

            box = ctk.CTkFrame(
                toast,
                fg_color="#1E1B4B",
                corner_radius=12,
                border_width=2,
                border_color=PRIMARY,
            )
            box.pack(fill="both", expand=True)

            ctk.CTkLabel(
                box,
                text="🔔 Thông báo mới",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#A5B4FC",
                anchor="w",
            ).pack(fill="x", padx=12, pady=(10, 2))

            ctk.CTkLabel(
                box,
                text=message,
                font=ctk.CTkFont(size=12),
                text_color="#FFFFFF",
                wraplength=300,
                justify="left",
                anchor="w",
            ).pack(fill="x", padx=12, pady=(0, 10))

            toast.after(4000, toast.destroy)
        except Exception:
            pass

    def _open_notifications_dialog(self) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title("Lịch sử Thông báo")
        dlg.geometry("500x460")
        dlg.grab_set()

        top = ctk.CTkFrame(dlg, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(
            top, text="Thông báo của bạn", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(side="left")

        scroll = ctk.CTkScrollableFrame(dlg)
        scroll.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        def load_list() -> None:
            for ch in scroll.winfo_children():
                ch.destroy()
            ok, data = ctrl.get_notifications(page=1, limit=30)
            if not ok:
                show_error("Lỗi", data)
                return

            self.unread_count = int(data.get("unread_count", 0))
            self._update_bell_badge()

            items = data.get("items", [])
            if not items:
                ctk.CTkLabel(
                    scroll, text="Bạn chưa có thông báo nào.", text_color=TEXT_MUTED
                ).pack(pady=30)
                return

            for n in items:
                is_read = n.get("is_read", False)
                row = ctk.CTkFrame(
                    scroll,
                    fg_color="#FFFFFF" if is_read else "#EEF2FF",
                    corner_radius=8,
                    border_width=1,
                    border_color=CARD_BORDER,
                )
                row.pack(fill="x", pady=4)

                ctk.CTkLabel(
                    row,
                    text=f"{n.get('content', '')}\n{format_iso_dt(n.get('created_at'))}",
                    anchor="w",
                    justify="left",
                    wraplength=340,
                    font=ctk.CTkFont(weight="normal" if is_read else "bold"),
                ).pack(side="left", padx=10, pady=8)

                if not is_read:
                    ctk.CTkButton(
                        row,
                        text="Đã đọc",
                        width=70,
                        height=28,
                        fg_color=PRIMARY,
                        command=lambda nid=n["notification_id"]: mark_one(nid),
                    ).pack(side="right", padx=10)

        def mark_one(nid: int) -> None:
            ok, _ = ctrl.mark_notification_read(nid)
            if ok:
                load_list()

        def mark_all() -> None:
            ok, _ = ctrl.mark_all_notifications_read()
            if ok:
                load_list()

        ctk.CTkButton(
            top, text="Đánh dấu tất cả đã đọc", fg_color=EMERALD, command=mark_all
        ).pack(side="right")

        load_list()

    def _handle_logout(self) -> None:
        socket_client.stop()
        session_state.clear_session()
        self.on_logout()

    def destroy(self) -> None:
        socket_client.stop()
        super().destroy()
