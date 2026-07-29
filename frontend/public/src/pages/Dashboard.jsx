import React, { useState, useEffect } from 'react';
import FileUpload from '../components/FileUpload';
import DocumentList from '../components/DocumentList';
import ChatInterface from '../components/ChatInterface';
import { documentApi } from '../services/api';

const Dashboard = () => {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  
  const loadDocuments = async () => {
    try {
      setLoading(true);
      const docs = await documentApi.list();
      setDocuments(docs);
      if (docs.length > 0 && !selectedDoc) {
        setSelectedDoc(docs[0]);
      }
      setError(null);
    } catch (err) {
      setError('Failed to load documents');
    } finally {
      setLoading(false);
    }
  };
  
  useEffect(() => {
    loadDocuments();
  }, []);
  
  const handleUploadSuccess = async () => {
    await loadDocuments();
  };
  
  const handleDeleteDocument = async (docId) => {
    if (!window.confirm('Delete this document?')) return;
    
    try {
      await documentApi.delete(docId);
      await loadDocuments();
      if (selectedDoc?.id === docId) {
        setSelectedDoc(documents.length > 1 ? documents[0] : null);
      }
    } catch (err) {
      setError('Failed to delete document');
    }
  };
  
  return (
    <div className="app">
      <div className="header">
        <h1>📄 RAG Document Q&A</h1>
        <p>Upload documents and ask questions with AI-powered answers</p>
      </div>
      
      {error && (
        <div style={{
          background: '#ff6b6b22',
          color: '#ff6b6b',
          padding: '15px',
          borderRadius: '10px',
          marginBottom: '20px',
          border: '1px solid #ff6b6b44',
        }}>
          ⚠️ {error}
        </div>
      )}
      
      <div className="dashboard">
        <div>
          <FileUpload
            onUploadSuccess={handleUploadSuccess}
            onUploadError={setError}
          />
          {loading ? (
            <div style={{ textAlign: 'center', padding: '20px', color: '#666' }}>
              Loading documents...
            </div>
          ) : (
            <DocumentList
              documents={documents}
              selectedDoc={selectedDoc}
              onSelectDocument={setSelectedDoc}
              onDeleteDocument={handleDeleteDocument}
            />
          )}
        </div>
        
        <ChatInterface
          documentId={selectedDoc?.id}
          onError={setError}
        />
      </div>
    </div>
  );
};

export default Dashboard;