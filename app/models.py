from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Document(Base):
    """Tracks metadata about each uploaded file.

    The actual text chunks + embeddings are stored separately by
    LangChain's PGVector store (in its own auto-created tables) — this
    table just tracks what was uploaded and its processing status.
    """
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    upload_date = Column(DateTime(timezone=True), server_default=func.now())
    num_chunks = Column(Integer, default=0)
    status = Column(String, default="processing")  # processing, ready, failed
