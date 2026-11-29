"""Background Socket.IO Client running in a daemon thread to receive realtime notifications."""

import threading
from typing import Any, Callable

import socketio

from models.session_state import session_state


class SocketClientManager:
    """Manages persistent Socket.IO connection and dispatches events onto Tkinter main thread."""

    def __init__(self) -> None:
        self._sio: socketio.Client | None = None
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._ui_root: Any = None
        self._on_notification: Callable[[dict[str, Any]], None] | None = None
        self._on_status_change: Callable[[bool], None] | None = None

    def start(
        self,
        ui_root: Any,
        on_notification: Callable[[dict[str, Any]], None],
        on_status_change: Callable[[bool], None] | None = None,
    ) -> None:
        self.stop()
        if not session_state.access_token:
            return

        self._ui_root = ui_root
        self._on_notification = on_notification
        self._on_status_change = on_status_change
        self._stop_event.clear()

        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def _dispatch_to_ui(self, fn: Callable[[], None]) -> None:
        if self._ui_root is not None:
            try:
                self._ui_root.after(0, fn)
            except Exception:
                pass

    def _run_loop(self) -> None:
        sio = socketio.Client(
            reconnection=True,
            reconnection_attempts=0,
            reconnection_delay=2,
            reconnection_delay_max=10,
            logger=False,
            engineio_logger=False,
        )
        self._sio = sio

        @sio.event
        def connect():
            if self._on_status_change:
                self._dispatch_to_ui(lambda: self._on_status_change(True))

        @sio.event
        def disconnect():
            if self._on_status_change:
                self._dispatch_to_ui(lambda: self._on_status_change(False))

        @sio.on("new_notification")
        def on_new_notification(data: dict[str, Any]):
            if self._on_notification and isinstance(data, dict):
                self._dispatch_to_ui(lambda payload=data: self._on_notification(payload))

        token = session_state.access_token
        url = session_state.server_url

        while not self._stop_event.is_set():
            try:
                sio.connect(
                    url,
                    auth={"token": token},
                    transports=["websocket", "polling"],
                    wait_timeout=10,
                )
                sio.wait()
                break
            except Exception:
                if self._stop_event.wait(timeout=3.0):
                    break

    def stop(self) -> None:
        self._stop_event.set()
        if self._sio is not None:
            try:
                if self._sio.connected:
                    self._sio.disconnect()
            except Exception:
                pass
            self._sio = None
        self._thread = None


socket_client = SocketClientManager()
