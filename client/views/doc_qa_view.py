"""M4 Study Documents & M5 Academic Q&A View (CTkTabview)."""

from tkinter import filedialog
from typing import Any

import customtkinter as ctk

from controllers import doc_qa_client_ctrl as ctrl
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
    SURFACE_BG,
    TEXT_MUTED,
    TEXT_PRIMARY,
    format_iso_dt,
    show_error,
    show_info,
)


class DocQaView(ctk.CTkFrame):
    """Two-tab module for Study Document repository (M4) and Academic Q&A (M5)."""

    def __init__(self, master: Any) -> None:
        super().__init__(master, fg_color=SURFACE_BG)
        self._subjects_map: dict[str, int] = {}

        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=14, pady=12)

        self.tab_docs = self.tabview.add("Kho Tài liệu")
        self.tab_qa = self.tabview.add("Hỏi đáp học thuật")

        self._build_docs_tab()
        self._build_qa_tab()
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
        self.doc_subject_menu.configure(values=options)
        if self.doc_subject_menu.get() not in options:
            self.doc_subject_menu.set("Tất cả môn học")

        self.qa_subject_menu.configure(values=options)
        if self.qa_subject_menu.get() not in options:
            self.qa_subject_menu.set("Tất cả môn học")

    # ================= TAB 1: KHO TÀI LIỆU =================
    def _build_docs_tab(self) -> None:
        top = ctk.CTkFrame(self.tab_docs, fg_color="transparent")
        top.pack(fill="x", padx=6, pady=(6, 8))

        self.doc_search_entry = ctk.CTkEntry(
            top, placeholder_text="Tìm kiếm tài liệu theo tên/mô tả...", width=260
        )
        self.doc_search_entry.pack(side="left", padx=(0, 8))

        self.doc_subject_menu = ctk.CTkOptionMenu(
            top, values=["Tất cả môn học"], width=180
        )
        self.doc_subject_menu.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            top,
            text="Tìm kiếm",
            width=90,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            command=self._load_documents,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            top,
            text="+ Upload Tài liệu",
            width=140,
            fg_color=EMERALD,
            hover_color=EMERALD_HOVER,
            command=self._open_upload_dialog,
        ).pack(side="right")

        self.docs_scroll = ctk.CTkScrollableFrame(self.tab_docs, fg_color="transparent")
        self.docs_scroll.pack(fill="both", expand=True)

    def _load_documents(self) -> None:
        for ch in self.docs_scroll.winfo_children():
            ch.destroy()

        sub_name = self.doc_subject_menu.get()
        subject_id = self._subjects_map.get(sub_name)
        ok, data = ctrl.list_documents(
            q=self.doc_search_entry.get(), subject_id=subject_id
        )
        if not ok:
            ctk.CTkLabel(self.docs_scroll, text=f"Lỗi tải tài liệu: {data}").pack(pady=20)
            return

        items = data.get("items", [])
        if not items:
            ctk.CTkLabel(
                self.docs_scroll,
                text="Chưa có tài liệu nào phù hợp.",
                text_color=TEXT_MUTED,
            ).pack(pady=30)
            return

        for doc in items:
            card = ctk.CTkFrame(
                self.docs_scroll,
                fg_color=CARD_BG,
                corner_radius=12,
                border_width=1,
                border_color=CARD_BORDER,
            )
            card.pack(fill="x", padx=4, pady=5)

            top_row = ctk.CTkFrame(card, fg_color="transparent")
            top_row.pack(fill="x", padx=14, pady=(10, 4))

            ctk.CTkLabel(
                top_row,
                text=f"[{doc.get('doc_type', 'PDF')}] {doc.get('title', '')}",
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color=TEXT_PRIMARY,
            ).pack(side="left")

            ctk.CTkLabel(
                top_row,
                text=f"★ {doc.get('avg_score', 0):.1f}/5 ({doc.get('rating_count', 0)})  •  ⬇ {doc.get('download_count', 0)} lượt tải",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#D97706",
            ).pack(side="right")

            ctk.CTkLabel(
                card,
                text=f"Môn: {doc.get('subject_name', '')}  •  Đăng bởi: {doc.get('uploader_name', '')}  •  {format_iso_dt(doc.get('created_at'))}",
                font=ctk.CTkFont(size=12),
                text_color=TEXT_MUTED,
                anchor="w",
            ).pack(fill="x", padx=14)

            if doc.get("description"):
                ctk.CTkLabel(
                    card,
                    text=doc["description"],
                    anchor="w",
                    wraplength=740,
                    justify="left",
                    text_color=TEXT_PRIMARY,
                ).pack(fill="x", padx=14, pady=(4, 4))

            btn_row = ctk.CTkFrame(card, fg_color="transparent")
            btn_row.pack(fill="x", padx=14, pady=(4, 10))

            ctk.CTkButton(
                btn_row,
                text="Tải về",
                width=95,
                height=30,
                fg_color=BLUE,
                command=lambda d=doc: self._download_doc(d),
            ).pack(side="left", padx=(0, 8))

            ctk.CTkButton(
                btn_row,
                text="Đánh giá 1-5 sao",
                width=130,
                height=30,
                fg_color="#FEF3C7",
                text_color="#92400E",
                hover_color="#FDE68A",
                command=lambda d=doc: self._open_rate_dialog(d),
            ).pack(side="left")

    def _open_upload_dialog(self) -> None:
        if not self._subjects_map:
            show_error("Chưa có môn học", "Không tìm thấy danh sách môn học từ Server.")
            return

        dlg = ctk.CTkToplevel(self)
        dlg.title("Upload Tài liệu học tập (PDF / DOCX <= 20MB)")
        dlg.geometry("480x420")
        dlg.grab_set()

        selected_file = {"path": ""}

        ctk.CTkLabel(dlg, text="Tiêu đề tài liệu *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 2)
        )
        title_entry = ctk.CTkEntry(dlg, placeholder_text="Ví dụ: Slide Chương 3 Socket")
        title_entry.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Môn học *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(10, 2)
        )
        sub_menu = ctk.CTkOptionMenu(dlg, values=list(self._subjects_map.keys()))
        sub_menu.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Mô tả", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(10, 2)
        )
        desc_box = ctk.CTkTextbox(dlg, height=70)
        desc_box.pack(fill="x", padx=16)

        class_only_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            dlg, text="Chỉ chia sẻ trong lớp của tôi", variable=class_only_var
        ).pack(anchor="w", padx=16, pady=8)

        file_lbl = ctk.CTkLabel(dlg, text="Chưa chọn tệp", text_color=TEXT_MUTED)
        file_lbl.pack(anchor="w", padx=16)

        def pick_file() -> None:
            path = filedialog.askopenfilename(
                title="Chọn tài liệu (.pdf hoặc .docx)",
                filetypes=[("Tài liệu học tập", "*.pdf *.docx"), ("All files", "*.*")],
            )
            if path:
                selected_file["path"] = path
                file_lbl.configure(text=path, text_color=TEXT_PRIMARY)

        ctk.CTkButton(dlg, text="Chọn tệp PDF / DOCX...", command=pick_file).pack(
            anchor="w", padx=16, pady=6
        )

        def submit() -> None:
            if not selected_file["path"]:
                show_error("Thiếu tệp", "Vui lòng chọn tệp PDF hoặc DOCX.")
                return
            sub_id = self._subjects_map.get(sub_menu.get())
            if not sub_id:
                return
            class_id = (
                (session_state.current_user or {}).get("class_id")
                if class_only_var.get()
                else None
            )
            ok, data = ctrl.upload_document(
                file_path=selected_file["path"],
                title=title_entry.get().strip(),
                subject_id=sub_id,
                description=desc_box.get("1.0", "end").strip(),
                class_id=class_id,
            )
            if not ok:
                show_error("Upload thất bại", data)
                return
            dlg.destroy()
            show_info("Thành công", "Upload tài liệu thành công!")
            self._load_documents()

        ctk.CTkButton(
            dlg,
            text="Tải lên Server",
            fg_color=EMERALD,
            hover_color=EMERALD_HOVER,
            command=submit,
        ).pack(pady=10)

    def _download_doc(self, doc: dict[str, Any]) -> None:
        ext = ".pdf" if doc.get("doc_type") == "PDF" else ".docx"
        default_name = f"{doc.get('title', 'document')}{ext}"
        save_to = filedialog.asksaveasfilename(
            title="Lưu tài liệu về máy",
            initialfile=default_name,
            defaultextension=ext,
        )
        if not save_to:
            return
        ok, data = ctrl.download_document(doc["document_id"], save_to)
        if not ok:
            show_error("Tải thất bại", data)
            return
        show_info("Đã tải về", f"Đã lưu tài liệu tại:\n{data}")
        self._load_documents()

    def _open_rate_dialog(self, doc: dict[str, Any]) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title(f"Đánh giá: {doc.get('title', '')}")
        dlg.geometry("380x260")
        dlg.grab_set()

        ctk.CTkLabel(dlg, text="Chọn số sao (1 - 5):", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 4)
        )
        score_menu = ctk.CTkOptionMenu(dlg, values=["5", "4", "3", "2", "1"])
        score_menu.set("5")
        score_menu.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Nhận xét:", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(10, 4)
        )
        cmt_box = ctk.CTkTextbox(dlg, height=70)
        cmt_box.pack(fill="x", padx=16)

        def submit() -> None:
            ok, data = ctrl.rate_document(
                doc["document_id"],
                int(score_menu.get()),
                cmt_box.get("1.0", "end").strip(),
            )
            if not ok:
                show_error("Không thể đánh giá", data)
                return
            dlg.destroy()
            show_info("Cảm ơn", "Đã gửi đánh giá tài liệu.")
            self._load_documents()

        ctk.CTkButton(dlg, text="Gửi đánh giá", fg_color=PRIMARY, command=submit).pack(
            pady=12
        )

    # ================= TAB 2: HỎI ĐÁP HỌC THUẬT =================
    def _build_qa_tab(self) -> None:
        top = ctk.CTkFrame(self.tab_qa, fg_color="transparent")
        top.pack(fill="x", padx=6, pady=(6, 8))

        self.qa_search_entry = ctk.CTkEntry(
            top, placeholder_text="Tìm kiếm câu hỏi / tag...", width=260
        )
        self.qa_search_entry.pack(side="left", padx=(0, 8))

        self.qa_subject_menu = ctk.CTkOptionMenu(
            top, values=["Tất cả môn học"], width=180
        )
        self.qa_subject_menu.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            top,
            text="Tìm kiếm",
            width=90,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            command=self._load_questions,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            top,
            text="+ Đặt câu hỏi",
            width=130,
            fg_color=EMERALD,
            hover_color=EMERALD_HOVER,
            command=self._open_ask_dialog,
        ).pack(side="right")

        self.qa_scroll = ctk.CTkScrollableFrame(self.tab_qa, fg_color="transparent")
        self.qa_scroll.pack(fill="both", expand=True)

    def _load_questions(self) -> None:
        for ch in self.qa_scroll.winfo_children():
            ch.destroy()

        sub_name = self.qa_subject_menu.get()
        subject_id = self._subjects_map.get(sub_name)
        ok, data = ctrl.list_questions(
            q=self.qa_search_entry.get(), subject_id=subject_id
        )
        if not ok:
            ctk.CTkLabel(self.qa_scroll, text=f"Lỗi tải câu hỏi: {data}").pack(pady=20)
            return

        items = data.get("items", [])
        if not items:
            ctk.CTkLabel(
                self.qa_scroll,
                text="Chưa có câu hỏi nào.",
                text_color=TEXT_MUTED,
            ).pack(pady=30)
            return

        for q_obj in items:
            card = ctk.CTkFrame(
                self.qa_scroll,
                fg_color=CARD_BG,
                corner_radius=12,
                border_width=1,
                border_color=CARD_BORDER,
            )
            card.pack(fill="x", padx=4, pady=5)

            top_row = ctk.CTkFrame(card, fg_color="transparent")
            top_row.pack(fill="x", padx=14, pady=(10, 4))

            ctk.CTkLabel(
                top_row,
                text=q_obj.get("title", ""),
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color=TEXT_PRIMARY,
                wraplength=560,
                justify="left",
            ).pack(side="left")

            if q_obj.get("accepted_answer_id"):
                ctk.CTkLabel(
                    top_row,
                    text="✔ Đã có đáp án đúng",
                    fg_color=EMERALD,
                    text_color="#FFFFFF",
                    corner_radius=6,
                    padx=8,
                    pady=2,
                    font=ctk.CTkFont(size=11, weight="bold"),
                ).pack(side="right")

            ctk.CTkLabel(
                card,
                text=f"Môn: {q_obj.get('subject_name', '')}  •  {q_obj.get('author_name', '')}  •  {q_obj.get('answer_count', 0)} trả lời",
                font=ctk.CTkFont(size=12),
                text_color=TEXT_MUTED,
                anchor="w",
            ).pack(fill="x", padx=14)

            ctk.CTkLabel(
                card,
                text=q_obj.get("content", ""),
                anchor="w",
                wraplength=740,
                justify="left",
                text_color=TEXT_PRIMARY,
            ).pack(fill="x", padx=14, pady=(4, 6))

            ctk.CTkButton(
                card,
                text="Xem chi tiết & Trả lời",
                width=160,
                height=30,
                fg_color=PRIMARY,
                hover_color=PRIMARY_HOVER,
                command=lambda qid=q_obj["question_id"]: self._open_question_detail(qid),
            ).pack(anchor="w", padx=14, pady=(0, 10))

    def _open_ask_dialog(self) -> None:
        if not self._subjects_map:
            show_error("Chưa có môn học", "Không tải được danh sách môn học.")
            return

        dlg = ctk.CTkToplevel(self)
        dlg.title("Đặt câu hỏi học thuật")
        dlg.geometry("480x380")
        dlg.grab_set()

        ctk.CTkLabel(dlg, text="Môn học *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 2)
        )
        sub_menu = ctk.CTkOptionMenu(dlg, values=list(self._subjects_map.keys()))
        sub_menu.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Tiêu đề câu hỏi *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(10, 2)
        )
        title_entry = ctk.CTkEntry(dlg, placeholder_text="Nhập tiêu đề ngắn gọn")
        title_entry.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Nội dung chi tiết *", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=16, pady=(10, 2)
        )
        content_box = ctk.CTkTextbox(dlg, height=110)
        content_box.pack(fill="x", padx=16)

        ctk.CTkLabel(dlg, text="Tags (cách nhau dấu phẩy)").pack(
            anchor="w", padx=16, pady=(8, 2)
        )
        tags_entry = ctk.CTkEntry(dlg, placeholder_text="tcp,socket,sql")
        tags_entry.pack(fill="x", padx=16)

        def submit() -> None:
            sub_id = self._subjects_map.get(sub_menu.get())
            if not sub_id:
                return
            ok, data = ctrl.create_question(
                subject_id=sub_id,
                title=title_entry.get().strip(),
                content=content_box.get("1.0", "end").strip(),
                tags=tags_entry.get().strip() or None,
            )
            if not ok:
                show_error("Lỗi đăng câu hỏi", data)
                return
            dlg.destroy()
            self._load_questions()

        ctk.CTkButton(
            dlg, text="Đăng câu hỏi", fg_color=EMERALD, hover_color=EMERALD_HOVER, command=submit
        ).pack(pady=12)

    def _open_question_detail(self, question_id: int) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title(f"Chi tiết câu hỏi #{question_id}")
        dlg.geometry("640x560")
        dlg.grab_set()

        header_lbl = ctk.CTkLabel(
            dlg,
            text="Đang tải...",
            font=ctk.CTkFont(size=15, weight="bold"),
            wraplength=590,
            justify="left",
            anchor="w",
        )
        header_lbl.pack(fill="x", padx=16, pady=(14, 4))

        body_lbl = ctk.CTkLabel(
            dlg, text="", wraplength=590, justify="left", anchor="w", text_color=TEXT_PRIMARY
        )
        body_lbl.pack(fill="x", padx=16, pady=(0, 8))

        ans_scroll = ctk.CTkScrollableFrame(dlg)
        ans_scroll.pack(fill="both", expand=True, padx=14, pady=6)

        def render_detail() -> None:
            for ch in ans_scroll.winfo_children():
                ch.destroy()
            ok, q_detail = ctrl.get_question_detail(question_id)
            if not ok:
                show_error("Lỗi", q_detail)
                dlg.destroy()
                return

            header_lbl.configure(text=q_detail.get("title", ""))
            body_lbl.configure(
                text=f"Môn: {q_detail.get('subject_name', '')} • Bởi: {q_detail.get('author_name', '')}\n\n{q_detail.get('content', '')}"
            )

            current_user = session_state.current_user or {}
            can_accept = (
                current_user.get("user_id") == q_detail.get("user_id")
                or current_user.get("role") == "Admin"
            )

            answers = q_detail.get("answers", [])
            if not answers:
                ctk.CTkLabel(
                    ans_scroll, text="Chưa có câu trả lời nào.", text_color=TEXT_MUTED
                ).pack(pady=20)
                return

            for ans in answers:
                is_acc = ans.get("is_accepted", False)
                card = ctk.CTkFrame(
                    ans_scroll,
                    fg_color="#ECFDF5" if is_acc else CARD_BG,
                    border_width=1,
                    border_color=EMERALD if is_acc else CARD_BORDER,
                    corner_radius=10,
                )
                card.pack(fill="x", pady=5)

                top = ctk.CTkFrame(card, fg_color="transparent")
                top.pack(fill="x", padx=12, pady=(8, 2))
                ctk.CTkLabel(
                    top,
                    text=f"{ans.get('author_name', '')} • {format_iso_dt(ans.get('created_at'))}",
                    font=ctk.CTkFont(size=12, weight="bold"),
                    text_color=TEXT_PRIMARY,
                ).pack(side="left")

                if is_acc:
                    ctk.CTkLabel(
                        top,
                        text="✔ Đáp án đúng",
                        fg_color=EMERALD,
                        text_color="#FFFFFF",
                        corner_radius=6,
                        padx=8,
                        pady=2,
                        font=ctk.CTkFont(size=11, weight="bold"),
                    ).pack(side="right")

                ctk.CTkLabel(
                    card,
                    text=ans.get("content", ""),
                    anchor="w",
                    wraplength=560,
                    justify="left",
                ).pack(fill="x", padx=12, pady=4)

                act = ctk.CTkFrame(card, fg_color="transparent")
                act.pack(fill="x", padx=12, pady=(2, 8))

                ctk.CTkButton(
                    act,
                    text=f"▲ Hữu ích ({ans.get('vote_count', 0)})",
                    width=120,
                    height=28,
                    fg_color="#E2E8F0" if not ans.get("has_voted") else PRIMARY,
                    text_color=TEXT_PRIMARY if not ans.get("has_voted") else "#FFFFFF",
                    command=lambda aid=ans["answer_id"]: do_vote(aid),
                ).pack(side="left", padx=(0, 8))

                if can_accept and not is_acc:
                    ctk.CTkButton(
                        act,
                        text="Chốt đáp án đúng",
                        width=140,
                        height=28,
                        fg_color=EMERALD,
                        hover_color=EMERALD_HOVER,
                        command=lambda aid=ans["answer_id"]: do_accept(aid),
                    ).pack(side="left")

        def do_vote(aid: int) -> None:
            ok, data = ctrl.vote_answer(aid)
            if not ok:
                show_error("Thông báo", data)
                return
            render_detail()

        def do_accept(aid: int) -> None:
            ok, data = ctrl.accept_answer(question_id, aid)
            if not ok:
                show_error("Lỗi", data)
                return
            render_detail()
            self._load_questions()

        bottom = ctk.CTkFrame(dlg, fg_color="transparent")
        bottom.pack(fill="x", padx=14, pady=(4, 14))
        ans_box = ctk.CTkTextbox(bottom, height=60)
        ans_box.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def submit_ans() -> None:
            text = ans_box.get("1.0", "end").strip()
            if not text:
                return
            ok, data = ctrl.add_answer(question_id, text)
            if not ok:
                show_error("Lỗi trả lời", data)
                return
            ans_box.delete("1.0", "end")
            render_detail()
            self._load_questions()

        ctk.CTkButton(
            bottom, text="Trả lời", width=95, height=60, fg_color=PRIMARY, command=submit_ans
        ).pack(side="right")

        render_detail()

    def refresh_data(self) -> None:
        self._load_subjects()
        self._load_documents()
        self._load_questions()
