from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings


def load_and_split_pdf(file_path: str):
    """Load a PDF and split it into overlapping text chunks.

    Overlap matters: without it, a sentence that spans a chunk boundary
    loses context and retrieval quality drops. 200 chars of overlap on
    1000-char chunks is a common, safe default.
    """
    loader = PyPDFLoader(file_path)
    pages = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(pages)
    return chunks
