"""
Chatbot router: chat UI, chat API, and document upload.
"""

import shutil
from pathlib import Path

from fastapi import APIRouter, Request, Depends, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_admin
from app.database import get_db
from app.models import User, Document
from app.rag_pipeline import query_rag, add_document

DOCUMENTS_DIR = Path(__file__).resolve().parent.parent / "documents"

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/chatbot", response_class=HTMLResponse)
async def chatbot_page(request: Request, current_user: User = Depends(get_current_user)):
    return templates.TemplateResponse(
        name="chatbot.html", request=request, context={"user": current_user},
    )


@router.post("/chat")
async def chat(request: Request, current_user: User = Depends(get_current_user)):
    body = await request.json()
    question = body.get("question", "").strip()
    if not question:
        return JSONResponse(status_code=400, content={"error": "Question is empty."})
    answer = query_rag(question)
    return JSONResponse(content={"answer": answer})


@router.post("/upload_policy")
async def upload_policy(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    allowed = {".pdf", ".txt", ".text"}
    ext = Path(file.filename).suffix.lower()
    if ext not in allowed:
        return JSONResponse(status_code=400, content={"error": f"Unsupported type: {ext}"})

    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
    dest = DOCUMENTS_DIR / file.filename
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Track in DB
    doc = Document(file_name=file.filename)
    db.add(doc)
    db.commit()

    # Rebuild index
    ok = add_document(str(dest))
    if ok:
        return JSONResponse(content={"message": f"'{file.filename}' uploaded and indexed!"})
    return JSONResponse(status_code=500, content={"error": "Indexing failed."})
