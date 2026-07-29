from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn
import tempfile
import os
from pypdf import PdfReader
from groq import Groq

# ============ LOAD API KEY FROM ENVIRONMENT ============
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    print("=" * 60)
    print("⚠️  WARNING: GROQ_API_KEY not found!")
    print("📝 Create a .env file with: GROQ_API_KEY=your_key_here")
    print("=" * 60)

app = FastAPI()
documents = {}
document_texts = {}

# ============ BEAUTIFUL UI ============
HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>RAG Document Q&A</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0a0a0a; color: #e0e0e0; min-height: 100vh; padding: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 40px; border-radius: 20px; margin-bottom: 30px; text-align: center; box-shadow: 0 10px 40px rgba(102,126,234,0.3); }
        .header h1 { font-size: 3rem; color: white; }
        .header p { color: rgba(255,255,255,0.9); font-size: 1.2rem; margin-top: 10px; }
        .grid { display: grid; grid-template-columns: 350px 1fr; gap: 30px; }
        .card { background: rgba(255,255,255,0.05); backdrop-filter: blur(10px); border-radius: 20px; padding: 25px; border: 1px solid rgba(255,255,255,0.1); }
        .card h2 { color: #667eea; margin-bottom: 15px; font-size: 1.2rem; }
        .upload-area { border: 2px dashed rgba(102,126,234,0.4); border-radius: 15px; padding: 30px; text-align: center; cursor: pointer; transition: all 0.3s; }
        .upload-area:hover { border-color: #667eea; background: rgba(102,126,234,0.1); }
        .upload-area input { display: none; }
        .upload-area .icon { font-size: 3rem; }
        .upload-area p { color: #aaa; }
        .doc-item { background: rgba(255,255,255,0.05); padding: 12px 15px; border-radius: 10px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; cursor: pointer; transition: all 0.3s; }
        .doc-item:hover { background: rgba(255,255,255,0.1); }
        .doc-item.selected { border-left: 3px solid #667eea; background: rgba(102,126,234,0.15); }
        .doc-item .delete { background: none; border: none; color: #ff6b6b; cursor: pointer; font-size: 1.2rem; }
        .chat-container { display: flex; flex-direction: column; height: 500px; }
        .messages { flex: 1; overflow-y: auto; padding: 10px; margin-bottom: 15px; }
        .message { margin-bottom: 15px; animation: fadeIn 0.3s ease; }
        .message.user { text-align: right; }
        .message .bubble { display: inline-block; padding: 12px 18px; border-radius: 15px; max-width: 85%; word-wrap: break-word; }
        .message.user .bubble { background: linear-gradient(135deg, #667eea, #764ba2); color: white; }
        .message.assistant .bubble { background: rgba(255,255,255,0.08); color: #e0e0e0; }
        .input-area { display: flex; gap: 10px; padding-top: 15px; border-top: 1px solid rgba(255,255,255,0.1); }
        .input-area input { flex: 1; padding: 12px 18px; border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; background: rgba(255,255,255,0.05); color: #e0e0e0; font-size: 1rem; }
        .input-area input:focus { outline: none; border-color: #667eea; }
        .input-area button { padding: 12px 30px; background: linear-gradient(135deg, #667eea, #764ba2); color: white; border: none; border-radius: 12px; cursor: pointer; font-weight: 600; transition: all 0.3s; }
        .input-area button:hover { transform: translateY(-2px); box-shadow: 0 5px 20px rgba(102,126,234,0.4); }
        .input-area button:disabled { opacity: 0.5; cursor: not-allowed; }
        .loading { display: inline-block; width: 20px; height: 20px; border: 3px solid rgba(255,255,255,0.1); border-top-color: #667eea; border-radius: 50%; animation: spin 0.8s linear infinite; }
        @keyframes spin { to { transform: rotate(360deg); } }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
        @media (max-width: 768px) { .grid { grid-template-columns: 1fr; } .header h1 { font-size: 2rem; } }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📄 RAG Document Q&A</h1>
            <p>Upload PDF and ask questions with AI</p>
        </div>
        <div class="grid">
            <div>
                <div class="card">
                    <h2>📤 Upload</h2>
                    <div class="upload-area" id="uploadArea">
                        <div class="icon">📁</div>
                        <p>Click to upload PDF</p>
                        <input type="file" id="fileInput" accept=".pdf">
                    </div>
                    <div id="uploadStatus" style="margin-top:10px;color:#4CAF50;"></div>
                </div>
                <div class="card" style="margin-top:20px;">
                    <h2>📚 Documents</h2>
                    <div id="docList"><p style="color:#666;text-align:center;">No documents</p></div>
                </div>
            </div>
            <div class="card">
                <h2>💬 Chat</h2>
                <div class="chat-container">
                    <div class="messages" id="messages">
                        <div class="message assistant"><div class="bubble">👋 Upload a PDF and ask me anything!</div></div>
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
        let currentDocId = null, isProcessing = false;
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
                const response = await fetch('/upload', { method: 'POST', body: formData });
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
                    docList.innerHTML = '<p style="color:#666;text-align:center;">No documents</p>';
                    return;
                }
                docList.innerHTML = data.map(doc => `
                    <div class="doc-item ${currentDocId === doc.id ? 'selected' : ''}" onclick="selectDocument('${doc.id}')">
                        <div>📄 ${doc.filename}</div>
                        <button class="delete" onclick="event.stopPropagation(); deleteDocument('${doc.id}')">✕</button>
                    </div>
                `).join('');
                if (!currentDocId && data.length > 0) selectDocument(data[0].id);
            } catch (error) { console.error('Error:', error); }
        }
        
        window.selectDocument = function(docId) {
            currentDocId = docId;
            questionInput.disabled = false;
            sendBtn.disabled = false;
            loadDocuments();
            addMessage('assistant', '📄 Document selected! Ask me anything.');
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
            } catch (error) { console.error('Error:', error); }
        };
        
        sendBtn.addEventListener('click', sendQuestion);
        questionInput.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendQuestion(); });
        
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
                addMessage('assistant', '❌ Error getting answer.');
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

# ============ API ENDPOINTS ============

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML

@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    global documents, document_texts
    
    content = await file.read()
    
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
    
    doc_id = str(len(documents) + 1)
    documents[doc_id] = {"filename": file.filename}
    document_texts[doc_id] = text
    
    return JSONResponse({
        "status": "success",
        "message": f"✅ {file.filename} uploaded! ({len(text)} characters)"
    })

@app.get("/documents")
async def list_documents():
    return [
        {"id": doc_id, "filename": docs["filename"]}
        for doc_id, docs in documents.items()
    ]

@app.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    if doc_id in documents:
        del documents[doc_id]
        if doc_id in document_texts:
            del document_texts[doc_id]
        return {"status": "success"}
    return {"status": "error"}

# ============ GROQ AI - USES ENVIRONMENT VARIABLE ============
client = Groq(api_key=GROQ_API_KEY)

@app.get("/ask")
async def ask(doc_id: str, question: str):
    if doc_id not in document_texts:
        return JSONResponse({"answer": "⚠️ Please upload a document first!"})
    
    if not GROQ_API_KEY:
        return JSONResponse({"answer": "⚠️ GROQ_API_KEY not set! Create a .env file with your key."})
    
    # Get document text (first 2000 characters to save memory)
    text = document_texts[doc_id]
    context = text[:2000] + "..." if len(text) > 2000 else text
    
    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a helpful assistant. Answer the question based on the document provided. Be concise and accurate."},
                {"role": "user", "content": f"Document: {context}\n\nQuestion: {question}"}
            ],
            temperature=0.3,
            max_tokens=512,
        )
        
        answer = completion.choices[0].message.content
        return JSONResponse({"answer": answer})
        
    except Exception as e:
        return JSONResponse({"answer": f"❌ AI Error: {str(e)}"})

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 RAG CHATBOT WITH GROQ AI")
    print("=" * 60)
    print("📂 Open: http://localhost:8000")
    print("📄 Upload PDF and ask questions")
    if GROQ_API_KEY:
        print("✅ GROQ_API_KEY loaded from environment")
    else:
        print("⚠️  GROQ_API_KEY not found! Create .env file")
        print("📝 .env file should contain: GROQ_API_KEY=your_key_here")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000)