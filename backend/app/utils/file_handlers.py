import os
from fastapi import UploadFile, HTTPException
from app.config import config

class FileHandler:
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