"""Comprehensive automated integration suite covering TC-01 through TC-25."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import pytest
import requests
import socketio

SERVER_DIR = Path(__file__).resolve().parents[1]
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from seed import seed_database  # noqa: E402

TC_NAMES: dict[str, str] = {
    "TC-01": "Đăng ký tài khoản với email và mã SV mới",
    "TC-02": "Đăng ký trùng email đã tồn tại",
    "TC-03": "Đăng nhập đúng thông tin nhận JWT hợp lệ",
    "TC-04": "Đăng nhập khi tài khoản bị Admin khóa (Locked)",
    "TC-05": "Gọi API cần xác thực khi thiếu hoặc sai token",
    "TC-06": "Lấy danh mục nối tiếp Trường -> Khoa -> Ngành -> Khóa -> Lớp",
    "TC-07": "GET /communities/me trả về đúng 5 cấp cộng đồng",
    "TC-08": "Đăng bài viết đúng phạm vi Class của user",
    "TC-09": "Tài khoản B sửa bài của tài khoản A bị từ chối (403)",
    "TC-10": "Thích bài viết 2 lần bị chặn trùng lặp UNIQUE",
    "TC-11": "Tài khoản B bình luận bài A tạo Notification cho A",
    "TC-12": "Upload tệp .pdf giả lập dưới 20 MB thành công",
    "TC-13": "Upload tệp sai định dạng (.exe/.txt) hoặc > 20 MB bị từ chối",
    "TC-14": "Đánh giá cùng một tài liệu 2 lần bị chặn (400)",
    "TC-15": "Đặt câu hỏi và tài khoản khác trả lời gửi thông báo cho chủ câu hỏi",
    "TC-16": "Vote cùng một câu trả lời 2 lần bị chặn (400)",
    "TC-17": "Người không phải chủ câu hỏi/Admin chốt đáp án bị từ chối (403)",
    "TC-18": "Tạo nhóm học max_members=2 và gửi đơn xin tham gia (Pending)",
    "TC-19": "Leader duyệt đơn khi nhóm đã đủ max_members bị từ chối (400)",
    "TC-20": "Tài khoản Student gọi POST /admin/campus bị từ chối (403)",
    "TC-21": "GET /feed ưu tiên đúng thứ tự Lớp -> Khóa -> Khoa -> Trường",
    "TC-22": "Kết nối Socket.IO không kèm JWT hợp lệ bị từ chối",
    "TC-23": "Socket.IO nhận realtime event new_notification khi có bình luận",
    "TC-24": "Admin khóa tài khoản user đổi status=Locked và ghi AdminLogs",
    "TC-25": "Tài khoản Student gọi GET /admin/users bị từ chối (403)",
}

RESULTS: list[tuple[str, str, str]] = []


def record_result(tc_id: str, fn) -> None:
    try:
        fn()
        RESULTS.append((tc_id, TC_NAMES[tc_id], "Đạt"))
    except Exception:
        RESULTS.append((tc_id, TC_NAMES[tc_id], "Lỗi"))
        raise


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_for_server(base_url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = requests.get(f"{base_url}/health", timeout=1.5)
            if r.status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Server did not become healthy at {base_url} within {timeout}s")


@pytest.fixture(scope="session")
def server_ctx():
    """Start live uvicorn server against PostgreSQL (or reuse TEST_SERVER_URL)."""
    external_url = os.getenv("TEST_SERVER_URL")
    proc: subprocess.Popen | None = None

    seed_database()

    server_log_file = None
    if external_url:
        base_url = external_url.rstrip("/")
    else:
        port = _find_free_port()
        base_url = f"http://127.0.0.1:{port}"
        env = os.environ.copy()
        server_log_path = SERVER_DIR / "tests" / ".test_server.log"
        server_log_file = server_log_path.open("w", encoding="utf-8")
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
            ],
            cwd=str(SERVER_DIR),
            env=env,
            stdout=server_log_file,
            stderr=subprocess.STDOUT,
        )

    try:
        _wait_for_server(base_url)
        run_tag = uuid.uuid4().hex[:8]
        state: dict[str, Any] = {"base_url": base_url, "run_tag": run_tag}
        yield state
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        if server_log_file is not None:
            server_log_file.close()
        _print_summary_report()


def _print_summary_report() -> None:
    if not RESULTS:
        return
    print("\n\n=== BÁO CÁO TỔNG KẾT 25 TEST CASE (TC-01 ĐẾN TC-25) ===")
    print(f"{'Mã TC':<8} | {'Tên tình huống':<65} | {'Trạng thái'}")
    print("-" * 92)
    passed = 0
    for tc_id, title, status_txt in RESULTS:
        if status_txt == "Đạt":
            passed += 1
        print(f"{tc_id:<8} | {title:<65} | {status_txt}")
    print("-" * 92)
    print(f"Tổng kết: {passed}/{len(RESULTS)} Đạt\n")


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_tc_01_register_new_student(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        tag = server_ctx["run_tag"]
        classes = requests.get(f"{base}/academic/classes/1", timeout=5).json()
        class_id = classes[0]["class_id"]

        # Create User A (Class 1 - 23CT1)
        email_a = f"sva_{tag}@dau.edu.vn"
        code_a = f"SVA{tag.upper()}"
        r = requests.post(
            f"{base}/auth/register",
            json={
                "student_code": code_a,
                "email": email_a,
                "password": "Password123",
                "full_name": "Sinh viên A",
                "class_id": class_id,
            },
            timeout=5,
        )
        assert r.status_code in (200, 201), r.text
        body = r.json()
        assert body["user"]["email"] == email_a
        assert body["access_token"]

        # Create User B (also Class 1 so B can comment on A's Class post) and User C
        email_b = f"svb_{tag}@dau.edu.vn"
        r_b = requests.post(
            f"{base}/auth/register",
            json={
                "student_code": f"SVB{tag.upper()}",
                "email": email_b,
                "password": "Password123",
                "full_name": "Sinh viên B",
                "class_id": class_id,
            },
            timeout=5,
        )
        assert r_b.status_code in (200, 201), r_b.text

        email_c = f"svc_{tag}@dau.edu.vn"
        r_c = requests.post(
            f"{base}/auth/register",
            json={
                "student_code": f"SVC{tag.upper()}",
                "email": email_c,
                "password": "Password123",
                "full_name": "Sinh viên C",
                "class_id": class_id,
            },
            timeout=5,
        )
        assert r_c.status_code in (200, 201), r_c.text

        server_ctx["email_a"] = email_a
        server_ctx["pass_a"] = "Password123"
        server_ctx["user_a"] = body["user"]
        server_ctx["token_a"] = body["access_token"]

        server_ctx["user_b"] = r_b.json()["user"]
        server_ctx["token_b"] = r_b.json()["access_token"]

        server_ctx["user_c"] = r_c.json()["user"]
        server_ctx["token_c"] = r_c.json()["access_token"]

        # Admin login
        r_adm = requests.post(
            f"{base}/auth/login",
            json={"email": "admin@dau.edu.vn", "password": "Admin@123"},
            timeout=5,
        )
        assert r_adm.status_code == 200, r_adm.text
        server_ctx["token_admin"] = r_adm.json()["access_token"]

    record_result("TC-01", run)


def test_tc_02_register_duplicate_email(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        r = requests.post(
            f"{base}/auth/register",
            json={
                "student_code": f"DUP{server_ctx['run_tag'].upper()}",
                "email": server_ctx["email_a"],
                "password": "Password123",
                "full_name": "Trùng Email",
                "class_id": 1,
            },
            timeout=5,
        )
        assert r.status_code == 400, r.text

    record_result("TC-02", run)


def test_tc_03_login_valid_jwt(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        r = requests.post(
            f"{base}/auth/login",
            json={"email": server_ctx["email_a"], "password": server_ctx["pass_a"]},
            timeout=5,
        )
        assert r.status_code == 200, r.text
        token = r.json()["access_token"]
        assert len(token.split(".")) == 3
        me = requests.get(f"{base}/auth/me", headers=_auth_header(token), timeout=5)
        assert me.status_code == 200
        assert me.json()["email"] == server_ctx["email_a"]
        server_ctx["token_a"] = token

    record_result("TC-03", run)


def test_tc_04_login_locked_user_rejected(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        tag = server_ctx["run_tag"]
        email_lock = f"lock_{tag}@dau.edu.vn"
        reg = requests.post(
            f"{base}/auth/register",
            json={
                "student_code": f"LCK{tag.upper()}",
                "email": email_lock,
                "password": "Password123",
                "full_name": "Tài khoản sẽ khóa",
                "class_id": 1,
            },
            timeout=5,
        )
        assert reg.status_code in (200, 201)
        uid_lock = reg.json()["user"]["user_id"]
        server_ctx["lock_target_id"] = uid_lock

        lock_res = requests.put(
            f"{base}/admin/users/{uid_lock}/status",
            headers=_auth_header(server_ctx["token_admin"]),
            json={"status": "Locked"},
            timeout=5,
        )
        assert lock_res.status_code == 200

        login_res = requests.post(
            f"{base}/auth/login",
            json={"email": email_lock, "password": "Password123"},
            timeout=5,
        )
        assert login_res.status_code in (401, 403), login_res.text

    record_result("TC-04", run)


def test_tc_05_missing_or_invalid_token_401(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        r_no_token = requests.get(f"{base}/auth/me", timeout=5)
        assert r_no_token.status_code == 401
        r_bad_token = requests.get(
            f"{base}/auth/me", headers=_auth_header("invalid.jwt.token"), timeout=5
        )
        assert r_bad_token.status_code == 401

    record_result("TC-05", run)


def test_tc_06_academic_cascading_endpoints(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        schools = requests.get(f"{base}/academic/schools", timeout=5).json()
        assert len(schools) >= 1
        sid = schools[0]["school_id"]

        faculties = requests.get(f"{base}/academic/faculties/{sid}", timeout=5).json()
        assert len(faculties) >= 1
        fid = faculties[0]["faculty_id"]

        majors = requests.get(f"{base}/academic/majors/{fid}", timeout=5).json()
        assert len(majors) >= 1
        mid = majors[0]["major_id"]

        courses = requests.get(f"{base}/academic/courses/{mid}", timeout=5).json()
        assert len(courses) >= 1
        cid = courses[0]["course_id"]

        classes = requests.get(f"{base}/academic/classes/{cid}", timeout=5).json()
        assert any(c["name"] == "23CT1" for c in classes)

    record_result("TC-06", run)


def test_tc_07_communities_me_5_levels(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        r = requests.get(
            f"{base}/communities/me",
            headers=_auth_header(server_ctx["token_a"]),
            timeout=5,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        for level in ("school", "faculty", "major", "course", "class"):
            assert data[level] is not None
            assert data["scopes"][level.capitalize()]

        server_ctx["scopes_a"] = data["scopes"]

    record_result("TC-07", run)


def test_tc_08_create_post_class_scope(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        class_id = server_ctx["scopes_a"]["Class"]
        r = requests.post(
            f"{base}/posts",
            headers=_auth_header(server_ctx["token_a"]),
            json={
                "scope_type": "Class",
                "scope_id": class_id,
                "content": f"Bài viết lớp TC-08 ({server_ctx['run_tag']})",
                "category": "Thảo luận",
            },
            timeout=5,
        )
        assert r.status_code in (200, 201), r.text
        post = r.json()
        assert post["scope_type"] == "Class"
        assert post["scope_id"] == class_id
        server_ctx["post_a_id"] = post["post_id"]

        list_r = requests.get(
            f"{base}/posts",
            headers=_auth_header(server_ctx["token_a"]),
            params={"scope_type": "Class", "scope_id": class_id},
            timeout=5,
        )
        assert list_r.status_code == 200
        assert any(p["post_id"] == post["post_id"] for p in list_r.json()["items"])

    record_result("TC-08", run)


def test_tc_09_user_b_cannot_edit_post_a(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        r = requests.put(
            f"{base}/posts/{server_ctx['post_a_id']}",
            headers=_auth_header(server_ctx["token_b"]),
            json={"content": "Cố tình sửa bài người khác"},
            timeout=5,
        )
        assert r.status_code == 403, r.text

    record_result("TC-09", run)


def test_tc_10_duplicate_reaction_blocked(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        pid = server_ctx["post_a_id"]
        r1 = requests.post(
            f"{base}/posts/{pid}/reactions",
            headers=_auth_header(server_ctx["token_b"]),
            json={"type": "Like"},
            timeout=5,
        )
        assert r1.status_code == 200, r1.text
        assert r1.json()["reaction_count"] == 1

        r2 = requests.post(
            f"{base}/posts/{pid}/reactions",
            headers=_auth_header(server_ctx["token_b"]),
            json={"type": "Like"},
            timeout=5,
        )
        assert r2.status_code == 400, r2.text

    record_result("TC-10", run)


def test_tc_11_comment_creates_notification(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        pid = server_ctx["post_a_id"]
        r = requests.post(
            f"{base}/posts/{pid}/comments",
            headers=_auth_header(server_ctx["token_b"]),
            json={"content": "Bình luận kiểm tra TC-11"},
            timeout=5,
        )
        assert r.status_code in (200, 201), r.text

        notifs = requests.get(
            f"{base}/notifications",
            headers=_auth_header(server_ctx["token_a"]),
            timeout=5,
        )
        assert notifs.status_code == 200
        assert any(
            n["type"] == "COMMENT" and n["ref_id"] == pid for n in notifs.json()["items"]
        )

    record_result("TC-11", run)


def test_tc_12_upload_valid_pdf(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        subs = requests.get(
            f"{base}/subjects", headers=_auth_header(server_ctx["token_a"]), timeout=5
        ).json()
        sub_id = subs[0]["subject_id"]
        server_ctx["subject_id"] = sub_id

        pdf_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"
        r = requests.post(
            f"{base}/documents/upload",
            headers=_auth_header(server_ctx["token_a"]),
            data={
                "title": f"Tai lieu Mang {server_ctx['run_tag']}",
                "subject_id": str(sub_id),
                "description": "Tài liệu test TC-12",
            },
            files={"file": ("lecture_test.pdf", pdf_bytes, "application/pdf")},
            timeout=10,
        )
        assert r.status_code in (200, 201), r.text
        doc = r.json()
        assert doc["doc_type"] == "PDF"
        server_ctx["doc_id"] = doc["document_id"]

    record_result("TC-12", run)


def test_tc_13_reject_invalid_or_oversized_upload(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        sub_id = server_ctx["subject_id"]

        # 1. Wrong extension (.exe)
        r_exe = requests.post(
            f"{base}/documents/upload",
            headers=_auth_header(server_ctx["token_a"]),
            data={"title": "Virus", "subject_id": str(sub_id)},
            files={"file": ("malware.exe", b"MZ...", "application/x-msdownload")},
            timeout=10,
        )
        assert r_exe.status_code == 400, r_exe.text

        # 2. Wrong extension (.txt)
        r_txt = requests.post(
            f"{base}/documents/upload",
            headers=_auth_header(server_ctx["token_a"]),
            data={"title": "Text", "subject_id": str(sub_id)},
            files={"file": ("notes.txt", b"hello", "text/plain")},
            timeout=10,
        )
        assert r_txt.status_code == 400, r_txt.text

        # 3. Oversized > 20 MB
        oversized = b"%PDF-1.4\n" + (b"0" * (20 * 1024 * 1024 + 1024))
        r_big = requests.post(
            f"{base}/documents/upload",
            headers=_auth_header(server_ctx["token_a"]),
            data={"title": "Too Big", "subject_id": str(sub_id)},
            files={"file": ("huge.pdf", oversized, "application/pdf")},
            timeout=20,
        )
        assert r_big.status_code == 400, r_big.text

    record_result("TC-13", run)


def test_tc_14_duplicate_document_rating_blocked(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        doc_id = server_ctx["doc_id"]
        r1 = requests.post(
            f"{base}/documents/{doc_id}/rate",
            headers=_auth_header(server_ctx["token_b"]),
            json={"score": 5, "comment": "Rất hay"},
            timeout=5,
        )
        assert r1.status_code == 200, r1.text

        r2 = requests.post(
            f"{base}/documents/{doc_id}/rate",
            headers=_auth_header(server_ctx["token_b"]),
            json={"score": 4, "comment": "Đánh giá lần 2"},
            timeout=5,
        )
        assert r2.status_code == 400, r2.text

    record_result("TC-14", run)


def test_tc_15_question_answer_notifies_owner(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        q_res = requests.post(
            f"{base}/questions",
            headers=_auth_header(server_ctx["token_a"]),
            json={
                "subject_id": server_ctx["subject_id"],
                "title": f"Hỏi TCP Handshake {server_ctx['run_tag']}",
                "content": "3-way handshake hoạt động ra sao?",
                "tags": "tcp,network",
            },
            timeout=5,
        )
        assert q_res.status_code in (200, 201), q_res.text
        qid = q_res.json()["question_id"]
        server_ctx["question_id"] = qid

        a_res = requests.post(
            f"{base}/questions/{qid}/answers",
            headers=_auth_header(server_ctx["token_b"]),
            json={"content": "Gồm 3 bước SYN, SYN-ACK và ACK."},
            timeout=5,
        )
        assert a_res.status_code in (200, 201), a_res.text
        server_ctx["answer_id"] = a_res.json()["answer_id"]

        notifs = requests.get(
            f"{base}/notifications",
            headers=_auth_header(server_ctx["token_a"]),
            timeout=5,
        ).json()
        assert any(n["type"] == "ANSWER" and n["ref_id"] == qid for n in notifs["items"])

    record_result("TC-15", run)


def test_tc_16_duplicate_vote_blocked(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        aid = server_ctx["answer_id"]
        r1 = requests.post(
            f"{base}/answers/{aid}/vote",
            headers=_auth_header(server_ctx["token_a"]),
            timeout=5,
        )
        assert r1.status_code == 200, r1.text

        r2 = requests.post(
            f"{base}/answers/{aid}/vote",
            headers=_auth_header(server_ctx["token_a"]),
            timeout=5,
        )
        assert r2.status_code == 400, r2.text

    record_result("TC-16", run)


def test_tc_17_non_owner_cannot_accept_answer(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        qid = server_ctx["question_id"]
        aid = server_ctx["answer_id"]
        r_forbidden = requests.put(
            f"{base}/questions/{qid}/accept/{aid}",
            headers=_auth_header(server_ctx["token_c"]),
            timeout=5,
        )
        assert r_forbidden.status_code == 403, r_forbidden.text

        r_ok = requests.put(
            f"{base}/questions/{qid}/accept/{aid}",
            headers=_auth_header(server_ctx["token_a"]),
            timeout=5,
        )
        assert r_ok.status_code == 200
        assert r_ok.json()["is_accepted"] is True

    record_result("TC-17", run)


def test_tc_18_create_group_and_pending_join(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        g_res = requests.post(
            f"{base}/groups",
            headers=_auth_header(server_ctx["token_a"]),
            json={
                "name": f"Nhóm 2 người {server_ctx['run_tag']}",
                "subject_id": server_ctx["subject_id"],
                "goal": "Test sĩ số",
                "schedule": "Thứ 5",
                "location": "Phòng 301",
                "max_members": 2,
            },
            timeout=5,
        )
        assert g_res.status_code in (200, 201), g_res.text
        gid = g_res.json()["group_id"]
        server_ctx["group_id"] = gid

        j_b = requests.post(
            f"{base}/groups/{gid}/join",
            headers=_auth_header(server_ctx["token_b"]),
            json={"message": "Cho B vào với"},
            timeout=5,
        )
        assert j_b.status_code in (200, 201), j_b.text
        assert j_b.json()["status"] == "Pending"
        server_ctx["req_b_id"] = j_b.json()["request_id"]

        j_c = requests.post(
            f"{base}/groups/{gid}/join",
            headers=_auth_header(server_ctx["token_c"]),
            json={"message": "Cho C vào với"},
            timeout=5,
        )
        assert j_c.status_code in (200, 201), j_c.text
        server_ctx["req_c_id"] = j_c.json()["request_id"]

    record_result("TC-18", run)


def test_tc_19_leader_reject_accept_when_group_full(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        # Approve User B -> group becomes 2/2 (full)
        ok_b = requests.put(
            f"{base}/groups/requests/{server_ctx['req_b_id']}",
            headers=_auth_header(server_ctx["token_a"]),
            json={"status": "Accepted"},
            timeout=5,
        )
        assert ok_b.status_code == 200, ok_b.text

        # Approve User C when group already reached max_members=2 -> 400
        fail_c = requests.put(
            f"{base}/groups/requests/{server_ctx['req_c_id']}",
            headers=_auth_header(server_ctx["token_a"]),
            json={"status": "Accepted"},
            timeout=5,
        )
        assert fail_c.status_code == 400, fail_c.text

    record_result("TC-19", run)


def test_tc_20_student_cannot_post_admin_campus(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        r = requests.post(
            f"{base}/admin/campus",
            headers=_auth_header(server_ctx["token_a"]),
            json={
                "type": "Event",
                "title": "Fake Event",
                "content": "Student should be forbidden",
            },
            timeout=5,
        )
        assert r.status_code == 403, r.text

    record_result("TC-20", run)


def test_tc_21_smart_feed_priority_order_and_pagination(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        scopes = server_ctx["scopes_a"]
        # Create posts across School, Faculty, Course, Class (in reverse priority order)
        for stype in ("School", "Faculty", "Course", "Class"):
            resp = requests.post(
                f"{base}/posts",
                headers=_auth_header(server_ctx["token_a"]),
                json={
                    "scope_type": stype,
                    "scope_id": scopes[stype],
                    "content": f"Feed rank check {stype} {server_ctx['run_tag']}",
                    "category": "Thông báo",
                },
                timeout=5,
            )
            assert resp.status_code in (200, 201), resp.text

        feed = requests.get(
            f"{base}/feed",
            headers=_auth_header(server_ctx["token_a"]),
            params={
                "page": 1,
                "limit": 10,
                "show_community": "true",
                "show_study": "false",
                "show_activity": "false",
                "show_opportunity": "false",
            },
            timeout=5,
        )
        assert feed.status_code == 200, feed.text
        items = feed.json()["items"]
        assert len(items) >= 4
        ranks = [item["priority_rank"] for item in items]
        assert ranks == sorted(ranks, reverse=True), f"Ranks not sorted: {ranks}"
        assert items[0]["scope_level"] == "Class"

        # Verify pagination limit=2
        paged = requests.get(
            f"{base}/feed",
            headers=_auth_header(server_ctx["token_a"]),
            params={"page": 1, "limit": 2},
            timeout=5,
        )
        assert paged.status_code == 200
        assert len(paged.json()["items"]) <= 2

    record_result("TC-21", run)


def test_tc_22_socketio_rejects_missing_or_invalid_jwt(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        sio = socketio.Client(logger=False, engineio_logger=False)
        with pytest.raises(socketio.exceptions.ConnectionError):
            sio.connect(base, auth={"token": "invalid.token.value"}, wait_timeout=4)
        if sio.connected:
            sio.disconnect()

        sio_no_auth = socketio.Client(logger=False, engineio_logger=False)
        with pytest.raises(socketio.exceptions.ConnectionError):
            sio_no_auth.connect(base, wait_timeout=4)
        if sio_no_auth.connected:
            sio_no_auth.disconnect()

    record_result("TC-22", run)


def test_tc_23_socketio_realtime_notification(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        received: list[dict[str, Any]] = []
        evt = threading.Event()
        sio = socketio.Client(logger=False, engineio_logger=False)

        @sio.on("new_notification")
        def on_notif(data: dict[str, Any]):
            received.append(data)
            evt.set()

        sio.connect(
            base,
            auth={"token": server_ctx["token_a"]},
            transports=["websocket", "polling"],
            wait_timeout=5,
        )
        try:
            r = requests.post(
                f"{base}/posts/{server_ctx['post_a_id']}/comments",
                headers=_auth_header(server_ctx["token_b"]),
                json={"content": "Ping realtime TC-23"},
                timeout=5,
            )
            assert r.status_code in (200, 201), r.text
            assert evt.wait(timeout=5.0), "Did not receive realtime new_notification event"
            assert received[0]["type"] == "COMMENT"
            assert received[0]["ref_id"] == server_ctx["post_a_id"]
        finally:
            if sio.connected:
                sio.disconnect()

    record_result("TC-23", run)


def test_tc_24_admin_lock_user_writes_admin_log(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        uid = server_ctx["user_c"]["user_id"]
        r = requests.put(
            f"{base}/admin/users/{uid}/status",
            headers=_auth_header(server_ctx["token_admin"]),
            json={"status": "Locked"},
            timeout=5,
        )
        assert r.status_code == 200, r.text
        assert r.json()["user"]["status"] == "Locked"

        logs = requests.get(
            f"{base}/admin/logs",
            headers=_auth_header(server_ctx["token_admin"]),
            timeout=5,
        )
        assert logs.status_code == 200
        assert any(
            lg["action"] == "SET_USER_STATUS_LOCKED" and lg["target_id"] == uid
            for lg in logs.json()["items"]
        )

    record_result("TC-24", run)


def test_tc_25_student_forbidden_admin_users(server_ctx: dict[str, Any]) -> None:
    def run() -> None:
        base = server_ctx["base_url"]
        r = requests.get(
            f"{base}/admin/users",
            headers=_auth_header(server_ctx["token_a"]),
            timeout=5,
        )
        assert r.status_code == 403, r.text

    record_result("TC-25", run)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v", "-s"]))
