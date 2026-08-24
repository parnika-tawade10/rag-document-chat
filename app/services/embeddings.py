from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.config import settings


def get_embeddings_model():
    """Gemini's embedding model — turns text into vectors for similarity search."""
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=settings.GOOGLE_API_KEY,
    )




