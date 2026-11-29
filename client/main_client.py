"""StudentLife Desktop Client Entrypoint (CustomTkinter MVC)."""

import sys
from pathlib import Path
from typing import Any

import customtkinter as ctk

CLIENT_DIR = Path(__file__).resolve().parent
if str(CLIENT_DIR) not in sys.path:
    sys.path.insert(0, str(CLIENT_DIR))

from controllers.socket_client import socket_client  # noqa: E402
from models.session_state import session_state  # noqa: E402
from views.login_view import LoginView  # noqa: E402
from views.main_window import MainWindow  # noqa: E402
from views.ui_theme import show_info  # noqa: E402


class StudentLifeApp(ctk.CTk):
    """Root desktop window managing LoginView <-> MainWindow lifecycle."""

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title("StudentLife DAU - Mạng xã hội Sinh viên")
        self.geometry("1180x760")
        self.minsize(980, 640)

        self._active_frame: ctk.CTkFrame | None = None
        session_state.on_unauthorized = self._handle_unauthorized

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.show_login()

    def _clear_active_frame(self) -> None:
        if self._active_frame is not None:
            self._active_frame.destroy()
            self._active_frame = None

    def show_login(self) -> None:
        socket_client.stop()
        self._clear_active_frame()
        login = LoginView(self, on_login_success=self.show_main)
        login.pack(fill="both", expand=True)
        self._active_frame = login

    def show_main(self, user: dict[str, Any]) -> None:
        self._clear_active_frame()
        main_win = MainWindow(self, user=user, on_logout=self.show_login)
        main_win.pack(fill="both", expand=True)
        self._active_frame = main_win

    def _handle_unauthorized(self, message: str) -> None:
        def _switch() -> None:
            show_info("Phiên đăng nhập hết hạn", message)
            self.show_login()

        self.after(0, _switch)

    def _on_close(self) -> None:
        socket_client.stop()
        self.destroy()


def main() -> None:
    app = StudentLifeApp()
    app.mainloop()


if __name__ == "__main__":
    main()
