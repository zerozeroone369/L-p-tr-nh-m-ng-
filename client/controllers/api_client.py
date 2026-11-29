"""HTTP REST Client wrapper with automatic Bearer JWT injection and NFR network error handling."""

from pathlib import Path
from typing import Any

import requests

from config_client import REQUEST_TIMEOUT_SECONDS, UPLOAD_TIMEOUT_SECONDS
from models.session_state import session_state


class ApiClient:
    """Thread-safe requests wrapper returning normalized (success, data_or_error_msg)."""

    def _headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if session_state.access_token:
            headers["Authorization"] = f"Bearer {session_state.access_token}"
        return headers

    def _url(self, path: str) -> str:
        base = session_state.server_url.rstrip("/")
        rel = path if path.startswith("/") else f"/{path}"
        return f"{base}{rel}"

    def _extract_error(self, resp: requests.Response) -> str:
        try:
            body = resp.json()
            if isinstance(body, dict):
                detail = body.get("detail") or body.get("message")
                if isinstance(detail, list):
                    return "; ".join(str(item.get("msg", item)) for item in detail)
                if detail:
                    return str(detail)
        except ValueError:
            pass
        return f"Lỗi máy chủ (HTTP {resp.status_code})"

    def _handle_response(
        self, resp: requests.Response, trigger_auth_redirect: bool = True
    ) -> tuple[bool, Any]:
        if 200 <= resp.status_code < 300:
            if not resp.content:
                return True, {}
            try:
                return True, resp.json()
            except ValueError:
                return True, resp.text

        err_msg = self._extract_error(resp)
        if resp.status_code == 401:
            if trigger_auth_redirect and session_state.is_authenticated():
                session_state.clear_session()
                if session_state.on_unauthorized:
                    session_state.on_unauthorized(
                        "Phiên đăng nhập đã hết hạn hoặc không hợp lệ. Vui lòng đăng nhập lại."
                    )
            return False, err_msg
        if resp.status_code == 403:
            return False, f"Không đủ quyền truy cập: {err_msg}"
        if resp.status_code >= 500:
            return False, f"Lỗi hệ thống phía Server ({resp.status_code}): {err_msg}"
        return False, err_msg

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        timeout: int = REQUEST_TIMEOUT_SECONDS,
        trigger_auth_redirect: bool = True,
    ) -> tuple[bool, Any]:
        try:
            resp = requests.request(
                method=method,
                url=self._url(path),
                headers=self._headers(),
                params=params,
                json=json_body,
                timeout=timeout,
            )
            return self._handle_response(resp, trigger_auth_redirect=trigger_auth_redirect)
        except requests.exceptions.ConnectionError:
            return (
                False,
                f"Không thể kết nối tới Server ({session_state.server_url}). Vui lòng kiểm tra mạng hoặc khởi chạy Server.",
            )
        except requests.exceptions.Timeout:
            return False, "Kết nối quá thời gian chờ (Timeout). Vui lòng thử lại."
        except requests.exceptions.RequestException as exc:
            return False, f"Lỗi kết nối mạng: {exc}"

    def get(
        self, path: str, params: dict[str, Any] | None = None
    ) -> tuple[bool, Any]:
        return self._request("GET", path, params=params)

    def post(
        self,
        path: str,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        trigger_auth_redirect: bool = True,
    ) -> tuple[bool, Any]:
        return self._request(
            "POST",
            path,
            params=params,
            json_body=json_body,
            trigger_auth_redirect=trigger_auth_redirect,
        )

    def put(
        self,
        path: str,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> tuple[bool, Any]:
        return self._request("PUT", path, params=params, json_body=json_body)

    def delete(
        self, path: str, params: dict[str, Any] | None = None
    ) -> tuple[bool, Any]:
        return self._request("DELETE", path, params=params)

    def upload_file(
        self,
        path: str,
        file_path: str,
        form_data: dict[str, Any],
    ) -> tuple[bool, Any]:
        p = Path(file_path)
        if not p.is_file():
            return False, "Không tìm thấy tệp trên máy tính."
        ext = p.suffix.lower()
        mime = (
            "application/pdf"
            if ext == ".pdf"
            else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            if ext == ".docx"
            else "application/octet-stream"
        )
        try:
            with p.open("rb") as fh:
                files = {"file": (p.name, fh, mime)}
                resp = requests.post(
                    self._url(path),
                    headers=self._headers(),
                    data=form_data,
                    files=files,
                    timeout=UPLOAD_TIMEOUT_SECONDS,
                )
            return self._handle_response(resp)
        except requests.exceptions.ConnectionError:
            return False, "Mất kết nối tới Server khi đang tải tệp lên."
        except requests.exceptions.Timeout:
            return False, "Tải tệp lên quá thời gian chờ (Timeout)."
        except OSError as exc:
            return False, f"Không thể đọc tệp cục bộ: {exc}"
        except requests.exceptions.RequestException as exc:
            return False, f"Lỗi truyền tải tệp: {exc}"

    def download_file(self, path: str, save_to: str) -> tuple[bool, Any]:
        try:
            with requests.get(
                self._url(path),
                headers=self._headers(),
                stream=True,
                timeout=UPLOAD_TIMEOUT_SECONDS,
            ) as resp:
                if resp.status_code != 200:
                    return self._handle_response(resp)
                target = Path(save_to)
                with target.open("wb") as out:
                    for chunk in resp.iter_content(chunk_size=65536):
                        if chunk:
                            out.write(chunk)
            return True, str(save_to)
        except requests.exceptions.ConnectionError:
            return False, "Mất kết nối tới Server khi đang tải tài liệu."
        except requests.exceptions.Timeout:
            return False, "Tải tài liệu quá thời gian chờ."
        except OSError as exc:
            return False, f"Lỗi lưu tệp xuống máy: {exc}"
        except requests.exceptions.RequestException as exc:
            return False, f"Lỗi tải xuống: {exc}"


api_client = ApiClient()
