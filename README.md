# Lab 2 báo cáo

## 1. Thông Tin Sinh Viên

- Họ và tên: `Phạm Võ Đức`
- MSSV: `24120041`
- Lớp: `24CTT3`
- Môn học: `Computational Thinking`

## 2. Giới Thiệu

Mika Chat là một hệ thống chatbot web gồm giao diện người dùng xây dựng bằng Streamlit và máy chủ API xây dựng bằng FastAPI. Hệ thống hỗ trợ đăng ký, đăng nhập bằng email/mật khẩu hoặc Google, gửi câu hỏi đến mô hình AI qua Ollama, đồng thời lưu trữ lịch sử hội thoại theo từng conversation trên Firestore.

Mục tiêu chính của đề tài là xây dựng một ứng dụng chat có thể vận hành cục bộ, có phân tách rõ frontend và backend, có xác thực người dùng, và có khả năng lưu lại dữ liệu trao đổi để phục vụ việc theo dõi lịch sử trò chuyện.

## 3. Mục Tiêu Hệ Thống

- Xây dựng giao diện chat trực quan, hiện đại và dễ sử dụng.
- Hỗ trợ xác thực người dùng trước khi sử dụng chatbot.
- Kết nối mô hình AI cục bộ thông qua Ollama.
- Quản lý conversation riêng cho từng phiên trò chuyện.
- Lưu lịch sử chat vào cơ sở dữ liệu Firestore.
- Tạo nền tảng để tiếp tục mở rộng thêm tính năng trong tương lai.

## 4. Chức Năng Chính

- Đăng ký tài khoản bằng email và mật khẩu.
- Đăng nhập bằng email/mật khẩu.
- Đăng nhập bằng Google OAuth thông qua Firebase.
- Tạo cuộc trò chuyện mới.
- Tiếp tục chat trong từng conversation riêng biệt.
- Hiển thị danh sách logs hội thoại ở sidebar.
- Lưu và tải lại tin nhắn theo từng conversation.
- Ghi nhớ trạng thái đăng nhập ở frontend thông qua query param session token.

## 5. Kiến Trúc Hệ Thống

Hệ thống gồm 3 thành phần chính:

1. `Frontend`
   - Viết bằng Streamlit.
   - Hiển thị giao diện đăng nhập, sidebar logs, chatbox và thông tin tài khoản.

2. `Backend`
   - Viết bằng FastAPI.
   - Cung cấp API xác thực và API chat.
   - Xử lý luồng conversation, lấy lịch sử hội thoại và gọi mô hình AI.

3. `Dịch vụ ngoài`
   - `Firebase Authentication`: xác thực tài khoản email/password và Google.
   - `Cloud Firestore`: lưu dữ liệu conversation và messages.
   - `Ollama`: cung cấp mô hình ngôn ngữ cục bộ để sinh phản hồi chatbot.

## 6. Công Nghệ Sử Dụng

- `Python`
- `Streamlit`
- `FastAPI`
- `Uvicorn`
- `Firebase Authentication`
- `Firebase Admin SDK`
- `Pyrebase4`
- `Cloud Firestore`
- `Ollama`
- `Requests`
- `HTML/CSS`

## 7. Cấu Trúc Thư Mục

```text
chatbot-page/
├── backend/
│   └── app/
│       ├── core/
│       ├── dependencies/
│       ├── routers/
│       ├── schemas/
│       └── services/
├── frontend/
│   ├── app.py
│   ├── api_client.py
│   └── styles.css
├── .streamlit/
│   └── secrets.toml
├── requirements.txt
└── README.md
```

## 8. Mô Tả Thành Phần Chính

### 8.1 Frontend

- File chính: [frontend/app.py]
- Giao diện được xây dựng bằng Streamlit.
- Sidebar bên trái hiển thị:
  - Nút tạo chat mới
  - Danh sách conversation đã lưu
  - Khu vực thông tin tài khoản
- Chatbox bên phải hiển thị:
  - Tiêu đề conversation đang mở
  - Lịch sử tin nhắn user và assistant
  - Ô nhập chat bằng `st.chat_input`

### 8.2 Backend

- File khởi tạo API: [backend/app/main.py]
- Router xác thực: [backend/app/routers/auth.py]
- Router chat: [backend/app/routers/chat.py]

Backend chịu trách nhiệm:

- xác thực tài khoản người dùng
- xác minh Google token
- quản lý conversation
- lưu và đọc lịch sử tin nhắn
- gọi mô hình AI qua Ollama

### 8.3 Firestore

- Service lưu trữ: [backend/app/services/firestore_service.py]

Dữ liệu được tổ chức theo dạng:

```text
conversations/{uid}/items/{conversation_id}
└── messages/{message_id}
```

Mỗi conversation lưu các thông tin:

- `title`
- `provider`
- `model`
- `last_user_message`
- `last_assistant_reply`
- `message_count`
- `created_at`
- `updated_at`

### 8.4 Ollama

- Service AI: [backend/app/services/ollama_service.py]

Hệ thống hiện dùng Ollama cục bộ với mặc định:

- `OLLAMA_HOST=http://localhost:11434`
- `OLLAMA_MODEL=llama3.2:1b`

## 9. Cách Vận Hành Hệ Thống

### 9.1 Yêu Cầu Trước Khi Chạy

- Python 3.11 trở lên
- Ollama đã được cài trên máy
- Tài khoản Firebase đã được cấu hình
- File `.streamlit/secrets.toml` đã có đầy đủ thông tin xác thực

### 9.2 Cài Đặt Thư Viện

```bash
pip install -r requirements.txt
```

Nếu dùng môi trường ảo:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 9.3 Chạy Ollama

Ví dụ pull model:

```bash
ollama pull llama3.2:1b
```

Sau đó đảm bảo Ollama server đang hoạt động tại:

```text
http://localhost:11434
```

### 9.4 Chạy Backend

```bash
./.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Kiểm tra nhanh:

```text
http://localhost:8000/health
```

### 9.5 Chạy Frontend

Ví dụ chạy ở cổng `8502`:

```bash
python -m streamlit run frontend/app.py --server.headless false --server.port 8501
```

Truy cập:

```text
http://localhost:8501
```

## 10. Cấu Hình Cần Thiết

File cấu hình chính nằm ở:

- [secrets.toml]

Các nhóm cấu hình quan trọng:

### 10.1 Firebase Client

- cấu hình cho `Pyrebase`
- dùng cho đăng ký và đăng nhập email/password

### 10.2 Firebase Admin

- dùng để khởi tạo `firebase_admin`
- phục vụ xác minh token và thao tác Firestore

### 10.3 Google Login

Cần các thông tin:

- `google-url`
- `google_client_id`
- `google_client_secret`
- `google_redirect_uri`
- `firebase_web_api_key`
- `frontend_url`
- `cookie_secure`

Lưu ý:

- Nếu frontend chạy ở `8501` thì `frontend_url` phải đúng là `http://localhost:8501`
- `google_redirect_uri` phải trỏ đúng về backend callback, ví dụ:

```text
http://localhost:8000/auth/google/callback
```

## 11. Luồng Hoạt Động

1. Người dùng mở giao diện Streamlit.
2. Người dùng đăng nhập bằng email/mật khẩu hoặc Google.
3. Frontend nhận `idToken` và gửi kèm trong header `Authorization`.
4. Khi người dùng gửi câu hỏi:
   - frontend gọi `POST /chat`
   - backend xác định conversation hiện tại
   - backend lưu message của user vào Firestore
   - backend lấy lịch sử conversation gần nhất
   - backend gửi lịch sử đó tới Ollama
   - backend nhận phản hồi và lưu tiếp message assistant
5. Frontend cập nhật lại chatbox và danh sách logs.

## 12. Ưu Điểm Của Hệ Thống

- Giao diện đơn giản, dễ thao tác.
- Tách biệt rõ frontend và backend.
- Có hỗ trợ xác thực người dùng.
- Có lưu lịch sử chat theo từng conversation.
- Có thể chạy cục bộ với Ollama, không phụ thuộc API thương mại.
- Dễ mở rộng thêm model, database hoặc tính năng mới.

## 13. Hạn Chế

- Phụ thuộc vào cấu hình Firebase và Google OAuth.
- Chưa có cơ chế phân quyền nâng cao.
- Chưa có tính năng tìm kiếm trong lịch sử chat.
- Chưa có xử lý migration dữ liệu nếu đổi cấu trúc Firestore.
- Chưa tối ưu sâu cho triển khai production.

## 14. Hướng Phát Triển

- Thêm chức năng đổi tên conversation.
- Thêm chức năng xóa conversation.
- Thêm tìm kiếm logs theo từ khóa.
- Thêm hỗ trợ nhiều mô hình Ollama.
- Thêm quản lý hồ sơ người dùng.
- Triển khai trên cloud với domain riêng và HTTPS.

## 15. Kết Luận

Đề tài Mika Chat đã xây dựng được một hệ thống chatbot web có xác thực người dùng, có giao diện trực quan, có kết nối mô hình AI cục bộ qua Ollama, và có khả năng lưu trữ hội thoại trên Firestore. Đây là nền tảng phù hợp để tiếp tục phát triển thành một hệ thống trợ lý học tập hoặc chatbot nội bộ hoàn chỉnh hơn trong các giai đoạn tiếp theo.
