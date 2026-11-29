"""M1 Login & 5-Level Cascading Registration View (CustomTkinter)."""

from typing import Any, Callable

import customtkinter as ctk

from config_client import SERVER_PRESETS
from controllers import feed_admin_client_ctrl as ctrl
from models.session_state import session_state
from views.ui_theme import (
    CARD_BG,
    CARD_BORDER,
    EMERALD,
    PRIMARY,
    PRIMARY_HOVER,
    SURFACE_BG,
    TEXT_MUTED,
    TEXT_PRIMARY,
    show_error,
    show_info,
)


class LoginView(ctk.CTkFrame):
    """Authentication view supporting Login, 5-level cascading Registration, and Server switching."""

    def __init__(
        self,
        master: Any,
        on_login_success: Callable[[dict[str, Any]], None],
    ) -> None:
        super().__init__(master, fg_color=SURFACE_BG)
        self.on_login_success = on_login_success

        # Cascading academic lookup maps: display_name -> id
        self._schools_map: dict[str, int] = {}
        self._faculties_map: dict[str, int] = {}
        self._majors_map: dict[str, int] = {}
        self._courses_map: dict[str, int] = {}
        self._classes_map: dict[str, int] = {}

        self._build_ui()
        self._load_schools()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        wrapper = ctk.CTkFrame(
            self,
            fg_color=CARD_BG,
            corner_radius=16,
            border_width=1,
            border_color=CARD_BORDER,
            width=540,
        )
        wrapper.grid(row=0, column=0, padx=24, pady=24)
        wrapper.grid_columnconfigure(0, weight=1)

        # Header
        ctk.CTkLabel(
            wrapper,
            text="StudentLife DAU",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color=PRIMARY,
        ).pack(pady=(20, 2))
        ctk.CTkLabel(
            wrapper,
            text="Mạng xã hội phục vụ đời sống sinh viên (Client-Server)",
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
        ).pack(pady=(0, 12))

        # Server URL selector bar (Step 3 flexibility)
        srv_frame = ctk.CTkFrame(wrapper, fg_color="#F1F5F9", corner_radius=10)
        srv_frame.pack(fill="x", padx=24, pady=(0, 12))

        ctk.CTkLabel(
            srv_frame,
            text="Server:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=(10, 6), pady=8)

        preset_labels = [label for label, _ in SERVER_PRESETS]
        self.server_preset_menu = ctk.CTkOptionMenu(
            srv_frame,
            values=preset_labels,
            width=165,
            command=self._on_preset_selected,
        )
        self.server_preset_menu.pack(side="left", padx=(0, 6), pady=8)

        self.server_url_entry = ctk.CTkEntry(srv_frame, width=210)
        self.server_url_entry.insert(0, session_state.server_url)
        self.server_url_entry.pack(side="left", fill="x", expand=True, padx=(0, 6), pady=8)

        ctk.CTkButton(
            srv_frame,
            text="Kết nối",
            width=70,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            command=self._apply_server_url,
        ).pack(side="left", padx=(0, 10), pady=8)

        # Tabs: Đăng nhập / Đăng ký
        self.tabview = ctk.CTkTabview(wrapper, width=490, height=440)
        self.tabview.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        tab_login = self.tabview.add("Đăng nhập")
        tab_register = self.tabview.add("Đăng ký")

        # --- TAB ĐĂNG NHẬP ---
        ctk.CTkLabel(
            tab_login,
            text="Email hoặc Mã sinh viên",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=16, pady=(24, 4))
        self.login_email_entry = ctk.CTkEntry(
            tab_login, placeholder_text="Ví dụ: sv01@dau.edu.vn", height=38
        )
        self.login_email_entry.pack(fill="x", padx=16)

        ctk.CTkLabel(
            tab_login,
            text="Mật khẩu",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=16, pady=(16, 4))
        self.login_pass_entry = ctk.CTkEntry(
            tab_login, placeholder_text="Nhập mật khẩu", show="*", height=38
        )
        self.login_pass_entry.pack(fill="x", padx=16)
        self.login_pass_entry.bind("<Return>", lambda _e: self._handle_login())

        self.login_btn = ctk.CTkButton(
            tab_login,
            text="Đăng nhập",
            height=42,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._handle_login,
        )
        self.login_btn.pack(fill="x", padx=16, pady=(24, 12))

        ctk.CTkLabel(
            tab_login,
            text="Tài khoản mẫu: sv01@dau.edu.vn / 123456  |  admin@dau.edu.vn / Admin@123",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_MUTED,
        ).pack(pady=(6, 0))

        # --- TAB ĐĂNG KÝ ---
        reg_scroll = ctk.CTkScrollableFrame(tab_register, fg_color="transparent")
        reg_scroll.pack(fill="both", expand=True, padx=4, pady=4)

        self.reg_code_entry = self._add_labeled_entry(
            reg_scroll, "Mã sinh viên *", "Ví dụ: 2351220099"
        )
        self.reg_name_entry = self._add_labeled_entry(
            reg_scroll, "Họ và tên *", "Ví dụ: Lê Minh Tuấn"
        )
        self.reg_email_entry = self._add_labeled_entry(
            reg_scroll, "Email sinh viên *", "Ví dụ: tuan@dau.edu.vn"
        )
        self.reg_pass_entry = self._add_labeled_entry(
            reg_scroll, "Mật khẩu (>= 6 ký tự) *", "Nhập mật khẩu", show="*"
        )
        self.reg_phone_entry = self._add_labeled_entry(
            reg_scroll, "Số điện thoại", "Không bắt buộc"
        )

        # 5 Cascading Dropdowns: Trường -> Khoa -> Ngành -> Khóa -> Lớp
        self.school_menu = self._add_dropdown(
            reg_scroll, "1. Trường *", ["Đang tải..."], self._on_school_changed
        )
        self.faculty_menu = self._add_dropdown(
            reg_scroll, "2. Khoa *", ["Chọn Trường trước"], self._on_faculty_changed
        )
        self.major_menu = self._add_dropdown(
            reg_scroll, "3. Ngành *", ["Chọn Khoa trước"], self._on_major_changed
        )
        self.course_menu = self._add_dropdown(
            reg_scroll, "4. Khóa *", ["Chọn Ngành trước"], self._on_course_changed
        )
        self.class_menu = self._add_dropdown(
            reg_scroll, "5. Lớp *", ["Chọn Khóa trước"], lambda _v: None
        )

        ctk.CTkButton(
            reg_scroll,
            text="Đăng ký tài khoản",
            height=40,
            fg_color=EMERALD,
            hover_color="#059669",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._handle_register,
        ).pack(fill="x", padx=8, pady=(14, 10))

    def _add_labeled_entry(
        self, parent: Any, label: str, placeholder: str, show: str = ""
    ) -> ctk.CTkEntry:
        ctk.CTkLabel(
            parent,
            text=label,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=8, pady=(8, 2))
        entry = ctk.CTkEntry(parent, placeholder_text=placeholder, show=show, height=34)
        entry.pack(fill="x", padx=8)
        return entry

    def _add_dropdown(
        self,
        parent: Any,
        label: str,
        values: list[str],
        command: Callable[[str], None],
    ) -> ctk.CTkOptionMenu:
        ctk.CTkLabel(
            parent,
            text=label,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=8, pady=(8, 2))
        menu = ctk.CTkOptionMenu(parent, values=values, command=command)
        menu.pack(fill="x", padx=8)
        return menu

    def _on_preset_selected(self, label: str) -> None:
        for preset_label, url in SERVER_PRESETS:
            if preset_label == label:
                self.server_url_entry.delete(0, "end")
                self.server_url_entry.insert(0, url)
                self._apply_server_url()
                break

    def _apply_server_url(self) -> None:
        url = self.server_url_entry.get().strip()
        if not url:
            show_error("Lỗi", "Vui lòng nhập URL của Server.")
            return
        session_state.set_server_url(url)
        self._load_schools()

    def _load_schools(self) -> None:
        ok, data = ctrl.get_schools()
        if not ok or not isinstance(data, list):
            self._schools_map = {}
            self.school_menu.configure(values=["Chưa kết nối được Server"])
            self.school_menu.set("Chưa kết nối được Server")
            return
        if not data:
            self._schools_map = {}
            self.school_menu.configure(values=["Chưa có dữ liệu Trường"])
            self.school_menu.set("Chưa có dữ liệu Trường")
            return

        self._schools_map = {item["name"]: item["school_id"] for item in data}
        names = list(self._schools_map.keys())
        self.school_menu.configure(values=names)
        self.school_menu.set(names[0])
        self._on_school_changed(names[0])

    def _on_school_changed(self, school_name: str) -> None:
        school_id = self._schools_map.get(school_name)
        if not school_id:
            return
        ok, data = ctrl.get_faculties(school_id)
        if not ok or not data:
            self._faculties_map = {}
            self.faculty_menu.configure(values=["Không có Khoa"])
            self.faculty_menu.set("Không có Khoa")
            return
        self._faculties_map = {item["name"]: item["faculty_id"] for item in data}
        names = list(self._faculties_map.keys())
        self.faculty_menu.configure(values=names)
        self.faculty_menu.set(names[0])
        self._on_faculty_changed(names[0])

    def _on_faculty_changed(self, faculty_name: str) -> None:
        faculty_id = self._faculties_map.get(faculty_name)
        if not faculty_id:
            return
        ok, data = ctrl.get_majors(faculty_id)
        if not ok or not data:
            self._majors_map = {}
            self.major_menu.configure(values=["Không có Ngành"])
            self.major_menu.set("Không có Ngành")
            return
        self._majors_map = {item["name"]: item["major_id"] for item in data}
        names = list(self._majors_map.keys())
        self.major_menu.configure(values=names)
        self.major_menu.set(names[0])
        self._on_major_changed(names[0])

    def _on_major_changed(self, major_name: str) -> None:
        major_id = self._majors_map.get(major_name)
        if not major_id:
            return
        ok, data = ctrl.get_courses(major_id)
        if not ok or not data:
            self._courses_map = {}
            self.course_menu.configure(values=["Không có Khóa"])
            self.course_menu.set("Không có Khóa")
            return
        self._courses_map = {item["name"]: item["course_id"] for item in data}
        names = list(self._courses_map.keys())
        self.course_menu.configure(values=names)
        self.course_menu.set(names[0])
        self._on_course_changed(names[0])

    def _on_course_changed(self, course_name: str) -> None:
        course_id = self._courses_map.get(course_name)
        if not course_id:
            return
        ok, data = ctrl.get_classes(course_id)
        if not ok or not data:
            self._classes_map = {}
            self.class_menu.configure(values=["Không có Lớp"])
            self.class_menu.set("Không có Lớp")
            return
        self._classes_map = {item["name"]: item["class_id"] for item in data}
        names = list(self._classes_map.keys())
        self.class_menu.configure(values=names)
        self.class_menu.set(names[0])

    def _handle_login(self) -> None:
        session_state.set_server_url(self.server_url_entry.get())
        email = self.login_email_entry.get().strip()
        password = self.login_pass_entry.get()
        if not email or not password:
            show_error("Thiếu thông tin", "Vui lòng nhập email/mã SV và mật khẩu.")
            return

        ok, data = ctrl.login(email, password)
        if not ok:
            show_error("Đăng nhập thất bại", data)
            return

        session_state.set_session(data["access_token"], data["user"])
        self.on_login_success(data["user"])

    def _handle_register(self) -> None:
        session_state.set_server_url(self.server_url_entry.get())
        class_id = self._classes_map.get(self.class_menu.get())
        if not class_id:
            show_error("Thiếu thông tin", "Vui lòng chọn đầy đủ Trường -> Khoa -> Ngành -> Khóa -> Lớp.")
            return

        payload = {
            "student_code": self.reg_code_entry.get().strip(),
            "full_name": self.reg_name_entry.get().strip(),
            "email": self.reg_email_entry.get().strip(),
            "password": self.reg_pass_entry.get(),
            "phone": self.reg_phone_entry.get().strip() or None,
            "class_id": class_id,
        }
        ok, data = ctrl.register(payload)
        if not ok:
            show_error("Đăng ký thất bại", data)
            return

        show_info("Thành công", "Đăng ký tài khoản thành công! Đang đăng nhập vào hệ thống...")
        session_state.set_session(data["access_token"], data["user"])
        self.on_login_success(data["user"])
