import time
from langchain.prompts import PromptTemplate
from langchain_community.llms import HuggingFacePipeline
from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM
from app.services.vector_store import VectorStore
from app.models.schemas import SourceReference, QuestionResponse
from app.config import config
import logging

logger = logging.getLogger(__name__)

class RAGService:
    _instance = None
    _llm = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._llm is None:
            self._initialize_llm()
        self.vector_store = VectorStore()
    
    def _initialize_llm(self):
        try:
            logger.info(f"Loading LLM: {config.LLM_MODEL}")
            model_name = config.LLM_MODEL
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
            
            pipe = pipeline(
                "text2text-generation",
                model=model,
                tokenizer=tokenizer,
                max_length=512,
                temperature=0.1,
                device=-1
            )
            self._llm = HuggingFacePipeline(pipeline=pipe)
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            logger.info("Using fallback model...")
            pipe = pipeline("text2text-generation", model="google/flan-t5-small", device=-1)
            self._llm = HuggingFacePipeline(pipeline=pipe)
    
    def _build_prompt(self, context: str, question: str) -> str:
        return f"""Answer based ONLY on the context below. If the answer isn't in the context, say "I don't have enough information."

Context:
{context}

Question: {question}

Answer:"""
    
    def answer_question(self, question: str, document_id: str, top_k: int = 4) -> QuestionResponse:
        start_time = time.time()
        
        try:
            results = self.vector_store.search(document_id, question, top_k)
            
            if not results:
                return QuestionResponse(
                    answer="No relevant information found in the document.",
                    sources=[],
                    processing_time=time.time() - start_time
                )
            
            context_parts = []
            sources = []
            
            for content, metadata, score in results:
                context_parts.append(content)
                sources.append(SourceReference(
                    content=content[:200] + "...",
                    page=metadata.get("page"),
                    chunk_id=metadata.get("chunk_id", 0),
                    score=float(score)
                ))
            
            context = "\n\n".join(context_parts)
            prompt = self._build_prompt(context, question)
            
            answer = self._llm(prompt)
            if isinstance(answer, list):
                answer = answer[0].get('generated_text', '')
            
            avg_score = sum(s.score for s in sources) / len(sources) if sources else 0
            
            return QuestionResponse(
                answer=answer.strip(),
                sources=sources,
                confidence_score=avg_score,
                processing_time=time.time() - start_time
            )
        except Exception as e:
            logger.error(f"Error: {e}")
            return QuestionResponse(
                answer=f"Error: {str(e)}",
                sources=[],
                processing_time=time.time() - start_time
            )