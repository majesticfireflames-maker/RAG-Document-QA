from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn
import tempfile
import os
from pypdf import PdfReader
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import requests
import json
from groq import Groq

app = FastAPI()
documents = {}
document_chunks = {}
document_texts = {}

# ============ BEAUTIFUL UI (SAME AS BEFORE) ============
HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>RAG Document Q&A</title>
    <meta charset="UTF-8">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 100%);
            color: #e0e0e0;
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 40px;
            border-radius: 20px;
            margin-bottom: 30px;
            text-align: center;
            box-shadow: 0 10px 40px rgba(102, 126, 234, 0.3);
        }
        
        .header h1 {
            font-size: 3rem;
            color: white;
        }
        
        .header p {
            color: rgba(255,255,255,0.9);
            font-size: 1.2rem;
            margin-top: 10px;
        }
        
        .grid {
            display: grid;
            grid-template-columns: 350px 1fr;
            gap: 30px;
        }
        
        .card {
            background: rgba(255,255,255,0.05);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 25px;
            border: 1px solid rgba(255,255,255,0.1);
        }
        
        .card h2 {
            color: #667eea;
            margin-bottom: 15px;
        }
        
        .upload-area {
            border: 2px dashed rgba(102, 126, 234, 0.4);
            border-radius: 15px;
            padding: 30px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .upload-area:hover {
            border-color: #667eea;
            background: rgba(102, 126, 234, 0.1);
        }
        
        .upload-area input {
            display: none;
        }
        
        .upload-area .icon {
            font-size: 3rem;
        }
        
        .upload-area p {
            color: #aaa;
        }
        
        .doc-item {
            background: rgba(255,255,255,0.05);
            padding: 12px 15px;
            border-radius: 10px;
            margin-bottom: 8px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .doc-item:hover {
            background: rgba(255,255,255,0.1);
        }
        
        .doc-item.selected {
            border-left: 3px solid #667eea;
            background: rgba(102, 126, 234, 0.15);
        }
        
        .doc-item .delete {
            background: none;
            border: none;
            color: #ff6b6b;
            cursor: pointer;
            font-size: 1.2rem;
        }
        
        .chat-container {
            display: flex;
            flex-direction: column;
            height: 500px;
        }
        
        .messages {
            flex: 1;
            overflow-y: auto;
            padding: 10px;
            margin-bottom: 15px;
        }
        
        .message {
            margin-bottom: 15px;
            animation: fadeIn 0.3s ease;
        }
        
        .message.user {
            text-align: right;
        }
        
        .message .bubble {
            display: inline-block;
            padding: 12px 18px;
            border-radius: 15px;
            max-width: 85%;
            word-wrap: break-word;
        }
        
        .message.user .bubble {
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
        }
        
        .message.assistant .bubble {
            background: rgba(255,255,255,0.08);
            color: #e0e0e0;
        }
        
        .input-area {
            display: flex;
            gap: 10px;
            padding-top: 15px;
            border-top: 1px solid rgba(255,255,255,0.1);
        }
        
        .input-area input {
            flex: 1;
            padding: 12px 18px;
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 12px;
            background: rgba(255,255,255,0.05);
            color: #e0e0e0;
            font-size: 1rem;
        }
        
        .input-area input:focus {
            outline: none;
            border-color: #667eea;
        }
        
        .input-area button {
            padding: 12px 30px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            border-radius: 12px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.3s;
        }
        
        .input-area button:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
        }
        
        .input-area button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 3px solid rgba(255,255,255,0.1);
            border-top-color: #667eea;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
        }
        
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        @media (max-width: 768px) {
            .grid {
                grid-template-columns: 1fr;
            }
            
            .header h1 {
                font-size: 2rem;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📄 RAG Document Q&A</h1>
            <p>Upload PDF documents and ask questions with AI</p>
        </div>
        
        <div class="grid">
            <div>
                <div class="card">
                    <h2>📤 Upload Document</h2>
                    <div class="upload-area" id="uploadArea">
                        <div class="icon">📁</div>
                        <p>Click to upload PDF</p>
                        <p style="font-size: 0.8rem; color: #666;">Supports PDF files</p>
                        <input type="file" id="fileInput" accept=".pdf">
                    </div>
                    <div id="uploadStatus" style="margin-top: 10px; color: #4CAF50;"></div>
                </div>
                
                <div class="card" style="margin-top: 20px;">
                    <h2>📚 Documents</h2>
                    <div id="docList">
                        <p style="color: #666; text-align: center; padding: 20px 0;">No documents uploaded</p>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2>💬 Chat</h2>
                <div class="chat-container">
                    <div class="messages" id="messages">
                        <div class="message assistant">
                            <div class="bubble">👋 Welcome! Upload a PDF and ask me anything about it.</div>
                        </div>
                    </div>
                    <div class="input-area">
                        <input type="text" id="questionInput" placeholder="Ask a question..." disabled>
                        <button id="sendBtn" disabled>Send</button>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        let currentDocId = null;
        let isProcessing = false;
        
        const fileInput = document.getElementById('fileInput');
        const uploadArea = document.getElementById('uploadArea');
        const uploadStatus = document.getElementById('uploadStatus');
        const docList = document.getElementById('docList');
        const messages = document.getElementById('messages');
        const questionInput = document.getElementById('questionInput');
        const sendBtn = document.getElementById('sendBtn');
        
        uploadArea.addEventListener('click', () => fileInput.click());
        
        fileInput.addEventListener('change', async (e) => {
            const file = e.target.files[0];
            if (!file) return;
            
            uploadStatus.textContent = '⏳ Uploading...';
            
            const formData = new FormData();
            formData.append('file', file);
            
            try {
                const response = await fetch('/upload', { 
                    method: 'POST', 
                    body: formData 
                });
                const data = await response.json();
                uploadStatus.textContent = '✅ ' + data.message;
                loadDocuments();
            } catch (error) {
                uploadStatus.textContent = '❌ Upload failed';
            }
            fileInput.value = '';
        });
        
        async function loadDocuments() {
            try {
                const response = await fetch('/documents');
                const data = await response.json();
                
                if (data.length === 0) {
                    docList.innerHTML = '<p style="color: #666; text-align: center; padding: 20px 0;">No documents uploaded</p>';
                    return;
                }
                
                docList.innerHTML = data.map(doc => `
                    <div class="doc-item ${currentDocId === doc.id ? 'selected' : ''}" 
                         onclick="selectDocument('${doc.id}')">
                        <div>
                            <div>📄 ${doc.filename}</div>
                            <div style="font-size: 0.8rem; color: #888;">${doc.chunks || 0} chunks</div>
                        </div>
                        <button class="delete" onclick="event.stopPropagation(); deleteDocument('${doc.id}')">✕</button>
                    </div>
                `).join('');
            } catch (error) {
                console.error('Error:', error);
            }
        }
        
        window.selectDocument = function(docId) {
            currentDocId = docId;
            questionInput.disabled = false;
            sendBtn.disabled = false;
            loadDocuments();
            addMessage('assistant', '📄 Document selected! Ask me anything about it.');
        };
        
        window.deleteDocument = async function(docId) {
            if (!confirm('Delete this document?')) return;
            
            try {
                await fetch(`/documents/${docId}`, { method: 'DELETE' });
                if (currentDocId === docId) {
                    currentDocId = null;
                    questionInput.disabled = true;
                    sendBtn.disabled = true;
                }
                loadDocuments();
            } catch (error) {
                console.error('Error:', error);
            }
        };
        
        sendBtn.addEventListener('click', sendQuestion);
        questionInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') sendQuestion();
        });
        
        async function sendQuestion() {
            const question = questionInput.value.trim();
            if (!question || !currentDocId || isProcessing) return;
            
            questionInput.value = '';
            isProcessing = true;
            sendBtn.disabled = true;
            
            addMessage('user', question);
            addMessage('assistant', '<div class="loading"></div> Thinking...');
            
            try {
                const response = await fetch(`/ask?doc_id=${currentDocId}&question=${encodeURIComponent(question)}`);
                const data = await response.json();
                
                messages.removeChild(messages.lastElementChild);
                addMessage('assistant', data.answer);
            } catch (error) {
                messages.removeChild(messages.lastElementChild);
                addMessage('assistant', '❌ Error getting answer. Please try again.');
            }
            
            isProcessing = false;
            sendBtn.disabled = false;
        }
        
        function addMessage(role, content) {
            const div = document.createElement('div');
            div.className = `message ${role}`;
            div.innerHTML = `<div class="bubble">${content}</div>`;
            messages.appendChild(div);
            messages.scrollTop = messages.scrollHeight;
        }
        
        loadDocuments();
    </script>
</body>
</html>
"""

# ============ SIMPLE FUNCTIONS (NO TORCH, NO LANGCHAIN!) ============

def simple_splitter(text, chunk_size=500, chunk_overlap=50):
    """Simple text splitter - no dependencies needed!"""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        start = end - chunk_overlap
    return chunks

def get_relevant_chunks(query, chunks, top_k=3):
    """Find most relevant chunks using simple keyword matching"""
    # Simple approach: count keyword matches
    query_words = set(query.lower().split())
    scored_chunks = []
    
    for chunk in chunks:
        chunk_words = set(chunk.lower().split())
        # Count overlapping words
        overlap = len(query_words.intersection(chunk_words))
        # Also consider length
        score = overlap / (len(chunk_words) ** 0.5 + 1)
        scored_chunks.append((chunk, score))
    
    # Sort by score and return top_k
    scored_chunks.sort(key=lambda x: x[1], reverse=True)
    return [chunk for chunk, _ in scored_chunks[:top_k]]

# ============ API ENDPOINTS ============

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML

@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    global documents, document_chunks, document_texts
    
    content = await file.read()
    
    # Save and extract text
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        with open(tmp_path, "rb") as f:
            reader = PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
    finally:
        os.unlink(tmp_path)
    
    # Split into chunks using simple splitter
    chunks = simple_splitter(text)
    
    doc_id = str(len(documents) + 1)
    documents[doc_id] = {"filename": file.filename, "chunks": len(chunks)}
    document_chunks[doc_id] = chunks
    document_texts[doc_id] = text
    
    return JSONResponse({
        "status": "success",
        "message": f"✅ {file.filename} uploaded! {len(chunks)} chunks created."
    })

@app.get("/documents")
async def list_documents():
    return [
        {
            "id": doc_id,
            "filename": docs["filename"],
            "chunks": docs.get("chunks", 0)
        }
        for doc_id, docs in documents.items()
    ]

@app.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    if doc_id in documents:
        del documents[doc_id]
        if doc_id in document_chunks:
            del document_chunks[doc_id]
        if doc_id in document_texts:
            del document_texts[doc_id]
        return {"status": "success"}
    return {"status": "error"}

# Initialize Groq client with your API key
# 🔑 GET YOUR FREE API KEY FROM: https://console.groq.com
client = Groq(api_key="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")

@app.get("/ask")
async def ask(doc_id: str, question: str):
    if doc_id not in document_chunks:
        return JSONResponse({"answer": "⚠️ Please upload a document first!"})
    
    chunks = document_chunks[doc_id]
    
    # Get relevant chunks using simple keyword matching
    relevant_chunks = get_relevant_chunks(question, chunks, top_k=3)
    context = "\n\n".join(relevant_chunks)
    
    try:
        # Generate answer using Groq API
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a helpful assistant. Answer the question using ONLY the provided context. If the answer is not in the context, say you don't know. Be concise and helpful."},
                {"role": "user", "content": f"Context: {context}\n\nQuestion: {question}"}
            ],
            temperature=0.3,
            max_tokens=512,
        )
        
        answer = completion.choices[0].message.content
        
        return JSONResponse({"answer": answer})
        
    except Exception as e:
        return JSONResponse({"answer": f"❌ AI Error: {str(e)}\n\n💡 Tip: Make sure your Groq API key is valid and you have internet connection."})

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 STARTING RAG CHATBOT WITH GROQ AI!")
    print("=" * 60)
    print("📂 Open browser: http://localhost:8000")
    print("📄 Upload PDFs and ask questions")
    print("✅ NO TORCH REQUIRED!")
    print("✅ NO LANGCHAIN REQUIRED!")
    print("✅ Uses simple keyword matching + Groq AI")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000)