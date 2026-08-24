from typing import Optional

from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import settings
from app.services.vector_store import get_vector_store

PROMPT_TEMPLATE = """You are a helpful assistant answering questions about uploaded documents.
Use the context below whenever it contains relevant information. If the context does not contain the answer, still answer the question using your general knowledge and clearly begin with "This is not stated in the uploaded documents:". Never refuse to answer only because the documents do not cover the topic. Do not invent facts about the uploaded documents.

Context:
{context}

Question: {input}

Answer:"""


def get_rag_chain(document_id: Optional[int] = None):
    """Builds the retrieval -> prompt -> LLM pipeline.

    If document_id is given, retrieval is filtered to chunks from just
    that document (useful once a user has uploaded several files and
    wants to ask about one specifically).
    """
    vector_store = get_vector_store()

    search_kwargs = {"k": 4}  # retrieve top 4 most relevant chunks
    if document_id is not None:
        search_kwargs["filter"] = {"document_id": document_id}

    retriever = vector_store.as_retriever(search_kwargs=search_kwargs)

    llm = ChatGoogleGenerativeAI(
        model="gemini-3.6-flash",
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0.2,  # low temperature: we want factual, not creative
    )

    prompt = PromptTemplate(
        template=PROMPT_TEMPLATE,
        input_variables=["context", "input"],
    )

    document_chain = create_stuff_documents_chain(llm, prompt)
    return create_retrieval_chain(retriever, document_chain)
