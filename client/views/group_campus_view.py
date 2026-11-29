"""M6 Study Groups & M7 Campus News View (CTkTabview)."""

from typing import Any

import customtkinter as ctk

from controllers import group_campus_client_ctrl as ctrl
from controllers import post_client_ctrl
from models.session_state import session_state
from views.ui_theme import (
    BLUE,
    CARD_BG,
    CARD_BORDER,
    EMERALD,
    EMERALD_HOVER,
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

CAMPUS_TYPE_OPTIONS = ["All", "Event", "Scholarship", "Job", "Club"]


class GroupCampusView(ctk.CTkFrame):
    """Two-tab module for Study Groups (M6) and Campus News/Events (M7)."""

    def __init__(self, master: Any) -> None:
        super().__init__(master, fg_color=SURFACE_BG)
        self._subjects_map: dict[str, int] = {}
        self._selected_campus_type: str = "All"

        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=14, pady=12)

        self.tab_groups = self.tabview.add("Nhóm học")
        self.tab_campus = self.tabview.add("Tin tức Campus")

        self._build_groups_tab()
        self._build_campus_tab()
        self.refresh_data()

    def select_tab(self, tab_name: str) -> None:
        self.tabview.set(tab_name)

    def _load_subjects(self) -> None:
        ok, data = post_client_ctrl.get_subjects()
        if ok and isinstance(data, list):
            self._subjects_map = {item["name"]: item["subject_id"] for item in data}
        else:
            self._subjects_map = {}

        options = ["Tất cả môn học", *self._subjects_map.keys()]
        self.group_subject_menu.configure(values=options)
        if self.group_subject_menu.get() not in options:
            self.group_subject_menu.set("Tất cả môn học")

    # ================= TAB 1: NHÓM HỌC =================
    def _build_groups_tab(self) -> None:
        top = ctk.CTkFrame(self.tab_groups, fg_color="transparent")
        top.pack(fill="x", padx=6, pady=(6, 8))

        self.group_search_entry = ctk.CTkEntry(
            top, placeholder_text="Tìm nhóm học theo tên/mục tiêu...", width=250
        )
        self.group_search_entry.pack(side="left", padx=(0, 8))

        self.group_subject_menu = ctk.CTkOptionMenu(
            top, values=["Tất cả môn học"], width=180
        )
        self.group_subject_menu.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            top,
            text="Lọc",
            width=80,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            command=self._load_groups,
        ).pack(side="left")

        ctk.CTkButton(
            top,
            text="+ Tạo nhóm học",
            width=130,
            fg_color=EMERALD,
            hover_color=EMERALD_HOVER,
            command=self._open_create_group_dialog,
        ).pack(side="right")

        self.groups_scroll = ctk.CTkScrollableFrame(self.tab_groups, fg_color="transparent")
        self.groups_scroll.pack(fill="both", expand=True)

    def _load_groups(self) -> None:
        for ch in self.groups_scroll.winfo_children():
            ch.destroy()

        sub_id = self._subjects_map.get(self.group_subject_menu.get())
        ok, data = ctrl.list_groups(
            q=self.group_search_entry.get(), subject_id=sub_id
        )
        if not ok:
            ctk.CTkLabel(self.groups_scroll, text=f"Lỗi tải nhóm học: {data}").pack(pady=20)
            return

        items = data.get("items", [])
        if not items:
            ctk.CTkLabel(
                self.groups_scroll, text="Chưa có nhóm học nào.", text_color=TEXT_MUTED
            ).pack(pady=30)
            return

        for g in items:
            card = ctk.CTkFrame(
                self.groups_scroll,
                fg_color=CARD_BG,
                corner_radius=12,
                border_width=1,
                border_color=CARD_BORDER,
            )
            card.pack(fill="x", padx=4, pady=5)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(10, 4))

            ctk.CTkLabel(
                top,
                text=g.get("name", ""),
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color=TEXT_PRIMARY,
            ).pack(side="left")

            cap_color = ROSE if g.get("is_full") else EMERALD
            ctk.CTkLabel(
                top,
                text=f"Sĩ số: {g.get('current_members', 1)}/{g.get('max_members', 10)}",
                fg_color=cap_color,
                text_color="#FFFFFF",
                corner_radius=6,
                padx=8,
                pady=2,
                font=ctk.CTkFont(size=11, weight="bold"),
            ).pack(side="right")

            ctk.CTkLabel(
                card,
                text=(
                    f"Môn: {g.get('subject_name', '')}  •  Trưởng nhóm: {g.get('leader_name', '')}\n"
                    f"Lịch học: {g.get('schedule') or 'Linh hoạt'}  •  Địa điểm: {g.get('location') or 'Online'}"
                ),
                font=ctk.CTkFont(size=12),
                text_color=TEXT_MUTED,
                justify="left",
                anchor="w",
            ).pack(fill="x", padx=14)

            if g.get("goal"):
                ctk.CTkLabel(
                    card,
                    text=f"Mục tiêu: {g['goal']}",
                    anchor="w",
                    wraplength=740,
                    justify="left",
                ).pack(fill="x", padx=14, pady=(4, 4))

            actions = ctk.CTkFrame(card, fg_color="transparent")
            actions.pack(fill="x", padx=14, pady=(4, 10))

            my_status = g.get("my_status", "None")
            if my_status == "Leader":
                ctk.CTkButton(
                    actions,
                    text="Quản lý nhóm / Duyệt đơn",
                    width=190,
                    height=30,
                    fg_color=PRIMARY,
                    hover_color=PRIMARY_HOVER,
                    command=lambda grp=g: self._open_manage_group_dialog(grp),
                ).pack(side="left")
            elif my_status == "Member":
                ctk.CTkLabel(
                    actions,
                    text="✔ Đã là thành viên",
                    text_color=EMERALD,
                    font=ctk.CTkFont(weight="bold"),
                ).pack(side="left", padx=(0, 10))
                ctk.CTkButton(
                    actions,
                    text="Rời nhóm",
                    width=95,
                    height=30,
                    fg_color="#FEE2E2",
                    text_color=ROSE,
                    hover_color="#FECACA",
                    command=lambda gid=g["group_id"]: self._leave_group(gid),
                ).pack(side="left")
            elif my_status == "Pending":
                ctk.CTkLabel(
                    actions,
                    text="⏳ Đang chờ Trưởng nhóm duyệt",
                    text_color="#D97706",
                    font=ctk.CTkFont(weight="bold"),
                ).pack(side="left")
            else:
                ctk.CTkButton(
                    actions,
                    text="Xin tham gia",
                    width=120,
                    height=30,
                    fg_color=EMERALD,
                    hover_color=EMERALD_HOVER,
                    command=lambda grp=g: self._open_join_dialog(grp),
                ).pack(side="left")

    def _open_create_group_dialog(self) -> None:
        if not self._subjects_map:
            show_error("Thiếu dữ liệu", "Chưa tải được danh sách môn học.")
            return

        dlg = ctk.CTkToplevel(self)
        dlg.title("Tạo nhóm học mới")
        dlg.geometry("460x440")
        dlg.grab_set()

        ctk.CTkLabel(dlg, text="Tên nhóm học *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(12, 2)
        )
        name_e = ctk.CTkEntry(dlg, placeholder_text="Ví dụ: Nhóm luyện thi Lập trình mạng")
        name_e.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Môn học *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(8, 2)
        )
        sub_m = ctk.CTkOptionMenu(dlg, values=list(self._subjects_map.keys()))
        sub_m.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Lịch học").pack(anchor="w", padx=16, pady=(8, 2))
        sched_e = ctk.CTkEntry(dlg, placeholder_text="Ví dụ: Tối Thứ 3 & Thứ 5 - 19h30")
        sched_e.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Địa điểm").pack(anchor="w", padx=16, pady=(8, 2))
        loc_e = ctk.CTkEntry(dlg, placeholder_text="Ví dụ: Thư viện DAU hoặc Discord")
        loc_e.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Sĩ số tối đa (2 - 50)").pack(
            anchor="w", padx=16, pady=(8, 2)
        )
        max_e = ctk.CTkEntry(dlg)
        max_e.insert(0, "8")
        max_e.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Mục tiêu nhóm").pack(anchor="w", padx=16, pady=(8, 2))
        goal_e = ctk.CTkEntry(dlg, placeholder_text="Ôn tập & làm đồ án cuối kỳ")
        goal_e.pack(fill="x", padx=16)

        def submit() -> None:
            try:
                max_m = int(max_e.get().strip())
            except ValueError:
                show_error("Lỗi", "Sĩ số tối đa phải là số nguyên.")
                return
            sub_id = self._subjects_map.get(sub_m.get())
            if not sub_id:
                return
            ok, data = ctrl.create_group(
                name=name_e.get().strip(),
                subject_id=sub_id,
                goal=goal_e.get().strip(),
                schedule=sched_e.get().strip(),
                location=loc_e.get().strip(),
                max_members=max_m,
            )
            if not ok:
                show_error("Lỗi tạo nhóm", data)
                return
            dlg.destroy()
            self._load_groups()

        ctk.CTkButton(
            dlg, text="Tạo nhóm", fg_color=EMERALD, hover_color=EMERALD_HOVER, command=submit
        ).pack(pady=14)

    def _open_join_dialog(self, grp: dict[str, Any]) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title(f"Xin tham gia: {grp.get('name', '')}")
        dlg.geometry("400x220")
        dlg.grab_set()

        ctk.CTkLabel(dlg, text="Lời nhắn gửi Trưởng nhóm:", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 4)
        )
        msg_box = ctk.CTkTextbox(dlg, height=85)
        msg_box.pack(fill="x", padx=16)
        msg_box.insert("1.0", "Mình rất muốn tham gia học cùng nhóm!")

        def submit() -> None:
            ok, data = ctrl.join_group(
                grp["group_id"], msg_box.get("1.0", "end").strip()
            )
            if not ok:
                show_error("Không thể gửi đơn", data)
                return
            dlg.destroy()
            show_info("Đã gửi đơn", "Đơn xin tham gia đã gửi tới Trưởng nhóm.")
            self._load_groups()

        ctk.CTkButton(dlg, text="Gửi đơn", fg_color=PRIMARY, command=submit).pack(pady=12)

    def _leave_group(self, group_id: int) -> None:
        if not ask_confirm("Rời nhóm", "Bạn chắc chắn muốn rời khỏi nhóm học này?"):
            return
        ok, data = ctrl.leave_group(group_id)
        if not ok:
            show_error("Lỗi", data)
            return
        self._load_groups()

    def _open_manage_group_dialog(self, grp: dict[str, Any]) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title(f"Quản lý nhóm: {grp.get('name', '')}")
        dlg.geometry("560x480")
        dlg.grab_set()

        tabs = ctk.CTkTabview(dlg)
        tabs.pack(fill="both", expand=True, padx=12, pady=12)
        t_req = tabs.add("Đơn chờ duyệt")
        t_mem = tabs.add("Thành viên")

        req_scroll = ctk.CTkScrollableFrame(t_req)
        req_scroll.pack(fill="both", expand=True)
        mem_scroll = ctk.CTkScrollableFrame(t_mem)
        mem_scroll.pack(fill="both", expand=True)

        def reload_all() -> None:
            for ch in req_scroll.winfo_children():
                ch.destroy()
            for ch in mem_scroll.winfo_children():
                ch.destroy()

            ok_r, reqs = ctrl.get_join_requests(grp["group_id"])
            if ok_r and isinstance(reqs, list):
                pending = [r for r in reqs if r["status"] == "Pending"]
                if not pending:
                    ctk.CTkLabel(
                        req_scroll, text="Không có đơn nào đang chờ duyệt.", text_color=TEXT_MUTED
                    ).pack(pady=20)
                for r in pending:
                    row = ctk.CTkFrame(req_scroll, fg_color="#F8FAFC", corner_radius=8)
                    row.pack(fill="x", pady=4, padx=4)
                    ctk.CTkLabel(
                        row,
                        text=f"{r['applicant_name']} ({r['applicant_code']})\nLời nhắn: {r.get('message') or ''}",
                        justify="left",
                        anchor="w",
                    ).pack(side="left", padx=10, pady=8)

                    ctk.CTkButton(
                        row,
                        text="Từ chối",
                        width=70,
                        fg_color=ROSE,
                        command=lambda rid=r["request_id"]: handle_req(rid, "Rejected"),
                    ).pack(side="right", padx=(4, 10))
                    ctk.CTkButton(
                        row,
                        text="Duyệt",
                        width=70,
                        fg_color=EMERALD,
                        command=lambda rid=r["request_id"]: handle_req(rid, "Accepted"),
                    ).pack(side="right", padx=4)

            ok_m, mems = ctrl.get_group_members(grp["group_id"])
            if ok_m and isinstance(mems, list):
                for m in mems:
                    row = ctk.CTkFrame(mem_scroll, fg_color="#F8FAFC", corner_radius=8)
                    row.pack(fill="x", pady=4, padx=4)
                    ctk.CTkLabel(
                        row,
                        text=f"{m['full_name']} ({m['student_code']})  •  [{m['role']}]",
                        anchor="w",
                    ).pack(side="left", padx=10, pady=8)
                    if m["role"] != "Leader":
                        ctk.CTkButton(
                            row,
                            text="Xóa",
                            width=65,
                            fg_color=ROSE,
                            command=lambda uid=m["user_id"]: kick(uid),
                        ).pack(side="right", padx=10)

        def handle_req(rid: int, decision: str) -> None:
            ok, data = ctrl.process_join_request(rid, decision)
            if not ok:
                show_error("Không thể xử lý", data)
                return
            reload_all()
            self._load_groups()

        def kick(uid: int) -> None:
            ok, data = ctrl.remove_member(grp["group_id"], uid)
            if not ok:
                show_error("Lỗi", data)
                return
            reload_all()
            self._load_groups()

        reload_all()

    # ================= TAB 2: TIN TỨC CAMPUS =================
    def _build_campus_tab(self) -> None:
        top = ctk.CTkFrame(self.tab_campus, fg_color="transparent")
        top.pack(fill="x", padx=6, pady=(6, 8))

        for label, val in [
            ("Tất cả", "All"),
            ("Sự kiện", "Event"),
            ("Học bổng", "Scholarship"),
            ("Việc làm", "Job"),
            ("CLB", "Club"),
        ]:
            ctk.CTkButton(
                top,
                text=label,
                width=85,
                fg_color="#E2E8F0",
                text_color=TEXT_PRIMARY,
                hover_color="#CBD5E1",
                command=lambda t=val: self._set_campus_filter(t),
            ).pack(side="left", padx=(0, 6))

        if session_state.is_admin():
            ctk.CTkButton(
                top,
                text="+ Đăng tin Campus",
                width=145,
                fg_color=PRIMARY,
                hover_color=PRIMARY_HOVER,
                command=self._open_create_campus_dialog,
            ).pack(side="right")

        self.campus_scroll = ctk.CTkScrollableFrame(self.tab_campus, fg_color="transparent")
        self.campus_scroll.pack(fill="both", expand=True)

    def _set_campus_filter(self, post_type: str) -> None:
        self._selected_campus_type = post_type
        self._load_campus_posts()

    def _load_campus_posts(self) -> None:
        for ch in self.campus_scroll.winfo_children():
            ch.destroy()

        ok, data = ctrl.list_campus_posts(post_type=self._selected_campus_type)
        if not ok:
            ctk.CTkLabel(self.campus_scroll, text=f"Lỗi tải tin Campus: {data}").pack(pady=20)
            return

        items = data.get("items", [])
        if not items:
            ctk.CTkLabel(
                self.campus_scroll, text="Chưa có bản tin Campus nào.", text_color=TEXT_MUTED
            ).pack(pady=30)
            return

        for item in items:
            card = ctk.CTkFrame(
                self.campus_scroll,
                fg_color=CARD_BG,
                corner_radius=12,
                border_width=1,
                border_color=CARD_BORDER,
            )
            card.pack(fill="x", padx=4, pady=5)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(10, 4))

            ctk.CTkLabel(
                top,
                text=item.get("type", "Event"),
                fg_color=BLUE,
                text_color="#FFFFFF",
                corner_radius=6,
                padx=8,
                pady=2,
                font=ctk.CTkFont(size=11, weight="bold"),
            ).pack(side="left", padx=(0, 8))

            ctk.CTkLabel(
                top,
                text=item.get("title", ""),
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color=TEXT_PRIMARY,
            ).pack(side="left")

            if session_state.is_admin():
                ctk.CTkButton(
                    top,
                    text="Xóa",
                    width=60,
                    height=26,
                    fg_color=ROSE,
                    command=lambda cid=item["campus_id"]: self._delete_campus(cid),
                ).pack(side="right")

            time_str = ""
            if item.get("start_time"):
                time_str = f"Thời gian: {format_iso_dt(item.get('start_time'))}"
                if item.get("end_time"):
                    time_str += f" → {format_iso_dt(item.get('end_time'))}"
            ctk.CTkLabel(
                card,
                text=f"Đăng bởi: {item.get('admin_name', 'Admin')}  •  {format_iso_dt(item.get('created_at'))}  {time_str}",
                font=ctk.CTkFont(size=12),
                text_color=TEXT_MUTED,
                anchor="w",
            ).pack(fill="x", padx=14)

            ctk.CTkLabel(
                card,
                text=item.get("content", ""),
                anchor="w",
                wraplength=740,
                justify="left",
                text_color=TEXT_PRIMARY,
            ).pack(fill="x", padx=14, pady=(4, 12))

    def _open_create_campus_dialog(self) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title("Đăng bản tin Campus mới")
        dlg.geometry("460x360")
        dlg.grab_set()

        ctk.CTkLabel(dlg, text="Loại tin *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 2)
        )
        type_menu = ctk.CTkOptionMenu(
            dlg, values=["Event", "Scholarship", "Job", "Club"]
        )
        type_menu.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Tiêu đề *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(10, 2)
        )
        title_entry = ctk.CTkEntry(dlg, placeholder_text="Nhập tiêu đề sự kiện/học bổng...")
        title_entry.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Nội dung chi tiết *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(10, 2)
        )
        content_box = ctk.CTkTextbox(dlg, height=110)
        content_box.pack(fill="x", padx=16)

        def submit() -> None:
            ok, data = ctrl.create_campus_post(
                post_type=type_menu.get(),
                title=title_entry.get().strip(),
                content=content_box.get("1.0", "end").strip(),
            )
            if not ok:
                show_error("Lỗi đăng tin", data)
                return
            dlg.destroy()
            show_info("Thành công", "Đã phát hành tin Campus và gửi thông báo tới sinh viên.")
            self._load_campus_posts()

        ctk.CTkButton(dlg, text="Đăng tin", fg_color=PRIMARY, command=submit).pack(
            pady=14
        )

    def _delete_campus(self, campus_id: int) -> None:
        if not ask_confirm("Xác nhận", "Xóa bản tin Campus này?"):
            return
        ok, data = ctrl.delete_campus_post(campus_id)
        if not ok:
            show_error("Lỗi", data)
            return
        self._load_campus_posts()

    def refresh_data(self) -> None:
        self._load_subjects()
        self._load_groups()
        self._load_campus_posts()
