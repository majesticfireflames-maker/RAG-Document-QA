import React from 'react';

const DocumentList = ({ documents, selectedDoc, onSelectDocument, onDeleteDocument }) => {
  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  };
  
  return (
    <div className="document-list">
      <h2>📚 Documents</h2>
      {documents.length === 0 ? (
        <p style={{ color: '#666', textAlign: 'center', padding: '20px 0' }}>
          No documents uploaded
        </p>
      ) : (
        documents.map((doc) => (
          <div
            key={doc.id}
            className={`document-item ${selectedDoc?.id === doc.id ? 'active' : ''}`}
            onClick={() => onSelectDocument(doc)}
          >
            <div className="filename">{doc.filename}</div>
            <div className="meta">
              {doc.chunk_count} chunks • {formatDate(doc.created_at)}
            </div>
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDeleteDocument(doc.id);
              }}
              style={{
                background: 'none',
                border: 'none',
                color: '#ff6b6b',
                cursor: 'pointer',
                fontSize: '0.8rem',
                marginTop: '5px',
              }}
            >
              Delete
            </button>
          </div>
        ))
      )}
    </div>
  );
};

export default DocumentList;