# Fake News Detector

An AI-powered fake news detection system using multi-model consensus via AICredits.in.

## Project Structure

```
fake-news-detector/
├── backend/
│   ├── main.py        ← FastAPI routes
│   ├── analyzer.py    ← AICredits multi-model logic
│   ├── scraper.py     ← URL scraping
│   ├── database.py    ← SQLite history
│   ├── evaluate.py    ← Evaluation script
│   └── .env           ← your API key (create from .env.example)
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── requirements.txt
└── README.md
```

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Create .env in backend folder
```
AICREDITS_API_KEY=your_aicredits_key_here
```
Get your key at: https://aicredits.in

### 3. Run the server
```bash
cd backend
uvicorn main:app --reload
```

### 4. Open browser
Visit: http://localhost:8000

## Models Used (via AICredits.in)
- GPT-4o (OpenAI)
- Claude Haiku (Anthropic)
- Gemini 2.0 Flash (Google)

## Features
- Multi-model consensus analysis
- URL scraping for news articles
- Scan history with SQLite
- Evaluation script for benchmarking
- Cyber-themed UI
