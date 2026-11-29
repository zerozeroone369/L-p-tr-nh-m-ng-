"""Client runtime configuration and server endpoint presets."""

import os

LOCAL_SERVER_URL: str = "http://127.0.0.1:8000"
CLOUD_SERVER_URL: str = "https://studentlife-api.onrender.com"

SERVER_URL: str = os.getenv("STUDENTLIFE_SERVER_URL", LOCAL_SERVER_URL)

SERVER_PRESETS: list[tuple[str, str]] = [
    ("Local (127.0.0.1:8000)", LOCAL_SERVER_URL),
    ("Cloud (Render)", CLOUD_SERVER_URL),
]

REQUEST_TIMEOUT_SECONDS: int = 15
UPLOAD_TIMEOUT_SECONDS: int = 60
