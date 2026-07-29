import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const documentApi = {
  upload: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await api.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },
  
  list: async () => {
    const response = await api.get('/documents');
    return response.data;
  },
  
  delete: async (docId) => {
    const response = await api.delete(`/documents/${docId}`);
    return response.data;
  },
  
  ask: async (docId, question, topK = 4) => {
    const response = await api.post(`/documents/${docId}/ask`, {
      question,
      top_k: topK,
    });
    return response.data;
  },
};

export default api;