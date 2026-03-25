import apiClient from './apiClient';

// Service portfolios & liens publics.

export async function listPortfolios() {
  const { data } = await apiClient.get('/portfolio/portfolios/');
  return data;
}

export async function getPortfolio(idOrSlug) {
  const { data } = await apiClient.get(`/portfolio/portfolios/${idOrSlug}/`);
  return data;
}

export async function createPortfolio(payload) {
  const { data } = await apiClient.post('/portfolio/portfolios/', payload);
  return data;
}

export async function updatePortfolio(id, payload) {
  const { data } = await apiClient.patch(`/portfolio/portfolios/${id}/`, payload);
  return data;
}

export async function deletePortfolio(id) {
  await apiClient.delete(`/portfolio/portfolios/${id}/`);
}

