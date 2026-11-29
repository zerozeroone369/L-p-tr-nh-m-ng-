"""Client session state storing JWT token, active user profile, and server URL."""

from dataclasses import dataclass, field
from typing import Any, Callable

from config_client import SERVER_URL


@dataclass
class SessionState:
    server_url: str = SERVER_URL
    access_token: str | None = None
    current_user: dict[str, Any] | None = None
    communities: dict[str, Any] = field(default_factory=dict)
    on_unauthorized: Callable[[str], None] | None = None

    def set_session(self, token: str, user: dict[str, Any]) -> None:
        self.access_token = token
        self.current_user = user
        self.communities = user.get("community") or {}

    def clear_session(self) -> None:
        self.access_token = None
        self.current_user = None
        self.communities = {}

    def is_authenticated(self) -> bool:
        return bool(self.access_token and self.current_user)

    def is_admin(self) -> bool:
        return bool(self.current_user and self.current_user.get("role") == "Admin")

    def set_server_url(self, url: str) -> None:
        cleaned = url.strip().rstrip("/")
        if cleaned:
            self.server_url = cleaned


session_state = SessionState()
