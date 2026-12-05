from pathlib import Path
from uuid import uuid4
import json
import shutil

import pymupdf
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from pdf_processor import process_pdf
from retrieval import CampusRetriever
from response_builder import build_response
from auth import create_user, authenticate, issue_token, current_user

app = FastAPI(
    title="Campus Compass AI",
    description="College-document question answering with page-level supporting evidence.",
    version="2.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Local hackathon setup; restrict before public deployment.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILE_BYTES = 20 * 1024 * 1024
META_PATH = UPLOAD_DIR / "documents.json"
retriever = CampusRetriever(threshold=0.10)
uploaded_documents = []
all_chunks = []


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


def _reindex():
    """Rebuild the in-memory search index from persisted uploaded PDFs."""
    global uploaded_documents, all_chunks
    uploaded_documents, all_chunks = [], []
    if META_PATH.exists():
        try:
            metadata = json.loads(META_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            metadata = []
    else:
        metadata = []

    known_files = set()
    for item in metadata:
        stored_name = item.get("stored_name", "")
        original_name = item.get("document", "")
        path = UPLOAD_DIR / stored_name
        if not stored_name or not original_name or not path.is_file():
            continue
        try:
            chunks = process_pdf(str(path), original_name)
        except Exception:
            continue
        if not chunks:
            continue
        known_files.add(stored_name)
        all_chunks.extend(chunks)
        uploaded_documents.append({
            "document": original_name,
            "total_chunks": len(chunks),
            "pages": item.get("pages", None),
            "size_bytes": path.stat().st_size,
            "stored_name": stored_name,
        })
    # Keep metadata limited to files that can actually be indexed.
    clean_meta = [m for m in metadata if m.get("stored_name") in known_files]
    META_PATH.write_text(json.dumps(clean_meta, indent=2), encoding="utf-8")
    retriever.index_documents(all_chunks)


def _save_metadata():
    items = []
    for doc in uploaded_documents:
        stored_name = doc.get("stored_name")
        if stored_name:
            items.append({
                "document": doc["document"],
                "stored_name": stored_name,
                "pages": doc.get("pages"),
            })
    META_PATH.write_text(json.dumps(items, indent=2), encoding="utf-8")


@app.on_event("startup")
def startup_event():
    _reindex()


@app.get("/")
def root():
    return {"name": "Campus Compass AI", "status": "running", "docs": "/docs"}




@app.post("/auth/register")
def register(request: RegisterRequest):
    email = request.email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    if len(request.password) < 8:
        raise HTTPException(status_code=400, detail="Password must contain at least 8 characters.")
    user = create_user(request.name, email, request.password)
    return {"access_token": issue_token(user), "token_type": "bearer", "user": user}


@app.post("/auth/login")
def login(request: LoginRequest):
    user = authenticate(request.email, request.password)
    return {"access_token": issue_token(user), "token_type": "bearer", "user": user}


@app.get("/auth/me")
def me(user: dict = Depends(current_user)):
    return {"user": user}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "message": "Campus Compass AI backend is running",
        "documents": len(uploaded_documents),
        "chunks": len(all_chunks),
    }


@app.get("/stats")
def stats(user: dict = Depends(current_user)):
    return {
        "total_documents": len(uploaded_documents),
        "total_chunks": len(all_chunks),
        "total_pages": sum(d.get("pages") or 0 for d in uploaded_documents),
    }


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...), user: dict = Depends(current_user)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")
    original_name = Path(file.filename).name
    stored_name = f"{uuid4().hex}_{original_name}"
    file_path = UPLOAD_DIR / stored_name
    try:
        content = await file.read(MAX_FILE_BYTES + 1)
        if len(content) > MAX_FILE_BYTES:
            raise HTTPException(status_code=413, detail="PDF must be 20 MB or smaller.")
        if not content.startswith(b"%PDF-"):
            raise HTTPException(status_code=400, detail="The selected file is not a valid PDF.")
        file_path.write_bytes(content)
        try:
            with pymupdf.open(file_path) as pdf:
                page_count = pdf.page_count
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not read this PDF: {exc}")
        chunks = process_pdf(str(file_path), original_name)
        if not chunks:
            raise HTTPException(status_code=400, detail="No readable text found. Scanned PDFs need OCR before they can be searched.")
    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Could not process PDF: {exc}")
    finally:
        await file.close()

    # Replace a previously uploaded file with the same visible filename.
    old = next((d for d in uploaded_documents if d["document"] == original_name), None)
    if old:
        old_path = UPLOAD_DIR / old.get("stored_name", "")
        old_path.unlink(missing_ok=True)
        uploaded_documents.remove(old)
        all_chunks[:] = [c for c in all_chunks if c.get("document") != original_name]

    all_chunks.extend(chunks)
    uploaded_documents.append({
        "document": original_name,
        "total_chunks": len(chunks),
        "pages": page_count,
        "size_bytes": len(content),
        "stored_name": stored_name,
    })
    retriever.index_documents(all_chunks)
    _save_metadata()
    return {
        "status": "success",
        "message": "PDF uploaded and indexed successfully.",
        "document": original_name,
        "pages": page_count,
        "chunks_added": len(chunks),
        "total_indexed_chunks": len(all_chunks),
    }


@app.get("/documents")
def get_documents(user: dict = Depends(current_user)):
    public_docs = [{k: v for k, v in d.items() if k != "stored_name"} for d in uploaded_documents]
    return {"documents": public_docs, "total_documents": len(public_docs), "total_chunks": len(all_chunks)}


@app.delete("/documents/{document_name}")
def delete_document(document_name: str, user: dict = Depends(current_user)):
    global all_chunks
    target = next((d for d in uploaded_documents if d["document"] == document_name), None)
    if not target:
        raise HTTPException(status_code=404, detail="Document not found.")
    (UPLOAD_DIR / target.get("stored_name", "")).unlink(missing_ok=True)
    uploaded_documents.remove(target)
    all_chunks = [c for c in all_chunks if c.get("document") != document_name]
    retriever.index_documents(all_chunks)
    _save_metadata()
    return {"status": "success", "message": f"{document_name} was removed."}


@app.get("/chunks")
def get_chunks(user: dict = Depends(current_user)):
    return {"chunks": all_chunks, "total_chunks": len(all_chunks)}


@app.post("/ask")
def ask_question(request: AskRequest, user: dict = Depends(current_user)):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    if not all_chunks:
        return {
            "status": "not_found",
            "answer": "Upload a text-based college PDF first, then ask your question.",
            "answer_type": "not_found",
            "sources": [],
            "question": question,
        }
    result = retriever.answer_question(question, top_k=5)
    result["question"] = question
    return build_response(result)
