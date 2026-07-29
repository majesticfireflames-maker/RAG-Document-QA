import React, { useState, useRef, useEffect } from 'react';
import { documentApi } from '../services/api';
import ReactMarkdown from 'react-markdown';

const ChatInterface = ({ documentId, onError }) => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };
  
  useEffect(() => {
    scrollToBottom();
  }, [messages]);
  
  const handleSend = async () => {
    if (!input.trim() || !documentId || isLoading) return;
    
    const userMessage = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setIsLoading(true);
    
    try {
      const response = await documentApi.ask(documentId, userMessage);
      
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: response.answer,
          sources: response.sources || [],
        },
      ]);
    } catch (error) {
      onError(error.response?.data?.detail || 'Failed to get answer');
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: 'Sorry, I encountered an error. Please try again.',
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };
  
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };
  
  return (
    <div className="chat-interface">
      <div className="messages">
        {messages.length === 0 ? (
          <div style={{ textAlign: 'center', color: '#666', padding: '40px 20px' }}>
            <div style={{ fontSize: '3rem', marginBottom: '10px' }}>💬</div>
            <p>Ask a question about your document</p>
            <p style={{ fontSize: '0.9rem', marginTop: '5px' }}>
              The AI will answer based on the document content
            </p>
          </div>
        ) : (
          messages.map((message, index) => (
            <div key={index} className={`message ${message.role}`}>
              <div className="content">
                <ReactMarkdown>{message.content}</ReactMarkdown>
                {message.sources && message.sources.length > 0 && (
                  <div className="sources">
                    <strong>Sources:</strong>
                    {message.sources.map((source, idx) => (
                      <div key={idx} className="source-reference">
                        "{source.content}"
                        <div style={{ fontSize: '0.8rem', color: '#888', marginTop: '4px' }}>
                          Confidence: {(source.score * 100).toFixed(1)}%
                          {source.page && ` • Page ${source.page}`}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        {isLoading && (
          <div className="message assistant">
            <div className="content">
              <div className="loading"></div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
      
      <div className="input-area">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder={documentId ? "Ask a question..." : "Please select a document first"}
          disabled={!documentId || isLoading}
        />
        <button
          onClick={handleSend}
          disabled={!documentId || isLoading || !input.trim()}
        >
          Send
        </button>
      </div>
    </div>
  );
};

export default ChatInterface;