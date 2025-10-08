# Lumir AI Frontend

Frontend application cho Lumir AI Chat Assistant - Giao diện người dùng tách biệt hoàn toàn với backend.

## 📋 Tổng quan

Frontend này được thiết kế để:
- **Tách biệt hoàn toàn** với backend (có thể host riêng)
- **Hỗ trợ streaming** từ backend API
- **2 chế độ hoạt động**: Agent Mode (sử dụng tools) và Chat Mode (chat đơn giản)
- **Responsive design** với font chữ Fira Sans
- **Modern UI/UX** với dark theme

## 🎯 Tính năng

### Agent Mode
- AI sử dụng các công cụ và nguồn dữ liệu
- Trả lời câu hỏi chi tiết và chính xác
- Hiển thị tools được sử dụng trong quá trình xử lý
- Streaming response real-time

### Chat Mode
- Trò chuyện đơn giản và nhanh chóng
- Phù hợp cho các câu hỏi thông thường
- Response time nhanh hơn

## 📁 Cấu trúc thư mục

```
front_end/
├── index.html          # Giao diện chính
├── style.css           # Styling với Fira Sans font
├── app.js              # Logic chính (streaming, API calls)
├── config.js           # Cấu hình API
├── serve.py            # Simple Python server
├── .env.example        # Template cho environment variables
├── .env                # Environment variables (tạo từ .env.example)
└── README.md           # File này
```

## 🚀 Cài đặt và Chạy

### Bước 1: Chuẩn bị môi trường

```bash
# Di chuyển vào thư mục frontend
cd /home/dangmanh/workspace/pythera/lumir_agentic/front_end
```

### Bước 2: Cấu hình API URL

File `config.js` đã được cấu hình sẵn:
- **Development**: `http://localhost:8009` (tự động detect)
- **Production**: Cập nhật trong `config.js` dòng 11

```javascript
// config.js - Dòng 11
baseUrl: window.API_BASE_URL || 'http://your-production-api-url.com',
```

**Lưu ý**: Nếu muốn dùng .env file, cần thiết lập build process (webpack/vite) để inject environment variables vào JavaScript.

### Bước 3: Chạy Backend API

Trước khi chạy frontend, đảm bảo backend đang chạy:

```bash
# Trong thư mục root của project
cd /home/dangmanh/workspace/pythera/lumir_agentic

# Chạy backend API
python -m uvicorn src.lumir_agentic.api.v1:app --host 0.0.0.0 --port 8009 --reload
```

Backend sẽ chạy tại: `http://localhost:8009`

### Bước 4: Chạy Frontend Server

#### Phương án 1: Sử dụng Python server (Khuyến nghị)

```bash
# Chạy server
python serve.py

# Hoặc
python3 serve.py

# Hoặc (nếu đã chmod +x)
./serve.py
```

Frontend sẽ chạy tại: `http://localhost:3000`

#### Phương án 2: Sử dụng Python SimpleHTTPServer

```bash
# Python 3
python -m http.server 3000

# Mở browser tại http://localhost:3000
```

#### Phương án 3: Sử dụng Node.js http-server

```bash
# Cài đặt (nếu chưa có)
npm install -g http-server

# Chạy server
http-server -p 3000 --cors

# Mở browser tại http://localhost:3000
```

## 🔧 Cấu hình

### Thay đổi Port Frontend

**Trong serve.py:**

Tạo file `.env` (đã bị gitignore):
```bash
# .env
FRONTEND_PORT=3000
API_BASE_URL=http://localhost:8009
```

Hoặc chỉnh sửa trực tiếp trong `serve.py`:
```python
DEFAULT_PORT = 3000  # Thay đổi port ở đây
```

### Thay đổi API URL

**Phương án 1: Sửa trong config.js (Khuyến nghị cho production)**

```javascript
// config.js - Dòng 8-11
baseUrl: window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
    ? 'http://localhost:8009'  // Development
    : 'https://your-api-domain.com',  // Production - Cập nhật URL này
```

**Phương án 2: Dùng build process với environment variables**

Nếu sử dụng webpack/vite/parcel:
1. Tạo file `.env`:
   ```
   API_BASE_URL=http://localhost:8009
   ```

2. Cấu hình build tool để inject `process.env.API_BASE_URL` vào code

## 📖 Hướng dẫn sử dụng

### 1. Đăng nhập

Khi mở ứng dụng lần đầu:
1. Nhập **Họ và tên**
2. Chọn **Ngày sinh**
3. Nhập **Số tài khoản**
4. Click **"Bắt đầu trò chuyện"**

Thông tin sẽ được lưu trong localStorage.

### 2. Chuyển đổi Mode

Click vào một trong hai button ở header:
- **Agent Mode**: Sử dụng AI với tools
- **Chat Mode**: Chat đơn giản

### 3. Gửi tin nhắn

- Gõ tin nhắn trong ô input
- Nhấn **Enter** để gửi (Shift+Enter để xuống dòng)
- Hoặc click nút **Send** (icon máy bay)

### 4. Xem streaming response

Trong Agent Mode:
- Response sẽ được hiển thị real-time (streaming)
- Các tools được sử dụng sẽ hiển thị dưới response
- Session ID hiển thị ở góc dưới phải

### 5. Đăng xuất

Click icon **đăng xuất** (sign-out) ở góc trên phải để xóa dữ liệu và quay về màn hình đăng nhập.

## 🔌 API Endpoints

Frontend sử dụng các endpoints sau từ backend:

### Health Check
```
GET /api/v1/health
```

### Agent Call (Streaming)
```
POST /api/v1/agent/call/stream
Content-Type: application/json

{
  "message": "Câu hỏi của user",
  "session_id": "session_xxx" (optional),
  "user_info": {
    "name": "Tên user",
    "account_number": "Số tài khoản",
    "date_of_birth": "DD/MM/YYYY",
    "language": "vi"
  }
}
```

Response: Server-Sent Events (SSE) stream

### Session Management
```
POST /api/v1/sessions/create
DELETE /api/v1/sessions/delete
```

## 🎨 Customization

### Thay đổi Theme Colors

Edit `style.css` - CSS Variables (dòng 6-20):

```css
:root {
    --primary-color: #667eea;      /* Màu chính */
    --secondary-color: #764ba2;    /* Màu phụ */
    --accent-color: #f093fb;       /* Màu nhấn */
    
    --bg-primary: #0f0f1e;         /* Background chính */
    --bg-secondary: #1a1a2e;       /* Background phụ */
    /* ... */
}
```

### Thay đổi Font

Hiện tại sử dụng **Fira Sans** & **Fira Code** từ Google Fonts.

Để thay đổi:
1. Cập nhật link trong `index.html` (dòng 7)
2. Cập nhật font-family trong `style.css`

## 🐛 Troubleshooting

### Frontend không kết nối được với Backend

**Triệu chứng**: Thông báo "Không thể kết nối với API"

**Giải pháp**:
1. Kiểm tra backend có đang chạy không:
   ```bash
   curl http://localhost:8009/api/v1/health
   ```

2. Kiểm tra URL trong `config.js` có đúng không

3. Kiểm tra CORS settings trong backend (file `v1.py` dòng 36-41)

### Streaming không hoạt động

**Triệu chứng**: Response không hiển thị real-time

**Giải pháp**:
1. Kiểm tra browser console có lỗi không
2. Đảm bảo backend endpoint `/api/v1/agent/call/stream` hoạt động
3. Test streaming với curl:
   ```bash
   curl -N -X POST http://localhost:8009/api/v1/agent/call/stream \
     -H "Content-Type: application/json" \
     -d '{"message":"test","session_id":null,"user_info":{"name":"Test","account_number":"123","date_of_birth":"01/01/2000","language":"vi"}}'
   ```

### Session không được lưu

**Triệu chứng**: Mỗi message tạo session mới

**Giải pháp**:
1. Kiểm tra localStorage có bị block không
2. Check browser console log
3. Đảm bảo database backend hoạt động bình thường

### Port đã được sử dụng

**Triệu chứng**: "Port 3000 is already in use"

**Giải pháp**:
```bash
# Tìm process đang dùng port
lsof -i :3000

# Kill process
kill -9 <PID>

# Hoặc dùng port khác (sửa trong .env hoặc serve.py)
```

## 📦 Deploy Production

### Bước 1: Cập nhật API URL

Sửa `config.js`:
```javascript
baseUrl: 'https://your-production-api.com'  // Production API URL
```

### Bước 2: Build (Optional)

Nếu dùng build tool:
```bash
# Webpack/Vite/Parcel
npm run build
```

### Bước 3: Deploy Frontend

Upload các file sau lên web server:
- `index.html`
- `style.css`
- `app.js`
- `config.js`

**Các tùy chọn deploy**:
- **Static hosting**: Netlify, Vercel, GitHub Pages
- **S3 + CloudFront**: AWS
- **CDN**: Cloudflare Pages
- **VPS**: Nginx, Apache

### Bước 4: Cấu hình CORS trên Backend

Đảm bảo backend cho phép origin của frontend trong CORS settings.

## 🔒 Bảo mật

### Best Practices

1. **Không lưu sensitive data** trong localStorage trừ khi cần thiết
2. **HTTPS** trong production
3. **API Key** không được expose trong frontend code
4. **CORS** chỉ allow domain cần thiết trong production
5. **CSP Headers** để prevent XSS
6. **Rate limiting** trên backend API

### Production Checklist

- [ ] API URL đã được cập nhật đúng
- [ ] HTTPS được enable
- [ ] CORS được cấu hình chính xác
- [ ] Error messages không expose sensitive information
- [ ] Analytics/monitoring được setup
- [ ] Backup strategy cho user data

## 📞 Liên hệ & Hỗ trợ

Nếu có vấn đề hoặc câu hỏi:
1. Check phần **Troubleshooting** trong README này
2. Xem logs trong browser console (F12)
3. Kiểm tra backend logs
4. Liên hệ team phát triển

## 📝 Notes

- Frontend và Backend **hoàn toàn tách biệt**, có thể host trên các server khác nhau
- Session ID được tạo tự động khi user gửi message đầu tiên
- Message history được lưu trong backend database, không lưu trong frontend
- LocalStorage chỉ lưu thông tin user (name, birthday, account)

## 🔄 Changelog

### Version 1.0.0 (Initial Release)
- ✅ Tách biệt frontend/backend
- ✅ 2 modes: Agent Mode & Chat Mode
- ✅ Streaming support
- ✅ Session management
- ✅ Responsive design
- ✅ Dark theme với Fira Sans font
- ✅ Environment configuration
- ✅ Simple Python server included

---

**Developed with ❤️ for Lumir AI Project**

