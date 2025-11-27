# AI Teams Platform

A powerful web platform for managing AI teams with a Manager and multiple Employee agents working together.

## Features

- 🤖 **Multi-Agent System**: Manager orchestrates 3 specialized Employee agents (Research, Analysis, Fact-Check)
- 💬 **Real-time Chat**: WebSocket-based chat interface with live updates
- 📊 **Live Activity Monitoring**: Watch agents communicate in real-time
- 🎨 **Premium UI**: Modern dark mode with glassmorphism effects
- 💾 **Persistent History**: All chats and team interactions saved to SQLite
- ⚙️ **Configurable**: Customize models and thinking budget per session

## Quick Setup (Recommended)

**Important:** This project requires Python 3.11, 3.12, or 3.13 (NOT 3.14, as it's still in beta).

1. **Run the setup script:**
```powershell
.\setup.ps1
```

This will:
- Create a virtual environment with a stable Python version
- Install all backend dependencies
- Verify frontend dependencies

2. **Set your API key:**
```powershell
$env:POE_API_KEY="your-api-key-here"
```

3. **Start the backend** (in one terminal):
```powershell
.\start-backend.ps1
```

4. **Start the frontend** (in a NEW terminal):
```powershell
.\start-frontend.ps1
```

5. **Open your browser** to `http://localhost:5173`

---

## Manual Setup (Alternative)

### Backend

1. Install Python dependencies:
```bash
cd backend
pip install -r requirements.txt
```

2. Set your API key:
```bash
# Windows PowerShell
$env:POE_API_KEY="your-api-key-here"
```

3. Run the backend:
```bash
python -m uvicorn main:app --reload
```

Backend will run on `http://localhost:8000`

### Frontend

1. Install Node dependencies:
```bash
cd frontend
npm install
```

2. Run the development server:
```bash
npm run dev
```

Frontend will run on `http://localhost:5173`

## Usage

1. Open `http://localhost:5173` in your browser
2. Click "Start New Chat" to create a new session
3. Configure team settings (models, thinking budget) via the Settings button
4. Ask your AI team anything!
5. Watch the team activity panel to see agents collaborating in real-time

## Architecture

- **Backend**: FastAPI + SQLAlchemy + WebSockets
- **Frontend**: React + Vite
- **Database**: SQLite
- **AI Models**: Configurable (GPT-5, Claude Sonnet 4, etc.)
