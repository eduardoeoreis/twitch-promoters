import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Adiciona o token JWT no cabeçalho de todas as requisições se ele existir
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('twitch_promoter_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error) => {
  return Promise.reject(error);
});

export default api;
