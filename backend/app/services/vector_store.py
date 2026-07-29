import os
import json
from typing import List, Dict, Any, Tuple
from datetime import datetime
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.vectorstores import FAISS
from app.services.embedding_service import EmbeddingService
from app.config import config
import logging

logger = logging.getLogger(__name__)

class VectorStore:
    _instance = None
    _stores = {}
    _metadata = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        self.embeddings = EmbeddingService().get_embeddings()
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        self._load_persisted()
    
    def _load_persisted(self):
        if not os.path.exists(config.VECTOR_STORE_PATH):
            os.makedirs(config.VECTOR_STORE_PATH, exist_ok=True)
            return
        
        metadata_path = os.path.join(config.VECTOR_STORE_PATH, "metadata.json")
        if os.path.exists(metadata_path):
            with open(metadata_path, "r") as f:
                self._metadata = json.load(f)
            
            for doc_id in self._metadata.keys():
                store_path = os.path.join(config.VECTOR_STORE_PATH, doc_id)
                if os.path.exists(store_path):
                    try:
                        self._stores[doc_id] = FAISS.load_local(
                            store_path, self.embeddings, allow_dangerous_deserialization=True
                        )
                    except Exception as e:
                        logger.error(f"Error loading {doc_id}: {e}")
    
    def _persist(self, doc_id: str):
        store_path = os.path.join(config.VECTOR_STORE_PATH, doc_id)
        os.makedirs(store_path, exist_ok=True)
        self._stores[doc_id].save_local(store_path)
        
        metadata_path = os.path.join(config.VECTOR_STORE_PATH, "metadata.json")
        with open(metadata_path, "w") as f:
            json.dump(self._metadata, f, indent=2)
    
    def process_document(self, doc_id: str, text: str, metadata: Dict[str, Any]) -> int:
        chunks = self.text_splitter.split_text(text)
        
        metadatas = [{"chunk_id": i, "document_id": doc_id} for i in range(len(chunks))]
        
        vector_store = FAISS.from_texts(
            texts=chunks,
            embedding=self.embeddings,
            metadatas=metadatas
        )
        
        self._stores[doc_id] = vector_store
        self._metadata[doc_id] = {
            **metadata,
            "chunk_count": len(chunks),
            "created_at": datetime.now().isoformat()
        }
        
        self._persist(doc_id)
        return len(chunks)
    
    def search(self, doc_id: str, query: str, top_k: int = 4) -> List[Tuple[str, Dict[str, Any], float]]:
        if doc_id not in self._stores:
            raise ValueError(f"Document {doc_id} not found")
        
        results = self._stores[doc_id].similarity_search_with_score(query, k=top_k)
        
        formatted = []
        for doc, score in results:
            similarity = 1 / (1 + score)
            formatted.append((doc.page_content, doc.metadata, similarity))
        
        return formatted
    
    def delete_document(self, doc_id: str):
        if doc_id in self._stores:
            del self._stores[doc_id]
        if doc_id in self._metadata:
            del self._metadata[doc_id]
        
        store_path = os.path.join(config.VECTOR_STORE_PATH, doc_id)
        if os.path.exists(store_path):
            import shutil
            shutil.rmtree(store_path)
        
        metadata_path = os.path.join(config.VECTOR_STORE_PATH, "metadata.json")
        if os.path.exists(metadata_path):
            with open(metadata_path, "w") as f:
                json.dump(self._metadata, f, indent=2)
    
    def get_document_info(self, doc_id: str):
        return self._metadata.get(doc_id)
    
    def list_documents(self) -> List[Dict[str, Any]]:
        return [{"id": doc_id, **meta} for doc_id, meta in self._metadata.items()]