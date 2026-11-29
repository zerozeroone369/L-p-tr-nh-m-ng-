# Dàn Ý Slide Thuyết Trình Bảo Vệ Đồ Án (12 Slides — Thời lượng 10–12 phút)

**Đề tài**: *StudentLife — Mạng xã hội phục vụ đời sống sinh viên (Client-Server thuần túy)*  
**Giảng viên hướng dẫn**: TS. Đặng Hùng Vĩ  
**Đơn vị**: Khoa Công nghệ thông tin — Trường Đại học Kiến trúc Đà Nẵng (DAU)  
**Nhóm thực hiện (5 thành viên)**: Tú Anh, Duy, Huy, Bảo, Thái

---

## Slide 1: Trang Bìa
- **Tiêu đề lớn**: ĐỒ ÁN MÔN LẬP TRÌNH MẠNG — **STUDENTLIFE DAU**
- **Phụ đề**: Mạng xã hội phục vụ đời sống sinh viên theo mô hình Client-Server thuần túy & Kiến trúc MVC
- **Thông tin**: GVHD: TS. Đặng Hùng Vĩ | Nhóm sinh viên: Tú Anh, Duy, Huy, Bảo, Thái | Học kỳ 1 – 2026
- *Gợi ý minh họa*: Logo Đại học Kiến trúc Đà Nẵng + Mockup giao diện ứng dụng Desktop CustomTkinter.

## Slide 2: Bối Cảnh & Bài Toán Thực Tế
- **Thực trạng**: Thông tin học tập, lịch học, tài liệu, thông báo đoàn hội bị phân mảnh trên nhiều nhóm chat rời rỗi (Zalo/Facebook), dễ trôi tin và lẫn lộn giữa các lớp/khóa.
- **Giải pháp StudentLife**: Xây dựng mạng xã hội nội bộ xoay quanh **Trục Cộng Đồng 5 Cấp** chuẩn hóa theo cơ cấu đào tạo:
  `Trường → Khoa → Ngành → Khóa → Lớp`
- **Giá trị cốt lõi**: Đúng người — Đúng phạm vi — Tức thời (Realtime) — An toàn phân quyền.
- *Gợi ý minh họa*: Sơ đồ cây 5 cấp (`ĐH Kiến trúc Đà Nẵng → CNTT → CNTT → Khóa 2023 → 23CT1 / 23CT2`).

## Slide 3: Kiến Trúc Hệ Thống Client-Server & MVC
- **Mô hình Client-Server thuần túy**: Desktop App (`CustomTkinter`) giao tiếp qua mạng Internet/LAN với Backend Server (`FastAPI + Socket.IO`), **không** dùng trình duyệt Web.
- **Tách biệt 2 kênh truyền thông trên cùng 1 cổng (ASGI)**:
  - **REST API (HTTP/HTTPS + JSON)**: Thao tác CRUD, tìm kiếm, upload/download tài liệu `multipart/form-data`.
  - **Socket.IO (WebSocket)**: Đẩy thông báo thời gian thực (`new_notification`).
- **Tổ chức mã nguồn chuẩn MVC** ở cả Server (`models/`, `controllers/`, `views/`) và Client (`models/`, `controllers/`, `views/`).
- *Gợi ý minh họa*: Sơ đồ kiến trúc:
```mermaid
flowchart LR
    C["Desktop Client\n(CustomTkinter MVC)"] -->|HTTP REST + JWT| S["FastAPI + Socket.IO\n(ASGI Server)"]
    C <-->|WebSocket Realtime| S
    S -->|SQLAlchemy ORM| DB[("PostgreSQL Cloud\n24 Bảng")]
```

## Slide 4: Thiết Kế Cơ Sở Dữ Liệu (24 Bảng PostgreSQL)
- **6 nhóm thực thể rõ ràng**:
  1. Đào tạo (6 bảng): `Schools`, `Faculties`, `Majors`, `Courses`, `Classes`, `Subjects`.
  2. Người dùng & Hệ thống (3 bảng): `Users`, `AdminLogs`, `SystemSettings`.
  3. Cộng đồng & Tương tác (4 bảng): `Posts`, `Comments`, `Reactions`, `Reports`.
  4. Tài liệu & Hỏi đáp (5 bảng): `Documents`, `DocumentRatings`, `Questions`, `Answers`, `Votes`.
  5. Nhóm học & Campus (4 bảng): `StudyGroups`, `GroupMembers`, `JoinRequests`, `CampusPosts`.
  6. Bảng tin & Thông báo (2 bảng): `Notifications`, `UserFeedPreferences`.
- **Ràng buộc toàn vẹn tầng DB**: `UNIQUE(post_id, user_id)` chống like trùng, `UNIQUE(answer_id, user_id)` chống vote trùng, `UNIQUE(document_id, user_id)` chống đánh giá trùng, PK kép `(group_id, user_id)`, và truy ngược 5 cấp từ `Users.class_id`.
- *Gợi ý minh họa*: Sơ đồ ERD rút gọn làm nổi bật chuỗi khóa ngoại 5 cấp và các ràng buộc `UNIQUE`.

## Slide 5: Cơ Chế Bảo Mật & Phân Quyền
- **Xác thực Stateless bằng JWT (`PyJWT`)**: Header + Payload (`sub`, `role`, `exp`) + Signature (`HS256`).
- **Bảo vệ mật khẩu**: Băm mật khẩu một chiều bằng **bcrypt** (`passlib`).
- **Chặn Broken Access Control tại Backend**:
  - `get_current_user`: Kiểm tra chữ ký JWT, hạn token và từ chối ngay nếu tài khoản bị `Locked`.
  - `require_admin`: Middleware chặn toàn bộ API `/admin/*` nếu `role != 'Admin'` (HTTP 403).
  - Scope Isolation: Mọi request tạo/xem bài viết đều đối chiếu `scope_id` với 5 cấp cộng đồng thực tế của user truy từ DB.
- *Gợi ý minh họa*: Biểu đồ Sequence Diagram luồng Request có/không có JWT hợp lệ và kiểm tra quyền sở hữu.

## Slide 6: Cơ Chế Thông Báo Thời Gian Thực (Socket.IO)
- **Handshake có xác thực**: Client gửi `auth={'token': jwt}` khi bắt tay kết nối; Server giải mã JWT ở sự kiện `connect`, từ chối ngay nếu thiếu hoặc token sai (TC-22).
- **Quản lý phiên ánh xạ**: Duy trì bảng ánh xạ `user_id ↔ set(socket_ids)` hỗ trợ một sinh viên đăng nhập trên nhiều thiết bị cùng lúc.
- **Nguyên tắc "Ghi DB trước — Push sau"**: Mọi thông báo (`COMMENT`, `ANSWER`, `JOIN_REQUEST`, `CAMPUS`) luôn lưu vào bảng `Notifications` trước khi `emit('new_notification')`, đảm bảo user offline không bao giờ mất thông báo.
- **Client đa luồng (`threading`)**: Luồng nền nhận sự kiện Socket và cập nhật UI Tkinter an toàn qua `widget.after(0, ...)`.
- *Gợi ý minh họa*: Sequence Diagram khi User B bình luận bài User A → DB → Socket.IO → Popup Toast góc dưới màn hình User A.

## Slide 7: Phân Hệ Cộng Đồng, Bài Viết & Tương Tác (M1 – M3)
- **Phụ trách chính**: Tú Anh (M1 Core Auth, Socket, Khung MVC) & Duy (M2 Cộng đồng, M3 Bài viết & Tương tác).
- **Điểm nhấn kỹ thuật**:
  - Màn hình Đăng ký nạp dữ liệu nối tiếp 5 cấp (`Trường → Khoa → Ngành → Khóa → Lớp`).
  - Lọc bài viết theo từng cấp phạm vi, nút Sửa/Xóa chỉ hiển thị và cho phép trên Backend với chính chủ bài viết, báo cáo vi phạm gửi về Admin.
- *Gợi ý minh họa*: Ảnh chụp màn hình `LoginView` (5 dropdown nối tiếp) và `PostView`.

## Slide 8: Phân Hệ Tài Liệu, Hỏi Đáp & Nhóm Học, Campus (M4 – M7)
- **Phụ trách chính**: Huy (M4 Tài liệu, M5 Hỏi đáp) & Bảo (M6 Nhóm học, M7 Campus).
- **Điểm nhấn kỹ thuật**:
  - **M4**: Truyền tệp `multipart/form-data`, kiểm tra chặt định dạng `.pdf`/`.docx`, MIME type và giới hạn `<= 20 MB` tại Server.
  - **M5**: Sắp xếp câu trả lời ưu tiên `is_accepted DESC`, sau đó đến số vote; chỉ chủ câu hỏi/Admin được chốt đáp án đúng.
  - **M6**: Leader duyệt đơn tham gia dùng khóa dòng (`SELECT ... FOR UPDATE`) trong PostgreSQL chống vượt quá `max_members` khi duyệt đồng thời.
  - **M7**: Kênh tin tức Sự kiện/Học bổng/Việc làm/CLB do Admin phát hành và thông báo toàn trường.
- *Gợi ý minh họa*: Ảnh chụp màn hình `DocQaView` và `GroupCampusView`.

## Slide 9: Bảng Tin Thông Minh & Quản Trị Hệ Thống (M8 – M10)
- **Phụ trách chính**: Thái & Tú Anh.
- **Bảng tin thông minh (M8)**:
  - Tổng hợp 4 nguồn (`Posts`, `Documents`, `Questions`, `CampusPosts`) theo 4 checkbox cá nhân hóa (`UserFeedPreferences`).
  - Thuật toán xếp hạng ưu tiên: `Lớp (4.0) > Khóa (3.0) > Ngành (2.5) > Khoa (2.0) > Trường (1.0)` kết hợp thời gian mới nhất.
- **Quản trị hệ thống (M10)**:
  - Dashboard thống kê, Khóa/Mở khóa user, Xử lý báo cáo (`Keep` / `Hide` / `Delete`), CRUD Danh mục đào tạo, Nhật ký kiểm toán `AdminLogs`.
- *Gợi ý minh họa*: Ảnh chụp màn hình `FeedView` với nhãn ưu tiên `[Lớp]`, `[Khóa]` và `AdminView`.

## Slide 10: Kết Quả Kiểm Thử Hệ Thống (25 Test Case + NFR)
- **Kiểm thử chức năng tự động (`server/tests/test_all_cases.py`)**:
  - Chạy thực tế qua HTTP REST + Socket.IO trên PostgreSQL: **25/25 ca kiểm thử (TC-01 → TC-25) Đạt**.
  - Bao phủ: Auth, Locked User, Broken Access Control 403, Upload >20MB/EXE 400, Unique Reaction/Vote/Rating, Group Full Capacity, Feed Priority, Socket.IO Handshake & Realtime Push, AdminLogs.
- **Kiểm thử phi chức năng (NFR-01 → NFR-07)**:
  - Bắt toàn bộ ngoại lệ mất mạng/Timeout ở Client không crash app.
  - Đóng gói thành công Desktop App độc lập `StudentLife.exe` bằng PyInstaller và sẵn sàng Deploy Server lên Render + Neon PostgreSQL.
- *Gợi ý minh họa*: Ảnh chụp màn hình kết quả terminal chạy `pytest` hiển thị bảng tổng kết 25/25 Đạt.

## Slide 11: Kịch Bản Demo Trực Tiếp (2 Client Song Song)
- **Chuẩn bị**: Bật Server FastAPI+Socket.IO kết nối PostgreSQL, mở song song 2 cửa sổ Desktop App (`sv01@dau.edu.vn` lớp `23CT1` và `sv02@dau.edu.vn` lớp `23CT2` hoặc tài khoản cùng lớp + Admin).
- **Luồng Demo 4 bước (~3 phút)**:
  1. Đăng nhập `sv01` (lớp `23CT1`) đăng bài phạm vi `Lớp` và `Trường`; chứng minh `sv02` (lớp `23CT2`) thấy bài `Trường` nhưng **không** thấy bài `23CT1`.
  2. `sv02` bình luận bài viết phạm vi `Khóa`/`Trường` của `sv01` → Chuông thông báo & **Popup Toast realtime** bật ngay trên cửa sổ `sv01`.
  3. `sv01` upload tài liệu PDF & đặt câu hỏi; `sv02` tải tài liệu, trả lời câu hỏi, `sv01` chốt đáp án đúng.
  4. Admin đăng nhập khóa tài khoản vi phạm / duyệt báo cáo / đăng tin Campus → `sv01` nhận thông báo ngay lập tức.

## Slide 12: Hạn Chế, Hướng Phát Triển & Cảm Ơn
- **Hạn chế hiện tại**:
  - Tệp tài liệu lưu cục bộ trên máy chủ (`server/uploads/documents/`), khi mở rộng nhiều instance cần chuyển sang Object Storage (S3/Cloudflare R2).
  - Chưa hỗ trợ chat nhóm realtime (Socket.IO Room Chat) trong từng nhóm học.
- **Hướng phát triển**:
  - Bổ sung Chat Room realtime cho các thành viên `StudyGroups`, thông báo email quên mật khẩu, tìm kiếm toàn văn (Full-text Search PostgreSQL `tsvector`), và đóng gói bản cài đặt đa nền tảng.
- **Lời cảm ơn**: Trân trọng cảm ơn TS. Đặng Hùng Vĩ và Hội đồng chấm đồ án đã lắng nghe!
