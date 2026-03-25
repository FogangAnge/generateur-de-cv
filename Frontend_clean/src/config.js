// Configuration centrale du frontend Profolio.
// Ici on pointe vers l'URL du backend REST (à adapter selon vos environnements).
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';

export const config = {
  apiBaseUrl: API_BASE_URL,
  // Exemple: clés publiques pour un éventuel PSP / analytics côté frontend
  paymentPublicKey: import.meta.env.VITE_PAYMENT_PUBLIC_KEY || '',
  environment: import.meta.env.MODE || 'development'
};

