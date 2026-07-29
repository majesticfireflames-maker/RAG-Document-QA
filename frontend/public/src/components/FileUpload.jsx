import React, { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { documentApi } from '../services/api';

const FileUpload = ({ onUploadSuccess, onUploadError }) => {
  const onDrop = useCallback(async (acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;
    
    try {
      const result = await documentApi.upload(file);
      onUploadSuccess(result);
    } catch (error) {
      onUploadError(error.response?.data?.detail || 'Upload failed');
    }
  }, [onUploadSuccess, onUploadError]);
  
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt'],
    },
    maxSize: 10 * 1024 * 1024,
    multiple: false,
  });
  
  return (
    <div className="upload-area" {...getRootProps()}>
      <input {...getInputProps()} />
      <div className="icon">📄</div>
      {isDragActive ? (
        <p>Drop your document here...</p>
      ) : (
        <>
          <p>Drag & drop or click to browse</p>
          <p style={{ fontSize: '0.8rem', color: '#666', marginTop: '5px' }}>
            Supports PDF, DOCX, TXT (Max 10MB)
          </p>
        </>
      )}
    </div>
  );
};

export default FileUpload;