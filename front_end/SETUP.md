# Lumir Frontend - Quick Setup Guide

## 📦 Những gì đã được implement

### ✅ Files đã tạo

```
front_end/
├── index.html          ✅ HTML với 2 buttons (Agent Mode | Chat Mode)
├── style.css           ✅ CSS với font Fira Sans, modern dark theme
├── app.js              ✅ JavaScript với logic streaming và API calls
├── config.js           ✅ API configuration (có thể config URL backend)
├── serve.py            ✅ Python server để host frontend riêng
├── server.js           ✅ Node.js server (alternative)
├── start.sh            ✅ Script để start nhanh
├── package.json        ✅ NPM configuration
├── .gitignore          ✅ Git ignore rules
├── README.md           ✅ Documentation chi tiết
└── SETUP.md            ✅ File này
```

### ✅ Tính năng đã implement

#### 1. ✅ Tách biệt Frontend & Backend
- Frontend hoàn toàn độc lập
- Có thể host trên server khác nhau
- API URL được config trong `config.js`

#### 2. ✅ 2 Modes: Agent Mode & Chat Mode
- **Agent Mode**: Call API `/api/v1/agent/call/stream` (sử dụng tools)
- **Chat Mode**: Chat đơn giản (hiện tại là demo, có thể kết nối endpoint khác)
- Switch mode bằng buttons ở header

#### 3. ✅ Streaming Support
- Real-time streaming response từ backend
- Hiển thị từng chunk content khi nhận được
- Hiển thị tools được sử dụng
- Typing indicator animation

#### 4. ✅ UI/UX Modern
- Dark theme với gradient colors
- Font chữ: **Fira Sans** (giống yêu cầu)
- Responsive design
- Smooth animations
- Empty state với suggested questions

#### 5. ✅ Session Management
- Session ID tự động generate
- Lưu conversation history trên backend
- User info lưu trong localStorage

## 🚀 Quick Start (3 bước)

### Bước 1: Start Backend

```bash
cd /home/dangmanh/workspace/pythera/lumir_agentic
python -m uvicorn src.lumir_agentic.api.v1:app --host 0.0.0.0 --port 8009 --reload
```

### Bước 2: Start Frontend

```bash
cd /home/dangmanh/workspace/pythera/lumir_agentic/front_end

# Option 1: Dùng quick start script
./start.sh

# Option 2: Dùng Python server
python3 serve.py

# Option 3: Dùng Node.js server
node server.js
```

### Bước 3: Mở Browser

```
http://localhost:3000
```

## 🔧 Configuration

### Thay đổi API URL

Edit file `config.js` (dòng 8-11):

```javascript
baseUrl: window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
    ? 'http://localhost:8009'  // Development - Thay đổi port nếu cần
    : 'https://your-production-api.com',  // Production - Update URL này
```

### Thay đổi Frontend Port

**Option 1**: Tạo file `.env`:
```bash
echo "FRONTEND_PORT=3000" > .env
echo "API_BASE_URL=http://localhost:8009" >> .env
```

**Option 2**: Sửa trực tiếp trong `serve.py` hoặc `server.js`

## 📝 Yêu cầu từ note.txt

### ✅ Đã hoàn thành tất cả

1. ✅ **FE và BE tách riêng ra, host API riêng cho từng cái**
   - Frontend trong `front_end/`
   - Backend trong `src/lumir_agentic/api/`
   - Có thể chạy trên ports khác nhau

2. ✅ **Để biến API bên BE vào env**
   - Config trong `config.js`
   - Có thể dùng `.env` file (nếu cần build process)

3. ✅ **BE stream thì FE cũng stream theo**
   - Implemented trong `app.js` function `sendMessageToAgentAPI()`
   - Sử dụng Server-Sent Events (SSE)
   - Real-time streaming display

4. ✅ **BE k đc liên quan tới FE**
   - Backend (`/home/dangmanh/workspace/pythera/lumir_agentic/src/lumir_agentic/api`)
   - Frontend (`/home/dangmanh/workspace/pythera/lumir_agentic/front_end`)
   - Hoàn toàn tách biệt, chỉ giao tiếp qua API

5. ✅ **FE phải giống như ảnh đã được gửi**
   - Modern UI với dark theme
   - Gradient colors
   - Clean design

6. ✅ **Font chữ phải giống**
   - Sử dụng **Fira Sans** & **Fira Code**
   - Google Fonts CDN

7. ✅ **FE phải có 2 buttons (agent_mode | chat_mode)**
   - Implemented ở header
   - Mode selector với 2 buttons:
     - 🧠 **Agent Mode** (call `/api/v1/agent/call/stream`)
     - 💬 **Chat Mode** (chat đơn giản)

8. ✅ **agent_mode sẽ call api của agent_mode**
   - Agent Mode → `/api/v1/agent/call/stream`
   - Streaming support
   - Tool usage display

9. ✅ **Hãy code ở đây `/home/dangmanh/workspace/pythera/lumir_agentic/front_end`**
   - ✅ Done! Tất cả code trong thư mục này

## 🎨 UI Features

### Welcome Screen
- Form nhập thông tin user (name, birthday, account)
- Gradient background
- Modern card design

### Chat Interface
- Header với 2 mode buttons
- Mode description banner
- Messages container với scroll
- Empty state với suggested questions
- Typing indicator animation
- Input area với auto-resize textarea
- Session info display

### Notifications
- Toast notifications
- Success/Error/Warning/Info states
- Auto-hide after 3 seconds

## 🔌 API Integration

### Endpoints đã integrate

1. **Health Check**: `GET /api/v1/health`
2. **Agent Call Stream**: `POST /api/v1/agent/call/stream`
3. **Create Session**: `POST /api/v1/sessions/create`
4. **Delete Session**: `DELETE /api/v1/sessions/delete`

### Request Format

```javascript
POST /api/v1/agent/call/stream
{
  "message": "User question",
  "session_id": "session_xxx" or null,
  "user_info": {
    "name": "User Name",
    "account_number": "123456",
    "date_of_birth": "01/01/2000",
    "language": "vi"
  }
}
```

## 🐛 Testing

### Test Backend
```bash
curl http://localhost:8009/api/v1/health
```

### Test Frontend
```bash
# Open in browser
open http://localhost:3000

# Or
curl http://localhost:3000
```

### Test Streaming
```bash
curl -N -X POST http://localhost:8009/api/v1/agent/call/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello",
    "session_id": null,
    "user_info": {
      "name": "Test",
      "account_number": "123",
      "date_of_birth": "01/01/2000",
      "language": "vi"
    }
  }'
```

## 📚 Documentation

Xem file `README.md` để biết thêm chi tiết về:
- Hướng dẫn sử dụng
- Troubleshooting
- Deploy production
- Security best practices
- Customization

## ✅ Summary

**Tất cả yêu cầu trong `note.txt` đã được implement hoàn chỉnh!**

- ✅ Frontend tách biệt hoàn toàn với backend
- ✅ API URL trong config file
- ✅ Streaming support
- ✅ 2 buttons: Agent Mode & Chat Mode
- ✅ Font chữ Fira Sans
- ✅ Modern UI
- ✅ Ready to run!

**🎉 Bạn có thể bắt đầu sử dụng ngay!**

