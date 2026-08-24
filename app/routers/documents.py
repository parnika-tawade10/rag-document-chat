import os
import shutil
from typing import List

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db, engine, Base
from app.models import Document
from app.schemas import DocumentResponse
from app.services.document_processor import load_and_split_pdf
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Creates the `documents` table on startup if it doesn't exist yet.
Base.metadata.create_all(bind=engine)


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload a PDF: save it, extract + chunk the text, embed the chunks,
    and store them in the vector store. This is the ingestion pipeline."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported right now")

    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    doc = Document(filename=file.filename, status="processing")
    db.add(doc)
    db.commit()
    db.refresh(doc)

    try:
        chunks = load_and_split_pdf(file_path)

        # Tag every chunk with which document it came from, so we can
        # later filter retrieval to one document if needed, and show
        # citations back to the user.
        for chunk in chunks:
            chunk.metadata["document_id"] = doc.id
            chunk.metadata["filename"] = file.filename

        vector_store = get_vector_store()
        vector_store.add_documents(chunks)

        doc.num_chunks = len(chunks)
        doc.status = "ready"
        db.commit()
        db.refresh(doc)

    except Exception as e:
        doc.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")

    return doc


@router.get("/", response_model=List[DocumentResponse])
def list_documents(db: Session = Depends(get_db)):
    """List all uploaded documents and their processing status."""
    return db.query(Document).order_by(Document.upload_date.desc()).all()
