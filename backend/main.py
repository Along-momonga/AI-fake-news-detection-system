from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from analyzer import analyze_text
from scraper import scrape_url
from database import save_analysis, get_history, delete_history_item, clear_all_history

app = FastAPI(title="Fake News Detector API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="../frontend"), name="static")

class TextRequest(BaseModel):
    text: str

class UrlRequest(BaseModel):
    url: str

@app.get("/")
def serve_frontend():
    return FileResponse("../frontend/index.html")

@app.post("/analyze")
async def analyze(request: TextRequest):
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")
    try:
        result = await analyze_text(request.text)
        save_analysis("text", request.text, result)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze-url")
async def analyze_url(request: UrlRequest):
    if not request.url.strip():
        raise HTTPException(status_code=400, detail="URL cannot be empty.")
    scraped = scrape_url(request.url)
    if not scraped["success"]:
        raise HTTPException(status_code=422, detail=scraped["error"])
    try:
        result = await analyze_text(scraped["text"], source_url=request.url, title=scraped.get("title"))
        result["scraped_title"] = scraped.get("title", "")
        save_analysis("url", scraped["text"], result, source_url=request.url)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history")
def history(limit: int = 20):
    return get_history(limit)

@app.delete("/history/{item_id}")
def delete_item(item_id: int):
    success = delete_history_item(item_id)
    if not success:
        raise HTTPException(status_code=404, detail="Item not found.")
    return {"deleted": True}

@app.delete("/history")
def clear_history():
    clear_all_history()
    return {"cleared": True}

@app.get("/health")
def health():
    return {"status": "ok"}
