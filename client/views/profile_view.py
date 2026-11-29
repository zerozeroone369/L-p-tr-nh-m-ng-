"""M1 User Profile & Change Password View."""

from typing import Any, Callable

import customtkinter as ctk

from controllers import feed_admin_client_ctrl as ctrl
from models.session_state import session_state
from views.ui_theme import (
    CARD_BG,
    CARD_BORDER,
    EMERALD,
    EMERALD_HOVER,
    PRIMARY,
    PRIMARY_HOVER,
    SURFACE_BG,
    TEXT_MUTED,
    TEXT_PRIMARY,
    show_error,
    show_info,
)


class ProfileView(ctk.CTkScrollableFrame):
    """View for viewing 5-level community profile, editing details, and changing password."""

    def __init__(
        self,
        master: Any,
        on_profile_updated: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        super().__init__(master, fg_color=SURFACE_BG)
        self.on_profile_updated = on_profile_updated
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        # Card 1: Thông tin cá nhân
        info_card = ctk.CTkFrame(
            self, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=CARD_BORDER
        )
        info_card.pack(fill="x", padx=16, pady=(16, 10))

        ctk.CTkLabel(
            info_card,
            text="Hồ sơ cá nhân & Cộng đồng đào tạo",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w", padx=18, pady=(16, 6))

        self.meta_label = ctk.CTkLabel(
            info_card,
            text="",
            font=ctk.CTkFont(size=13),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
        )
        self.meta_label.pack(fill="x", padx=18, pady=(0, 12))

        ctk.CTkLabel(
            info_card, text="Họ và tên", font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY
        ).pack(anchor="w", padx=18)
        self.name_entry = ctk.CTkEntry(info_card, height=36)
        self.name_entry.pack(fill="x", padx=18, pady=(4, 10))

        ctk.CTkLabel(
            info_card, text="Số điện thoại", font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY
        ).pack(anchor="w", padx=18)
        self.phone_entry = ctk.CTkEntry(info_card, height=36)
        self.phone_entry.pack(fill="x", padx=18, pady=(4, 10))

        ctk.CTkLabel(
            info_card, text="Giới thiệu bản thân (Bio)", font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY
        ).pack(anchor="w", padx=18)
        self.bio_text = ctk.CTkTextbox(info_card, height=80)
        self.bio_text.pack(fill="x", padx=18, pady=(4, 14))

        ctk.CTkButton(
            info_card,
            text="Lưu thông tin hồ sơ",
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            height=38,
            command=self._save_profile,
        ).pack(anchor="e", padx=18, pady=(0, 16))

        # Card 2: Đổi mật khẩu
        pwd_card = ctk.CTkFrame(
            self, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=CARD_BORDER
        )
        pwd_card.pack(fill="x", padx=16, pady=(6, 16))

        ctk.CTkLabel(
            pwd_card,
            text="Đổi mật khẩu bảo mật",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w", padx=18, pady=(14, 8))

        self.old_pwd_entry = ctk.CTkEntry(
            pwd_card, placeholder_text="Mật khẩu hiện tại", show="*", height=36
        )
        self.old_pwd_entry.pack(fill="x", padx=18, pady=4)
        self.new_pwd_entry = ctk.CTkEntry(
            pwd_card, placeholder_text="Mật khẩu mới (>= 6 ký tự)", show="*", height=36
        )
        self.new_pwd_entry.pack(fill="x", padx=18, pady=4)
        self.confirm_pwd_entry = ctk.CTkEntry(
            pwd_card, placeholder_text="Xác nhận mật khẩu mới", show="*", height=36
        )
        self.confirm_pwd_entry.pack(fill="x", padx=18, pady=4)

        ctk.CTkButton(
            pwd_card,
            text="Cập nhật mật khẩu",
            fg_color=EMERALD,
            hover_color=EMERALD_HOVER,
            height=38,
            command=self._change_password,
        ).pack(anchor="e", padx=18, pady=(10, 16))

    def refresh_data(self) -> None:
        ok, data = ctrl.get_me()
        user = data if ok and isinstance(data, dict) else (session_state.current_user or {})
        if ok:
            session_state.current_user = user
            session_state.communities = user.get("community") or {}

        comm = user.get("community") or {}
        path_parts = [
            comm.get(k, {}).get("name")
            for k in ("school", "faculty", "major", "course", "class")
            if isinstance(comm.get(k), dict)
        ]
        path_str = " > ".join(path_parts) if path_parts else "Chưa gán lớp"

        self.meta_label.configure(
            text=(
                f"Mã SV: {user.get('student_code', '')}  |  Email: {user.get('email', '')}  |  "
                f"Vai trò: {user.get('role', 'Student')}\n"
                f"Cộng đồng 5 cấp: {path_str}"
            )
        )
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, user.get("full_name") or "")
        self.phone_entry.delete(0, "end")
        self.phone_entry.insert(0, user.get("phone") or "")
        self.bio_text.delete("1.0", "end")
        self.bio_text.insert("1.0", user.get("bio") or "")

    def _save_profile(self) -> None:
        ok, data = ctrl.update_profile(
            full_name=self.name_entry.get().strip(),
            phone=self.phone_entry.get().strip(),
            bio=self.bio_text.get("1.0", "end").strip(),
        )
        if not ok:
            show_error("Lỗi cập nhật", data)
            return
        updated_user = data.get("user")
        if updated_user:
            session_state.current_user = updated_user
            if self.on_profile_updated:
                self.on_profile_updated(updated_user)
        show_info("Thành công", "Đã cập nhật thông tin hồ sơ.")
        self.refresh_data()

    def _change_password(self) -> None:
        old_p = self.old_pwd_entry.get()
        new_p = self.new_pwd_entry.get()
        confirm_p = self.confirm_pwd_entry.get()
        if not old_p or not new_p:
            show_error("Thiếu thông tin", "Vui lòng nhập đầy đủ mật khẩu cũ và mới.")
            return
        if new_p != confirm_p:
            show_error("Không khớp", "Mật khẩu xác nhận không trùng khớp.")
            return
        ok, data = ctrl.change_password(old_p, new_p)
        if not ok:
            show_error("Lỗi đổi mật khẩu", data)
            return
        self.old_pwd_entry.delete(0, "end")
        self.new_pwd_entry.delete(0, "end")
        self.confirm_pwd_entry.delete(0, "end")
        show_info("Thành công", "Đổi mật khẩu thành công!")
