from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import StudyDocument, User

router = APIRouter(prefix="/documents", tags=["study library"])
ALLOWED = {".txt", ".md", ".pdf", ".docx"}


def extract_text(filename: str, content: bytes) -> str:
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix in {".txt", ".md"}:
        return content.decode("utf-8-sig", errors="replace")
    if suffix == ".pdf":
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported.")
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == ".docx":
        from docx import Document
        import io
        document = Document(io.BytesIO(content))
        return "\n".join(p.text for p in document.paragraphs)
    raise ValueError("Supported file types are PDF, DOCX, TXT and Markdown.")


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    filename = (file.filename or "study-material").replace("\\", "/").split("/")[-1][:255]
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in ALLOWED:
        raise HTTPException(status_code=415, detail="Supported file types are PDF, DOCX, TXT and Markdown.")
    settings = get_settings()
    raw = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds the {settings.max_upload_mb} MB upload limit.")
    if not raw:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    try:
        extracted = extract_text(filename, raw).strip()
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not read this document: {str(exc)[:180]}")
    if not extracted:
        raise HTTPException(status_code=422, detail="No readable text was found. Scanned PDFs need OCR, which is not enabled yet.")
    if len(extracted) > 500_000:
        extracted = extracted[:500_000]
    doc = StudyDocument(user_id=user.id, filename=filename, file_type=suffix[1:], content=extracted, character_count=len(extracted))
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {"id": doc.id, "filename": doc.filename, "file_type": doc.file_type, "character_count": doc.character_count, "created_at": doc.created_at}


@router.get("")
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = db.scalars(select(StudyDocument).where(StudyDocument.user_id == user.id).order_by(StudyDocument.created_at.desc())).all()
    return [{"id": d.id, "filename": d.filename, "file_type": d.file_type, "character_count": d.character_count, "created_at": d.created_at} for d in docs]


@router.get("/{document_id}")
def get_document(document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.scalar(select(StudyDocument).where(StudyDocument.id == document_id, StudyDocument.user_id == user.id))
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"id": doc.id, "filename": doc.filename, "file_type": doc.file_type, "content": doc.content, "character_count": doc.character_count, "created_at": doc.created_at}


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.scalar(select(StudyDocument).where(StudyDocument.id == document_id, StudyDocument.user_id == user.id))
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    db.delete(doc)
    db.commit()
