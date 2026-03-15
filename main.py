"""
AI-Based Automatic Document Summarizer — FastAPI Application
"""

import os
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

from services.document_parser import DocumentParser
from services.summarizer import SummarizerService

# ── App setup ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="AI Document Summarizer", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Lazy-init summarizer (only when first request comes in, so server starts even without API key)
_summarizer: Optional[SummarizerService] = None


def get_summarizer() -> SummarizerService:
    global _summarizer
    if _summarizer is None:
        _summarizer = SummarizerService()
    return _summarizer


# ── Routes ─────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main page."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/api/summarize")
async def summarize(
    text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    doc_type: str = Form("Academic"),
    summary_length: str = Form("detailed"),
    title: Optional[str] = Form(None),
    author: Optional[str] = Form(None),
    date: Optional[str] = Form(None),
    extract_case_law: bool = Form(False),
    extract_research: bool = Form(False),
    bullet_abstract: bool = Form(False),
):
    """
    Summarize a document.
    Accepts either pasted text or an uploaded PDF file.
    """
    parser = DocumentParser()

    # Parse input
    try:
        if file and file.filename:
            file_bytes = await file.read()
            doc_text = parser.parse(file_bytes=file_bytes, filename=file.filename)
        elif text and text.strip():
            doc_text = parser.parse(text=text)
        else:
            raise HTTPException(status_code=400, detail="No document content provided. Paste text or upload a file.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error parsing document: {str(e)}")

    if not doc_text or len(doc_text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Document text is too short to summarize.")

    # Chunk if needed
    chunks = parser.chunk_text(doc_text)

    # Summarize
    try:
        summarizer = get_summarizer()
        result = summarizer.summarize_chunks(
            chunks,
            doc_type=doc_type,
            summary_length=summary_length,
            title=title or None,
            author=author or None,
            date=date or None,
            extract_case_law=extract_case_law,
            extract_research=extract_research,
            bullet_abstract=bullet_abstract,
        )
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")

    return JSONResponse(content=result)


# ── Run ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
