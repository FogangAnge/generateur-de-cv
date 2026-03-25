import axios from 'axios';
import { config } from '../config';

// Client Axios centralisé.
// Toutes les requêtes REST passent par ici pour rester découplées du backend.

const apiClient = axios.create({
  baseURL: config.apiBaseUrl,
  withCredentials: true
});

apiClient.interceptors.request.use((request) => {
  const token = window.localStorage.getItem('profolio_token');
  const url = request?.url || '';
  // Ne pas envoyer un token potentiellement invalide sur les endpoints publics.
  const isPublicAuth =
    url.startsWith('/auth/register/') ||
    url.startsWith('/auth/login/') ||
    url.startsWith('/auth/password-reset/') ||
    url.startsWith('/auth/token/');

  if (token && !isPublicAuth) {
    request.headers.Authorization = `Bearer ${token}`;
  }
  return request;
});

export default apiClient;

