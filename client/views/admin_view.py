"""M10 System Administration View (Dashboard, Users, Reports, Academic Catalog & Logs)."""

from typing import Any

import customtkinter as ctk

from controllers import feed_admin_client_ctrl as ctrl
from views.ui_theme import (
    AMBER,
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


class AdminView(ctk.CTkFrame):
    """4-tab system administration dashboard restricted to Admin users."""

    def __init__(self, master: Any) -> None:
        super().__init__(master, fg_color=SURFACE_BG)
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=14, pady=12)

        self.tab_dash = self.tabview.add("Tổng quan")
        self.tab_users = self.tabview.add("Người dùng")
        self.tab_reports = self.tabview.add("Báo cáo vi phạm")
        self.tab_academic = self.tabview.add("Đào tạo & Nhật ký")

        self._build_dashboard_tab()
        self._build_users_tab()
        self._build_reports_tab()
        self._build_academic_logs_tab()
        self.refresh_data()

    # ================= TAB 1: DASHBOARD =================
    def _build_dashboard_tab(self) -> None:
        top = ctk.CTkFrame(self.tab_dash, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=6)
        ctk.CTkLabel(
            top,
            text="Thống kê tổng quan hệ thống StudentLife",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left")
        ctk.CTkButton(
            top, text="Làm mới", width=95, fg_color=PRIMARY, command=self._load_dashboard
        ).pack(side="right")

        self.dash_grid = ctk.CTkFrame(self.tab_dash, fg_color="transparent")
        self.dash_grid.pack(fill="both", expand=True, padx=8, pady=8)
        for col in range(3):
            self.dash_grid.grid_columnconfigure(col, weight=1)

    def _load_dashboard(self) -> None:
        for ch in self.dash_grid.winfo_children():
            ch.destroy()
        ok, stats = ctrl.get_admin_dashboard()
        if not ok:
            ctk.CTkLabel(self.dash_grid, text=f"Lỗi tải thống kê: {stats}").grid(
                row=0, column=0
            )
            return

        cards = [
            ("Tổng tài khoản", stats.get("total_users", 0), PRIMARY),
            ("Đang hoạt động", stats.get("active_users", 0), EMERALD),
            ("Đang bị khóa", stats.get("locked_users", 0), ROSE),
            ("Bài viết cộng đồng", stats.get("total_posts", 0), PRIMARY),
            ("Tài liệu học tập", stats.get("total_documents", 0), "#2563EB"),
            ("Câu hỏi Q&A", stats.get("total_questions", 0), "#7C3AED"),
            ("Nhóm học", stats.get("total_study_groups", 0), EMERALD),
            ("Tin tức Campus", stats.get("total_campus_posts", 0), AMBER),
            ("Báo cáo chờ xử lý", stats.get("pending_reports", 0), ROSE),
        ]
        for idx, (label, val, color) in enumerate(cards):
            r, c = divmod(idx, 3)
            card = ctk.CTkFrame(
                self.dash_grid,
                fg_color=CARD_BG,
                corner_radius=12,
                border_width=1,
                border_color=CARD_BORDER,
            )
            card.grid(row=r, column=c, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(
                card, text=str(val), font=ctk.CTkFont(size=28, weight="bold"), text_color=color
            ).pack(pady=(16, 4))
            ctk.CTkLabel(
                card, text=label, font=ctk.CTkFont(size=13), text_color=TEXT_MUTED
            ).pack(pady=(0, 16))

    # ================= TAB 2: USERS =================
    def _build_users_tab(self) -> None:
        top = ctk.CTkFrame(self.tab_users, fg_color="transparent")
        top.pack(fill="x", padx=6, pady=6)

        self.user_search_entry = ctk.CTkEntry(
            top, placeholder_text="Tìm theo tên / email / mã SV...", width=280
        )
        self.user_search_entry.pack(side="left", padx=(0, 8))

        self.user_status_menu = ctk.CTkOptionMenu(
            top, values=["All", "Active", "Locked"], width=120
        )
        self.user_status_menu.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            top, text="Tìm", width=80, fg_color=PRIMARY, command=self._load_users
        ).pack(side="left")

        self.users_scroll = ctk.CTkScrollableFrame(self.tab_users, fg_color="transparent")
        self.users_scroll.pack(fill="both", expand=True)

    def _load_users(self) -> None:
        for ch in self.users_scroll.winfo_children():
            ch.destroy()

        ok, data = ctrl.list_admin_users(
            q=self.user_search_entry.get(), status=self.user_status_menu.get()
        )
        if not ok:
            ctk.CTkLabel(self.users_scroll, text=f"Lỗi tải user: {data}").pack(pady=20)
            return

        for u in data.get("items", []):
            row = ctk.CTkFrame(
                self.users_scroll,
                fg_color=CARD_BG,
                corner_radius=10,
                border_width=1,
                border_color=CARD_BORDER,
            )
            row.pack(fill="x", padx=4, pady=4)

            is_locked = u.get("status") == "Locked"
            ctk.CTkLabel(
                row,
                text=(
                    f"{u.get('full_name')} ({u.get('student_code')})  •  {u.get('email')}\n"
                    f"Vai trò: {u.get('role')}  •  Trạng thái: {u.get('status')}"
                ),
                justify="left",
                anchor="w",
            ).pack(side="left", padx=12, pady=8)

            target_status = "Active" if is_locked else "Locked"
            btn_text = "Mở khóa" if is_locked else "Khóa tài khoản"
            btn_color = EMERALD if is_locked else ROSE
            ctk.CTkButton(
                row,
                text=btn_text,
                width=120,
                fg_color=btn_color,
                command=lambda uid=u["user_id"], st=target_status: self._toggle_user_status(
                    uid, st
                ),
            ).pack(side="right", padx=12)

    def _toggle_user_status(self, user_id: int, new_status: str) -> None:
        ok, data = ctrl.set_user_status(user_id, new_status)
        if not ok:
            show_error("Không thể cập nhật", data)
            return
        self._load_users()
        self._load_dashboard()
        self._load_logs()

    # ================= TAB 3: REPORTS =================
    def _build_reports_tab(self) -> None:
        top = ctk.CTkFrame(self.tab_reports, fg_color="transparent")
        top.pack(fill="x", padx=6, pady=6)
        ctk.CTkButton(
            top, text="Làm mới danh sách báo cáo", fg_color=PRIMARY, command=self._load_reports
        ).pack(side="right")

        self.reports_scroll = ctk.CTkScrollableFrame(self.tab_reports, fg_color="transparent")
        self.reports_scroll.pack(fill="both", expand=True)

    def _load_reports(self) -> None:
        for ch in self.reports_scroll.winfo_children():
            ch.destroy()

        ok, data = ctrl.list_admin_reports()
        if not ok:
            ctk.CTkLabel(self.reports_scroll, text=f"Lỗi: {data}").pack(pady=20)
            return

        items = data.get("items", [])
        if not items:
            ctk.CTkLabel(
                self.reports_scroll, text="Không có báo cáo vi phạm nào.", text_color=TEXT_MUTED
            ).pack(pady=30)
            return

        for rep in items:
            card = ctk.CTkFrame(
                self.reports_scroll,
                fg_color=CARD_BG,
                corner_radius=10,
                border_width=1,
                border_color=CARD_BORDER,
            )
            card.pack(fill="x", padx=4, pady=5)

            ctk.CTkLabel(
                card,
                text=(
                    f"[{rep.get('status')}] {rep.get('target_type')} #{rep.get('target_id')}  •  "
                    f"Người báo cáo: {rep.get('reporter_name')}  •  {format_iso_dt(rep.get('created_at'))}\n"
                    f"Lý do: {rep.get('reason')}\n"
                    f"Nội dung trích đoạn: {rep.get('target_preview')}"
                ),
                justify="left",
                anchor="w",
                wraplength=720,
            ).pack(fill="x", padx=12, pady=(10, 6))

            if rep.get("status") == "Pending":
                btns = ctk.CTkFrame(card, fg_color="transparent")
                btns.pack(fill="x", padx=12, pady=(0, 10))
                ctk.CTkButton(
                    btns,
                    text="Giữ bài (Keep)",
                    width=110,
                    fg_color=EMERALD,
                    command=lambda rid=rep["report_id"]: self._process_report(rid, "Keep"),
                ).pack(side="left", padx=(0, 8))
                ctk.CTkButton(
                    btns,
                    text="Ẩn bài (Hide)",
                    width=110,
                    fg_color=AMBER,
                    command=lambda rid=rep["report_id"]: self._process_report(rid, "Hide"),
                ).pack(side="left", padx=(0, 8))
                ctk.CTkButton(
                    btns,
                    text="Xóa bài (Delete)",
                    width=120,
                    fg_color=ROSE,
                    command=lambda rid=rep["report_id"]: self._process_report(rid, "Delete"),
                ).pack(side="left")

    def _process_report(self, report_id: int, action: str) -> None:
        if action == "Delete" and not ask_confirm(
            "Xác nhận xóa", "Xóa vĩnh viễn nội dung bị báo cáo này?"
        ):
            return
        ok, data = ctrl.handle_report(report_id, action)
        if not ok:
            show_error("Lỗi xử lý", data)
            return
        self._load_reports()
        self._load_dashboard()
        self._load_logs()

    # ================= TAB 4: ACADEMIC CRUD & LOGS =================
    def _build_academic_logs_tab(self) -> None:
        # Academic quick add form
        acad_card = ctk.CTkFrame(
            self.tab_academic,
            fg_color=CARD_BG,
            corner_radius=10,
            border_width=1,
            border_color=CARD_BORDER,
        )
        acad_card.pack(fill="x", padx=6, pady=(6, 8))

        ctk.CTkLabel(
            acad_card,
            text="Thêm nhanh Danh mục Đào tạo (Trường / Khoa / Ngành / Khóa / Lớp / Môn học)",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", padx=12, pady=(10, 6))

        form = ctk.CTkFrame(acad_card, fg_color="transparent")
        form.pack(fill="x", padx=12, pady=(0, 10))

        self.acad_entity_menu = ctk.CTkOptionMenu(
            form,
            values=["schools", "faculties", "majors", "courses", "classes", "subjects"],
            width=120,
        )
        self.acad_entity_menu.pack(side="left", padx=(0, 6))

        self.acad_name_entry = ctk.CTkEntry(form, placeholder_text="Tên danh mục mới", width=230)
        self.acad_name_entry.pack(side="left", padx=(0, 6))

        self.acad_parent_entry = ctk.CTkEntry(
            form, placeholder_text="Parent ID (nếu không phải school)", width=180
        )
        self.acad_parent_entry.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            form,
            text="Thêm mới",
            width=95,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            command=self._add_academic_item,
        ).pack(side="left")

        # Overview + Logs
        split = ctk.CTkFrame(self.tab_academic, fg_color="transparent")
        split.pack(fill="both", expand=True, padx=4, pady=4)
        split.grid_columnconfigure(0, weight=1)
        split.grid_columnconfigure(1, weight=1)
        split.grid_rowconfigure(0, weight=1)

        self.acad_overview_box = ctk.CTkTextbox(split)
        self.acad_overview_box.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.logs_scroll = ctk.CTkScrollableFrame(split)
        self.logs_scroll.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

    def _add_academic_item(self) -> None:
        entity = self.acad_entity_menu.get()
        name = self.acad_name_entry.get().strip()
        parent_raw = self.acad_parent_entry.get().strip()
        parent_id: int | None = None
        if parent_raw:
            try:
                parent_id = int(parent_raw)
            except ValueError:
                show_error("Lỗi", "Parent ID phải là số nguyên.")
                return
        ok, data = ctrl.create_academic_item(entity, name, parent_id=parent_id)
        if not ok:
            show_error("Lỗi thêm danh mục", data)
            return
        self.acad_name_entry.delete(0, "end")
        self.acad_parent_entry.delete(0, "end")
        show_info("Thành công", f"Đã thêm {entity}: {name}")
        self._load_academic_overview()
        self._load_logs()

    def _load_academic_overview(self) -> None:
        ok, data = ctrl.get_academic_overview()
        self.acad_overview_box.configure(state="normal")
        self.acad_overview_box.delete("1.0", "end")
        if not ok:
            self.acad_overview_box.insert("1.0", f"Lỗi: {data}")
        else:
            lines = ["=== CẤU TRÚC DANH MỤC ĐÀO TẠO ==="]
            for key in ("schools", "faculties", "majors", "courses", "classes", "subjects"):
                lines.append(f"\n[{key.upper()}]")
                for row in data.get(key, []):
                    lines.append(f"  - {row}")
            self.acad_overview_box.insert("1.0", "\n".join(lines))
        self.acad_overview_box.configure(state="disabled")

    def _load_logs(self) -> None:
        for ch in self.logs_scroll.winfo_children():
            ch.destroy()
        ctk.CTkLabel(
            self.logs_scroll,
            text="Nhật ký thao tác Quản trị viên (AdminLogs)",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", padx=6, pady=(4, 8))

        ok, data = ctrl.list_admin_logs()
        if not ok:
            ctk.CTkLabel(self.logs_scroll, text=f"Lỗi tải log: {data}").pack(pady=10)
            return
        for lg in data.get("items", []):
            ctk.CTkLabel(
                self.logs_scroll,
                text=(
                    f"[{format_iso_dt(lg.get('created_at'))}] {lg.get('admin_name')}: "
                    f"{lg.get('action')} ({lg.get('target_type')} #{lg.get('target_id')})"
                ),
                anchor="w",
                wraplength=340,
                justify="left",
                font=ctk.CTkFont(size=11),
            ).pack(fill="x", padx=6, pady=2)

    def refresh_data(self) -> None:
        self._load_dashboard()
        self._load_users()
        self._load_reports()
        self._load_academic_overview()
        self._load_logs()
