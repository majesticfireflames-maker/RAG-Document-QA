from langchain.embeddings import HuggingFaceEmbeddings
from app.config import config
import logging

logger = logging.getLogger(__name__)

class EmbeddingService:
    _instance = None
    _embeddings = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._embeddings is None:
            logger.info(f"Loading embedding model: {config.EMBEDDING_MODEL}")
            self._embeddings = HuggingFaceEmbeddings(
                model_name=config.EMBEDDING_MODEL,
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
    
    def get_embeddings(self):
        return self._embeddings
    
    def embed_text(self, text: str):
        return self._embeddings.embed_query(text)