"""M2 & M3 Community Scopes, Posts, Comments, Reactions, and Reporting View."""

from typing import Any

import customtkinter as ctk

from controllers import post_client_ctrl as ctrl
from models.session_state import session_state
from views.ui_theme import (
    CARD_BG,
    CARD_BORDER,
    EMERALD,
    PRIMARY,
    PRIMARY_HOVER,
    ROSE,
    SURFACE_BG,
    TEXT_MUTED,
    TEXT_PRIMARY,
    ask_confirm,
    format_iso_dt,
    show_error,
    show_info,
)

SCOPE_OPTIONS = [
    ("Tất cả phạm vi", None),
    ("Lớp của tôi", "Class"),
    ("Khóa của tôi", "Course"),
    ("Ngành của tôi", "Major"),
    ("Khoa của tôi", "Faculty"),
    ("Toàn Trường", "School"),
]


class PostView(ctk.CTkFrame):
    """Community discussion feed scoped to the user's 5-level academic tree."""

    def __init__(self, master: Any) -> None:
        super().__init__(master, fg_color=SURFACE_BG)
        self.scopes: dict[str, int] = {}
        self.scope_names: dict[str, str] = {}
        self.selected_filter_scope: str | None = None
        self.page = 1
        self.limit = 10

        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        # 1. Banner "Cộng đồng của tôi"
        banner = ctk.CTkFrame(
            self, fg_color="#EEF2FF", corner_radius=12, border_width=1, border_color="#C7D2FE"
        )
        banner.pack(fill="x", padx=16, pady=(14, 8))

        ctk.CTkLabel(
            banner,
            text="Cộng đồng của tôi (5 cấp đào tạo):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=PRIMARY,
        ).pack(anchor="w", padx=14, pady=(10, 2))

        self.community_banner_lbl = ctk.CTkLabel(
            banner,
            text="Đang tải cộng đồng...",
            font=ctk.CTkFont(size=12),
            text_color=TEXT_PRIMARY,
            anchor="w",
        )
        self.community_banner_lbl.pack(fill="x", padx=14, pady=(0, 10))

        # 2. Post Composer
        composer = ctk.CTkFrame(
            self, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=CARD_BORDER
        )
        composer.pack(fill="x", padx=16, pady=(0, 8))

        comp_top = ctk.CTkFrame(composer, fg_color="transparent")
        comp_top.pack(fill="x", padx=12, pady=(10, 4))

        ctk.CTkLabel(
            comp_top, text="Đăng tới:", font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY
        ).pack(side="left", padx=(0, 6))
        self.post_scope_menu = ctk.CTkOptionMenu(
            comp_top,
            values=["Class", "Course", "Major", "Faculty", "School"],
            width=120,
        )
        self.post_scope_menu.set("Class")
        self.post_scope_menu.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(
            comp_top, text="Danh mục:", font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY
        ).pack(side="left", padx=(0, 6))
        self.post_cat_menu = ctk.CTkOptionMenu(
            comp_top,
            values=["Thảo luận", "Hỏi đáp", "Thông báo", "Chia sẻ", "Góc sinh viên"],
            width=140,
        )
        self.post_cat_menu.pack(side="left")

        ctk.CTkButton(
            comp_top,
            text="Đăng bài",
            width=100,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            command=self._submit_post,
        ).pack(side="right")

        self.post_textbox = ctk.CTkTextbox(composer, height=68)
        self.post_textbox.pack(fill="x", padx=12, pady=(4, 10))

        # 3. Scope Filter Bar
        filter_bar = ctk.CTkFrame(self, fg_color="transparent")
        filter_bar.pack(fill="x", padx=16, pady=(2, 6))

        self.filter_menu = ctk.CTkOptionMenu(
            filter_bar,
            values=[label for label, _ in SCOPE_OPTIONS],
            command=self._on_filter_scope_selected,
            width=170,
        )
        self.filter_menu.pack(side="left")

        ctk.CTkButton(
            filter_bar,
            text="Làm mới",
            width=90,
            fg_color="#E2E8F0",
            text_color=TEXT_PRIMARY,
            hover_color="#CBD5E1",
            command=self.refresh_data,
        ).pack(side="right")

        # 4. Posts List
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=12, pady=4)

    def _load_my_communities(self) -> None:
        ok, data = ctrl.get_my_communities()
        if not ok or not isinstance(data, dict):
            self.community_banner_lbl.configure(
                text="Không tải được thông tin cộng đồng 5 cấp."
            )
            return

        self.scopes = data.get("scopes") or {}
        parts = []
        for key, label in [
            ("school", "Trường"),
            ("faculty", "Khoa"),
            ("major", "Ngành"),
            ("course", "Khóa"),
            ("class", "Lớp"),
        ]:
            obj = data.get(key)
            if isinstance(obj, dict):
                parts.append(f"{label}: {obj.get('name')}")
                self.scope_names[key.capitalize()] = obj.get("name", "")
        self.community_banner_lbl.configure(
            text="  |  ".join(parts) if parts else "Tài khoản chưa thuộc lớp sinh hoạt nào."
        )

    def _on_filter_scope_selected(self, label: str) -> None:
        for opt_label, val in SCOPE_OPTIONS:
            if opt_label == label:
                self.selected_filter_scope = val
                break
        self.page = 1
        self._load_posts()

    def refresh_data(self) -> None:
        self._load_my_communities()
        self._load_posts()

    def _load_posts(self) -> None:
        for child in self.scroll.winfo_children():
            child.destroy()

        scope_type = self.selected_filter_scope
        scope_id = self.scopes.get(scope_type) if scope_type else None
        ok, data = ctrl.list_posts(
            scope_type=scope_type, scope_id=scope_id, page=self.page, limit=self.limit
        )
        if not ok:
            ctk.CTkLabel(self.scroll, text=f"Lỗi tải bài viết: {data}").pack(pady=30)
            return

        items = data.get("items", [])
        if not items:
            ctk.CTkLabel(
                self.scroll,
                text="Chưa có bài viết nào trong phạm vi này.",
                text_color=TEXT_MUTED,
            ).pack(pady=30)
            return

        for post in items:
            self._render_post_card(post)

    def _render_post_card(self, post: dict[str, Any]) -> None:
        card = ctk.CTkFrame(
            self.scroll,
            fg_color=CARD_BG,
            corner_radius=12,
            border_width=1,
            border_color=CARD_BORDER,
        )
        card.pack(fill="x", padx=4, pady=6)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(12, 4))

        ctk.CTkLabel(
            header,
            text=f"{post.get('author_name', '')} ({post.get('author_code', '')})",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text=f"  •  {post.get('scope_label', '')}  •  {format_iso_dt(post.get('created_at'))}",
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text=post.get("category") or "Thảo luận",
            fg_color="#E0E7FF",
            text_color=PRIMARY,
            corner_radius=6,
            padx=8,
            pady=2,
            font=ctk.CTkFont(size=11, weight="bold"),
        ).pack(side="right")

        ctk.CTkLabel(
            card,
            text=post.get("content", ""),
            font=ctk.CTkFont(size=13),
            text_color=TEXT_PRIMARY,
            anchor="w",
            wraplength=760,
            justify="left",
        ).pack(fill="x", padx=14, pady=(4, 10))

        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.pack(fill="x", padx=14, pady=(0, 10))

        liked = post.get("is_liked", False)
        like_text = f"{'♥ Đã thích' if liked else '♡ Thích'} ({post.get('reaction_count', 0)})"
        ctk.CTkButton(
            actions,
            text=like_text,
            width=115,
            height=30,
            fg_color=PRIMARY if liked else "#F1F5F9",
            text_color="#FFFFFF" if liked else TEXT_PRIMARY,
            hover_color=PRIMARY_HOVER if liked else "#E2E8F0",
            command=lambda pid=post["post_id"]: self._toggle_like(pid),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text=f"💬 Bình luận ({post.get('comment_count', 0)})",
            width=130,
            height=30,
            fg_color="#F1F5F9",
            text_color=TEXT_PRIMARY,
            hover_color="#E2E8F0",
            command=lambda p=post: self._open_comments_dialog(p),
        ).pack(side="left", padx=(0, 8))

        current_uid = (session_state.current_user or {}).get("user_id")
        if post.get("user_id") == current_uid:
            ctk.CTkButton(
                actions,
                text="Sửa",
                width=65,
                height=30,
                fg_color="#FEF3C7",
                text_color="#92400E",
                hover_color="#FDE68A",
                command=lambda p=post: self._open_edit_dialog(p),
            ).pack(side="left", padx=(0, 6))
            ctk.CTkButton(
                actions,
                text="Xóa",
                width=65,
                height=30,
                fg_color="#FEE2E2",
                text_color=ROSE,
                hover_color="#FECACA",
                command=lambda pid=post["post_id"]: self._delete_post(pid),
            ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Báo cáo",
            width=75,
            height=30,
            fg_color="transparent",
            border_width=1,
            border_color="#CBD5E1",
            text_color=TEXT_MUTED,
            hover_color="#F1F5F9",
            command=lambda pid=post["post_id"]: self._open_report_dialog(pid),
        ).pack(side="right")

    def _submit_post(self) -> None:
        scope_type = self.post_scope_menu.get()
        scope_id = self.scopes.get(scope_type)
        if not scope_id:
            show_error("Lỗi phạm vi", "Không xác định được phạm vi cộng đồng của bạn.")
            return
        content = self.post_textbox.get("1.0", "end").strip()
        if not content:
            show_error("Thiếu nội dung", "Vui lòng nhập nội dung bài viết.")
            return

        ok, data = ctrl.create_post(
            scope_type=scope_type,
            scope_id=scope_id,
            content=content,
            category=self.post_cat_menu.get(),
        )
        if not ok:
            show_error("Đăng bài thất bại", data)
            return
        self.post_textbox.delete("1.0", "end")
        self._load_posts()

    def _toggle_like(self, post_id: int) -> None:
        ok, data = ctrl.toggle_like_post(post_id)
        if not ok:
            show_error("Lỗi tương tác", data)
            return
        self._load_posts()

    def _delete_post(self, post_id: int) -> None:
        if not ask_confirm("Xác nhận xóa", "Bạn có chắc muốn xóa bài viết này?"):
            return
        ok, data = ctrl.delete_post(post_id)
        if not ok:
            show_error("Lỗi xóa bài", data)
            return
        self._load_posts()

    def _open_edit_dialog(self, post: dict[str, Any]) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title("Chỉnh sửa bài viết")
        dlg.geometry("460x260")
        dlg.grab_set()

        box = ctk.CTkTextbox(dlg, height=150)
        box.pack(fill="both", expand=True, padx=16, pady=(16, 10))
        box.insert("1.0", post.get("content", ""))

        def save() -> None:
            ok, data = ctrl.update_post(post["post_id"], box.get("1.0", "end").strip())
            if not ok:
                show_error("Lỗi cập nhật", data)
                return
            dlg.destroy()
            self._load_posts()

        ctk.CTkButton(
            dlg, text="Lưu thay đổi", fg_color=PRIMARY, hover_color=PRIMARY_HOVER, command=save
        ).pack(pady=(0, 14))

    def _open_comments_dialog(self, post: dict[str, Any]) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title(f"Bình luận bài viết #{post['post_id']}")
        dlg.geometry("520x460")
        dlg.grab_set()

        list_frame = ctk.CTkScrollableFrame(dlg)
        list_frame.pack(fill="both", expand=True, padx=14, pady=(14, 8))

        def load_comments() -> None:
            for ch in list_frame.winfo_children():
                ch.destroy()
            ok, data = ctrl.list_comments(post["post_id"])
            if not ok:
                ctk.CTkLabel(list_frame, text=str(data)).pack(pady=10)
                return
            if not data:
                ctk.CTkLabel(
                    list_frame, text="Chưa có bình luận nào.", text_color=TEXT_MUTED
                ).pack(pady=20)
                return
            for c in data:
                item = ctk.CTkFrame(list_frame, fg_color="#F8FAFC", corner_radius=8)
                item.pack(fill="x", pady=4)
                ctk.CTkLabel(
                    item,
                    text=f"{c['author_name']} • {format_iso_dt(c.get('created_at'))}",
                    font=ctk.CTkFont(size=11, weight="bold"),
                    text_color=PRIMARY,
                    anchor="w",
                ).pack(fill="x", padx=10, pady=(6, 2))
                ctk.CTkLabel(
                    item,
                    text=c["content"],
                    anchor="w",
                    wraplength=440,
                    justify="left",
                ).pack(fill="x", padx=10, pady=(0, 6))

        input_row = ctk.CTkFrame(dlg, fg_color="transparent")
        input_row.pack(fill="x", padx=14, pady=(0, 14))
        cmt_entry = ctk.CTkEntry(input_row, placeholder_text="Nhập bình luận...")
        cmt_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def submit_cmt() -> None:
            text = cmt_entry.get().strip()
            if not text:
                return
            ok, data = ctrl.add_comment(post["post_id"], text)
            if not ok:
                show_error("Lỗi bình luận", data)
                return
            cmt_entry.delete(0, "end")
            load_comments()
            self._load_posts()

        ctk.CTkButton(
            input_row, text="Gửi", width=80, fg_color=EMERALD, command=submit_cmt
        ).pack(side="right")

        load_comments()

    def _open_report_dialog(self, post_id: int) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title("Báo cáo vi phạm")
        dlg.geometry("420x250")
        dlg.grab_set()

        ctk.CTkLabel(dlg, text="Lý do báo cáo *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 4)
        )
        reason_entry = ctk.CTkEntry(dlg, placeholder_text="Ví dụ: Spam / Ngôn từ không phù hợp")
        reason_entry.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Mô tả chi tiết", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(10, 4)
        )
        desc_box = ctk.CTkTextbox(dlg, height=70)
        desc_box.pack(fill="x", padx=16)

        def send() -> None:
            ok, data = ctrl.report_post(
                post_id,
                reason_entry.get().strip(),
                desc_box.get("1.0", "end").strip(),
            )
            if not ok:
                show_error("Lỗi báo cáo", data)
                return
            dlg.destroy()
            show_info("Đã gửi", "Báo cáo vi phạm đã được chuyển tới Quản trị viên.")

        ctk.CTkButton(dlg, text="Gửi báo cáo", fg_color=ROSE, command=send).pack(pady=12)
