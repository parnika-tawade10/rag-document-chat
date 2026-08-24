import pickle
from pathlib import Path
from typing import Any

from langchain_community.vectorstores import PGVector
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from sqlalchemy import text

from app.config import settings
from app.database import engine
from app.services.embeddings import get_embeddings_model

LOCAL_STORE_PATH = Path("uploads") / "local_vector_store.pkl"


class PersistentRetriever(BaseRetriever):
    store: "PersistentVectorStore"
    search_kwargs: dict[str, Any]

    def _get_relevant_documents(self, query: str, *, run_manager=None):
        return self.store.similarity_search(query, **self.search_kwargs)


class PersistentVectorStore:
    def __init__(self, embeddings):
        self.embeddings = embeddings
        self.records = []
        if LOCAL_STORE_PATH.exists():
            with LOCAL_STORE_PATH.open("rb") as file_handle:
                self.records = pickle.load(file_handle)

    def add_documents(self, documents):
        vectors = self.embeddings.embed_documents([document.page_content for document in documents])
        self.records.extend(
            {
                "content": document.page_content,
                "metadata": document.metadata,
                "vector": vector,
            }
            for document, vector in zip(documents, vectors)
        )
        LOCAL_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOCAL_STORE_PATH.open("wb") as file_handle:
            pickle.dump(self.records, file_handle)

    def similarity_search(self, query, k=4, filter=None):
        if not self.records:
            return []
        query_vector = self.embeddings.embed_query(query)
        candidates = self.records
        if filter:
            if callable(filter):
                candidates = [
                    record for record in candidates
                    if filter(Document(page_content=record["content"], metadata=record["metadata"]))
                ]
            else:
                candidates = [
                    record for record in candidates
                    if all(record["metadata"].get(key) == value for key, value in filter.items())
                ]

        def cosine_similarity(record):
            dot_product = sum(left * right for left, right in zip(query_vector, record["vector"]))
            query_length = sum(value * value for value in query_vector) ** 0.5
            record_length = sum(value * value for value in record["vector"]) ** 0.5
            return dot_product / (query_length * record_length) if query_length and record_length else 0

        ranked = sorted(candidates, key=cosine_similarity, reverse=True)[:k]
        return [Document(page_content=record["content"], metadata=record["metadata"]) for record in ranked]

    def as_retriever(self, search_kwargs=None):
        return PersistentRetriever(store=self, search_kwargs=search_kwargs or {})


def get_vector_store():
    """Return the PostgreSQL vector store, or a local development fallback.

    LangChain's PGVector handles creating its own tables on first use
    (for storing chunk text + embedding vectors + metadata), keyed by
    COLLECTION_NAME so multiple projects could share one DB safely.

    A local file-backed store keeps the app usable when PostgreSQL is running
    without the optional pgvector extension. Its contents persist in uploads/.
    """
    embeddings = get_embeddings_model()

    with engine.connect() as connection:
        has_pgvector = connection.execute(
            text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')")
        ).scalar()

    if not has_pgvector:
        return PersistentVectorStore(embeddings)

    return PGVector(
        connection_string=settings.DATABASE_URL,
        embedding_function=embeddings,
        collection_name=settings.COLLECTION_NAME,
    )
