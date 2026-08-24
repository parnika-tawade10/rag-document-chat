from fastapi import APIRouter, HTTPException

from app.schemas import ChatRequest, ChatResponse, SourceChunk
from app.services.rag_chain import get_rag_chain

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/ask", response_model=ChatResponse)
async def ask_question(request: ChatRequest):
    """Ask a natural-language question. Retrieves the most relevant chunks
    from the vector store, feeds them + the question to Gemini, and
    returns the answer along with which chunks were used (citations)."""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    try:
        chain = get_rag_chain(document_id=request.document_id)
        result = chain.invoke({"input": request.question})

        sources = [
            SourceChunk(
                content=doc.page_content[:300],
                filename=doc.metadata.get("filename", "unknown"),
                chunk_index=i,
            )
            for i, doc in enumerate(result.get("context", []))
        ]

        return ChatResponse(answer=result["answer"], sources=sources)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to answer question: {str(e)}")
