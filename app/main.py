from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.routers import documents, chat

app = FastAPI(
    title="RAG Document Chat",
    description="Upload PDFs and ask natural-language questions answered from their content.",
    version="1.0.0",
)

app.include_router(documents.router)
app.include_router(chat.router)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")


@app.get("/")
def root():
    return FileResponse(Path(__file__).parent / "static" / "index.html")
