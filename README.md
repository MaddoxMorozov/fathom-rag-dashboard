# Fathom RAG Dashboard 🎙️

A feature-rich web dashboard for browsing, searching, and chatting with your Fathom meeting transcripts using RAG (Retrieval-Augmented Generation).

![Dashboard Screenshot](https://raw.githubusercontent.com/placeholder/repo/main/static/dashboard_preview.png)
_(Note: Replace with actual screenshot URL after pushing)_

## ✨ Features

- **📊 Meeting Dashboard**: View all synced meetings with metadata (title, date, participants, duration).
- **🔎 deeply Search**: Filter meetings by keyword or participant name.
- **💬 AI Chat (RAG)**: Chat with your meeting transcripts using Google Gemini or OpenAI.
- **🎯 Selective Context**: Select specific meetings to "chat" with, or search across your entire history.
- **🔄 Auto-Sync**: Background scheduler keeps your local data in sync with Fathom every 30 minutes.
- **🌑 Dark Mode**: Premium glassmorphism UI design.

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- Fathom API Key
- Google Gemini API Key (or OpenAI Key)

### Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/yourusername/fathom-rag-dashboard.git
   cd fathom-rag-dashboard
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment**
   Create a `.env` file based on `.env.example`:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` with your API keys:
   ```env
   FATHOM_API_KEY=your_fathom_key
   GOOGLE_API_KEY=your_google_key
   ```

### Running Locally

Start the web dashboard (default):

```bash
python main.py
```

Access at: `http://localhost:8000`

Other modes:

```bash
# Interactive CLI only
python main.py --cli

# Scheduler only
python main.py --scheduler
```

## ☁️ Deployment (Render)

This project is configured for deployment on [Render](https://render.com).

1. **Create a new Web Service** on Render connected to your GitHub repo.
2. **Environment Variables**: Add your `FATHOM_API_KEY` and `GOOGLE_API_KEY` in the Render dashboard.
3. **Build Command**: `pip install -r requirements.txt`
4. **Start Command**: `python main.py`

Alternatively, use the provided `render.yaml` for Blueprint deployment.

## 🛠️ Tech Stack

- **Backend**: FastAPI, Uvicorn, APScheduler
- **RAG**: LangChain, Qdrant (Vector DB), Google Gemini / OpenAI
- **Frontend**: Vanilla JS, Glassmorphism CSS
- **Deployment**: Render

## 📂 Project Structure

```
├── src/
│   ├── web.py          # FastAPI application
│   ├── sync.py         # Fathom sync logic
│   ├── rag_engine.py   # RAG & Vector DB logic
│   └── ...
├── static/             # Frontend assets (HTML/CSS/JS)
├── data/               # Local storage (transcripts, vector db)
├── main.py             # Entry point
└── render.yaml         # Render deployment config
```

## 📄 License

MIT
