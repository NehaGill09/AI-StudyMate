import io
import logging
import time

import fitz
import pytesseract
import redis
from PIL import Image
from sqlalchemy import select

from app.config import get_settings
from app.database import SessionLocal
from app.models import StudyDocument, utc_now
from app.ocr_queue import QUEUE_NAME

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("studymate.ocr")
MAX_PAGES = 100
MAX_TEXT_CHARS = 500_000
RENDER_DPI = 180


def extract_scanned_pdf(pdf_bytes: bytes) -> str:
    pdf = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        if pdf.page_count > MAX_PAGES:
            raise ValueError(f"PDF has {pdf.page_count} pages; OCR is limited to {MAX_PAGES} pages.")
        chunks = []
        for page_number, page in enumerate(pdf):
            pixmap = page.get_pixmap(dpi=RENDER_DPI, alpha=False)
            image = Image.open(io.BytesIO(pixmap.tobytes("png")))
            text = pytesseract.image_to_string(image, lang="eng")
            if text.strip():
                chunks.append(text.strip())
            if sum(len(chunk) for chunk in chunks) > MAX_TEXT_CHARS:
                break
            logger.info("OCR processed page %s/%s", page_number + 1, pdf.page_count)
        return "\n\n".join(chunks)[:MAX_TEXT_CHARS]
    finally:
        pdf.close()


def process_document(document_id: int) -> None:
    with SessionLocal() as db:
        doc = db.scalar(select(StudyDocument).where(StudyDocument.id == document_id))
        if doc is None or doc.processing_status not in {"queued", "running"}:
            return
        if not doc.source_data:
            doc.processing_status = "failed"
            doc.processing_error = "The original PDF is unavailable for OCR."
            db.commit()
            return
        doc.processing_status = "running"
        doc.processing_error = ""
        db.commit()
        try:
            extracted = extract_scanned_pdf(doc.source_data)
            if not extracted.strip():
                raise ValueError("OCR did not detect readable text. Check image quality or language.")
            doc.content = extracted
            doc.character_count = len(extracted)
            doc.processing_status = "ready"
            doc.processing_error = ""
            doc.processed_at = utc_now()
            doc.source_data = None
        except Exception as exc:
            logger.exception("OCR failed for document %s", document_id)
            doc.processing_status = "failed"
            doc.processing_error = str(exc)[:500]
            doc.source_data = None
        db.commit()


def main() -> None:
    client = redis.Redis.from_url(get_settings().redis_url, decode_responses=True)
    logger.info("OCR worker started; queue=%s", QUEUE_NAME)
    while True:
        try:
            item = client.brpop(QUEUE_NAME, timeout=5)
            if item:
                process_document(int(item[1]))
        except (ValueError, TypeError):
            logger.exception("Discarding malformed OCR queue item")
        except Exception:
            logger.exception("OCR worker loop error")
            time.sleep(2)


if __name__ == "__main__":
    main()
