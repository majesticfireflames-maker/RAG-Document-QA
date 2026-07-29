from fastapi import APIRouter, UploadFile, File, HTTPException
import uuid
from datetime import datetime

from app.models.schemas import *
from app.services import DocumentProcessor, RAGService, VectorStore

router = APIRouter()
rag_service = RAGService()
vector_store = VectorStore()
doc_processor = DocumentProcessor()

@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    try:
        doc_processor.validate_file(file)
        doc_id = str(uuid.uuid4())
        
        text = await doc_processor.extract_text(file)
        metadata = {"filename": file.filename}
        
        chunk_count = vector_store.process_document(doc_id, text, metadata)
        
        return DocumentUploadResponse(
            document_id=doc_id,
            filename=file.filename,
            status=DocumentStatus.READY,
            chunk_count=chunk_count,
            message="Document processed successfully"
        )
    except Exception as e:
        raise HTTPException(500, str(e))

@router.post("/documents/{doc_id}/ask", response_model=QuestionResponse)
async def ask_question(doc_id: str, request: QuestionRequest):
    try:
        if not vector_store.get_document_info(doc_id):
            raise HTTPException(404, "Document not found")
        
        return rag_service.answer_question(
            question=request.question,
            document_id=doc_id,
            top_k=request.top_k
        )
    except Exception as e:
        raise HTTPException(500, str(e))

@router.get("/documents", response_model=list[Document])
async def list_documents():
    try:
        docs = vector_store.list_documents()
        return [
            Document(
                id=doc["id"],
                filename=doc.get("filename", "Unknown"),
                status=DocumentStatus.READY,
                chunk_count=doc.get("chunk_count"),
                created_at=datetime.fromisoformat(doc.get("created_at", datetime.now().isoformat())),
                updated_at=datetime.fromisoformat(doc.get("created_at", datetime.now().isoformat()))
            )
            for doc in docs
        ]
    except Exception as e:
        raise HTTPException(500, str(e))

@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    try:
        if not vector_store.get_document_info(doc_id):
            raise HTTPException(404, "Document not found")
        
        vector_store.delete_document(doc_id)
        return {"message": "Document deleted successfully"}
    except Exception as e:
        raise HTTPException(500, str(e))