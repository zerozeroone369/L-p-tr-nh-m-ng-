# Bộ 15 Câu Hỏi Vấn Đáp Phản Biện & Gợi Ý Trả Lời (Môn Lập Trình Mạng)

---

## PHẦN A: KIẾN TRÚC MẠNG & GIAO THỨC (5 Câu)

### Câu 1: Hãy so sánh HTTP REST và WebSocket/Socket.IO. Tại sao dự án dùng cả hai thay vì chỉ dùng một?
- **Trả lời**:
  - **HTTP REST** hoạt động theo mô hình Request–Response không trạng thái (stateless), rất mạnh cho các thao tác CRUD, tìm kiếm, phân trang, truyền tệp `multipart/form-data` và tận dụng chuẩn mã trạng thái HTTP (`200`, `400`, `401`, `403`).
  - **WebSocket/Socket.IO** duy trì kết nối hai chiều toàn song công (full-duplex) bền vững, cho phép Server chủ động đẩy dữ liệu (`push`) xuống Client ngay khi có sự kiện mà Client không cần hỏi liên tục (polling).
  - Dùng kết hợp giúp tối ưu băng thông, giảm độ trễ thông báo xuống dưới 1 giây trong khi vẫn giữ API nghiệp vụ rõ ràng, chuẩn REST.

### Câu 2: Cơ chế truyền tải tệp `multipart/form-data` khi upload tài liệu `<= 20 MB` hoạt động như thế nào ở tầng ứng dụng?
- **Trả lời**:
  - Client dùng `requests.post(..., files=...)`, chia phần thân HTTP request thành nhiều ranh giới (`boundary`), mỗi part mang `Content-Disposition` (tên trường, `filename`) và `Content-Type` (MIME).
  - Phía Server, FastAPI sử dụng `python-multipart` để phân tách stream, đọc từng chunk (1 MB/lần) thay vì nạp toàn bộ file khổng lồ vào RAM cùng lúc; nếu tổng số byte vượt quá `20 * 1024 * 1024` (20 MB), Server ngắt ngay và trả về HTTP `400`.

### Câu 3: Khi Client mất kết nối mạng đột ngột hoặc Server Cloud (Render Free) đang ở trạng thái ngủ đông (cold start), Client xử lý ra sao để không bị treo/crash?
- **Trả lời**:
  - Toàn bộ lời gọi HTTP trong `client/controllers/api_client.py` đều nằm trong khối `try...except` bắt `ConnectionError`, `Timeout` (đặt `timeout=15s` cho API thường và `60s` cho upload) và trả về tuple `(False, thông_báo_thân_thiện)` để UI hiển thị hộp thoại cảnh báo thay vì ném exception làm văng app.
  - Phía Socket.IO (`socket_client.py`) bật chế độ `reconnection=True` với `reconnection_delay` tăng dần (2s → 10s), tự động kết nối lại ngay khi mạng hoặc Server Cloud thức dậy.

### Câu 4: Tại sao Client Desktop bắt buộc phải chạy Socket.IO trên luồng nền (`threading`) và cập nhật giao diện thông qua `after()`?
- **Trả lời**:
  - CustomTkinter/Tkinter chạy một **Main Event Loop** duy nhất để vẽ UI và xử lý thao tác chuột/phím. Nếu chạy `sio.wait()` trực tiếp trên luồng chính, cửa sổ sẽ bị đứng (Not Responding).
  - Ngược lại, Tkinter **không thread-safe**: cập nhật widget từ luồng phụ có thể gây lỗi bộ nhớ hoặc crash ngẫu nhiên. Vì vậy `socket_client.py` nhận sự kiện ở daemon thread rồi gọi `ui_root.after(0, callback)` để đẩy việc hiển thị Toast và cập nhật chuông về đúng Main Thread của UI.

### Câu 5: Làm thế nào Server FastAPI và Socket.IO chạy chung một cổng (Port) khi triển khai lên Render?
- **Trả lời**:
  - Trong `server/main.py`, FastAPI là một ứng dụng ASGI (`fastapi_app`), được bọc bởi `app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)`.
  - Khi `uvicorn main:app` chạy trên một cổng duy nhất (ví dụ `$PORT`), mọi request có đường dẫn `/socket.io/*` được `socketio.ASGIApp` tiếp nhận và nâng cấp lên WebSocket (hoặc long-polling), còn toàn bộ các đường dẫn REST API khác được chuyển tiếp cho `fastapi_app` xử lý.

---

## PHẦN B: BẢO MẬT & PHÂN QUYỀN (5 Câu)

### Câu 6: Hãy trình bày cấu trúc 3 phần của JWT và cách Server xác thực token ở mỗi request.
- **Trả lời**:
  - JWT gồm 3 phần nối bởi dấu chấm (`Header.Payload.Signature`), mã hóa Base64URL:
    1. **Header**: Chứa thuật toán ký (`HS256`) và loại token (`JWT`).
    2. **Payload**: Chứa `sub` (ID người dùng), `role` (`Student`/`Admin`) và `exp` (thời điểm hết hạn).
    3. **Signature**: Chữ ký HMAC-SHA256 tạo từ `Header + Payload + JWT_SECRET` ở Server.
  - Mỗi request gửi header `Authorization: Bearer <token>`, dependency `get_current_user` kiểm tra chữ ký bằng `JWT_SECRET`, kiểm tra `exp`, truy vấn lại bảng `Users` để chắc chắn tài khoản chưa bị khóa (`status != 'Locked'`).

### Câu 7: Làm sao ngăn chặn sinh viên lớp A dùng Postman/API gọi trực tiếp để xem trộm hoặc đăng bài vào lớp B (Broken Access Control)?
- **Trả lời**:
  - Server **không tin** tham số phạm vi mà Client gửi lên. Với mọi endpoint bài viết (`POST /posts`, `GET /posts`, `POST /posts/{id}/comments`, ...), Controller gọi `get_user_community_scopes(db, current_user)` truy ngược từ `current_user.class_id` trong CSDL ra đúng 5 ID hợp lệ `{School, Faculty, Major, Course, Class}` của chính user đó.
  - Nếu `scope_id` gửi lên (hoặc `post.scope_id` của bài viết) không khớp với phạm vi của user, Server lập tức chặn và trả mã HTTP `403 Forbidden`.

### Câu 8: Tại sao không kiểm tra phân quyền (Admin/Chủ bài) hay kiểm tra kích thước/định dạng file ở phía Client mà bắt buộc kiểm tra ở Server?
- **Trả lời**:
  - Mã nguồn hoặc binary phía Client chạy trên máy người dùng nên kẻ tấn công hoàn toàn có thể dịch ngược, chỉnh sửa UI hoặc dùng `curl`/Postman gửi request giả mạo trực tiếp tới Server bỏ qua hoàn toàn giao diện Client.
  - Kiểm tra ở Client chỉ mang tính trải nghiệm người dùng (UX), còn **Server là ranh giới tin cậy cuối cùng (Source of Truth)** phải kiểm tra lại toàn bộ quyền hạn, định dạng/MIME/kích thước file `<= 20 MB` và dữ liệu đầu vào.

### Câu 9: Dự án chống spam Like, Vote câu trả lời và Đánh giá tài liệu trùng lặp bằng cơ chế nào?
- **Trả lời**:
  - Thực hiện phòng thủ hai lớp: ở tầng Logic kiểm tra bản ghi tồn tại trước khi thêm, và ở **tầng CSDL PostgreSQL** đặt ràng buộc `UNIQUE` cặp khóa ngoại:
    - `Reactions`: `UniqueConstraint('post_id', 'user_id')`
    - `Votes`: `UniqueConstraint('answer_id', 'user_id')`
    - `DocumentRatings`: `UniqueConstraint('document_id', 'user_id')`
  - Nhờ khóa `UNIQUE` ở mức DB, dù người dùng dùng tool bắn 2 request đồng thời (race condition), PostgreSQL vẫn từ chối bản ghi thứ 2 bằng `IntegrityError` và Server trả HTTP `400`.

### Câu 10: Nếu sinh viên đang đăng nhập (còn JWT chưa hết hạn) mà bị Admin khóa tài khoản (`Locked`), sinh viên đó có tiếp tục dùng được API không?
- **Trả lời**:
  - **Không**. Vì trong dependency `get_current_user` (`server/app/controllers/auth_ctrl.py`), sau khi giải mã JWT hợp lệ, Server truy vấn bảng `Users` trong PostgreSQL và kiểm tra `if user.status == "Locked": raise HTTPException(403)`. Do đó tài khoản bị khóa sẽ bị vô hiệu hóa quyền truy cập ngay lập tức mà không cần đợi JWT hết hạn.

---

## PHẦN C: NGHIỆP VỤ & CƠ SỞ DỮ LIỆU (5 Câu)

### Câu 11: Thuật toán tổng hợp và xếp hạng Bảng tin thông minh (`GET /feed`) hoạt động như thế nào?
- **Trả lời**:
  - Đầu tiên đọc cấu hình 4 nhóm nội dung của user từ `UserFeedPreferences` (`show_study`, `show_community`, `show_activity`, `show_opportunity`) và xác định 5 cấp phạm vi hợp lệ từ `class_id`.
  - Truy vấn các bản ghi hợp lệ từ 4 nguồn (`Posts`, `Documents`, `Questions`, `CampusPosts`), gán trọng số ưu tiên theo cấp độ gắn kết: **Lớp (4.0) → Khóa (3.0) → Ngành (2.5) → Khoa (2.0) → Trường (1.0)**.
  - Chuẩn hóa dữ liệu đầu ra đồng nhất, sắp xếp theo `(priority_rank DESC, created_at DESC)` rồi cắt phân trang `(page, limit)`.

### Câu 12: Xử lý thế nào nếu nhóm học chỉ còn 1 chỗ trống (`max_members`), nhưng 2 người cùng xin vào hoặc Trưởng nhóm duyệt 2 đơn gần như cùng lúc?
- **Trả lời**:
  - Trong `process_join_request` (`group_ctrl.py`), khi duyệt `"Accepted"`, Server mở transaction PostgreSQL và thực hiện **khóa bi quan mức dòng (Pessimistic Row Locking)** lên bản ghi nhóm học bằng `db.query(StudyGroups).filter(...).with_for_update().first()`.
  - Hai request duyệt đồng thời sẽ phải xếp hàng tuần tự: request đầu đếm `GroupMembers`, thấy `current < max_members` nên chèn thành công và commit; request thứ hai đọc sau khi mở khóa sẽ đếm lại thấy `current >= max_members`, rollback và trả lỗi HTTP `400 "Nhóm đã đủ sĩ số"`.

### Câu 13: Nếu người nhận thông báo đang offline (không mở app Desktop), thông báo có bị mất không?
- **Trả lời**:
  - **Không bị mất**. Hàm `send_notification()` tuân thủ chặt nguyên tắc **Lưu DB trước – Push Socket sau**: bản ghi luôn được ghi xuống bảng `Notifications` (`is_read = False`) trong PostgreSQL trước.
  - Nếu user đang online (`user_id` có trong `user_sockets`), Server mới `emit('new_notification')`. Khi user offline đăng nhập lại sau, Client gọi `GET /notifications` để lấy toàn bộ thông báo chưa đọc và hiển thị số lượng lên biểu tượng Chuông.

### Câu 14: Tại sao bảng `Users` chỉ lưu duy nhất `class_id` mà không lưu cả `school_id`, `faculty_id`, `major_id`, `course_id`?
- **Trả lời**:
  - Để đạt **Chuẩn hóa CSDL (3NF - Third Normal Form)** và tránh bất thường dữ liệu (Update Anomaly). Vì mỗi Lớp chỉ thuộc duy nhất một Khóa, một Ngành, một Khoa và một Trường, nên chỉ cần lưu `class_id` là đủ truy ngược đầy đủ 5 cấp bằng phép `JOIN` (`Classes → Courses → Majors → Faculties → Schools`). Nếu lưu dư thừa cả 5 cột, khi chuyển lớp hay đổi tên khoa sẽ rất dễ gây sai lệch dữ liệu.

### Câu 15: Khi Admin xóa một Khoa, Ngành hoặc Lớp trong mục Quản lý Đào tạo, làm sao tránh lỗi sập hệ thống do vi phạm Khóa ngoại (Foreign Key)?
- **Trả lời**:
  - Trong `admin_ctrl.py`, trước khi xóa bất kỳ danh mục nào (`schools`, `faculties`, `majors`, `courses`, `classes`, `subjects`), Controller kiểm tra các bảng con đang tham chiếu qua khóa ngoại (ví dụ: không cho xóa `Classes` nếu vẫn còn `Users` thuộc lớp đó, không cho xóa `Subjects` nếu còn `Documents`/`Questions`/`StudyGroups`).
  - Nếu còn dữ liệu ràng buộc, Server chủ động trả lỗi HTTP `400` với thông báo tiếng Việt rõ ràng để Admin xử lý trước, đồng thời ghi mọi thao tác thành công vào bảng `AdminLogs`.
