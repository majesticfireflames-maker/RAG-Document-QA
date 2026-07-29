import os
import tempfile
import pypdf
import docx2txt
from fastapi import UploadFile, HTTPException
from app.config import config

class DocumentProcessor:
    @staticmethod
    def validate_file(file: UploadFile):
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)
        
        if size > config.MAX_FILE_SIZE:
            raise HTTPException(413, f"File too large. Max: {config.MAX_FILE_SIZE // (1024*1024)}MB")
        
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in config.ALLOWED_EXTENSIONS:
            raise HTTPException(415, f"File type not allowed. Allowed: {', '.join(config.ALLOWED_EXTENSIONS)}")
    
    @staticmethod
    async def extract_text(file: UploadFile) -> str:
        ext = os.path.splitext(file.filename)[1].lower()
        content = await file.read()
        
        if ext == ".pdf":
            return DocumentProcessor._extract_pdf(content)
        elif ext in [".docx", ".doc"]:
            return DocumentProcessor._extract_docx(content)
        elif ext == ".txt":
            return content.decode("utf-8")
        else:
            raise ValueError("Unsupported file type")
    
    @staticmethod
    def _extract_pdf(content: bytes) -> str:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        
        try:
            with open(tmp_path, "rb") as f:
                reader = pypdf.PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n"
                return text
        finally:
            os.unlink(tmp_path)
    
    @staticmethod
    def _extract_docx(content: bytes) -> str:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        
        try:
            return docx2txt.process(tmp_path)
        finally:
            os.unlink(tmp_path)