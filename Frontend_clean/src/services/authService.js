import apiClient from './apiClient';

// Service d’authentification.
// À connecter sur vos endpoints backend réels (exemples ci-dessous).

export async function login({ email, password, role }) {
  const payload = { email, password };
  if (role) payload.role = role;
  const { data } = await apiClient.post('/auth/login/', payload);
  const access = data?.access;
  if (!access) {
    throw new Error('Token d’accès manquant dans la réponse login.');
  }
  const me = await getCurrentUser(access);
  return { token: access, refresh: data?.refresh, user: me };
}

export async function register(payload) {
  const registerPayload = {
    email: payload?.email,
    username: payload?.fullName || payload?.username || '',
    password: payload?.password,
    password_confirm: payload?.password,
    requested_role: payload?.requested_role,
    invite_code: payload?.invite_code,
  };
  await apiClient.post('/auth/register/', registerPayload);
  // Le backend register ne renvoie pas de JWT: on connecte ensuite automatiquement.
  return login({ email: registerPayload.email, password: registerPayload.password });
}

export async function requestPasswordReset(email) {
  await apiClient.post('/auth/password-reset/', { email });
}

export async function getCurrentUser(tokenOverride) {
  const { data } = await apiClient.get('/auth/me/', {
    headers: tokenOverride ? { Authorization: `Bearer ${tokenOverride}` } : undefined
  });
  return data;
}

export async function logout() {
  await apiClient.post('/auth/logout/');
}

