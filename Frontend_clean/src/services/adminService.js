import apiClient from './apiClient';

// Services dédiés au dashboard admin (statistiques, gestion templates, déverrouillage de comptes, etc.).

export async function getAdminOverview() {
  const { data } = await apiClient.get('/admin/dashboard/');
  return {
    usersCount: data?.users_count || 0,
    cvsCount: data?.cvs_count || 0,
    portfoliosCount: data?.portfolios_count || 0,
    mrr: Number(data?.mrr || 0),
    charts: {
      cvsPerDay: data?.charts?.cvs_per_day || [],
      revenueByPlan: data?.charts?.revenue_by_plan || []
    }
  };
}

export async function listUnlockRequests() {
  const { data } = await apiClient.get('/admin/unlock-requests/?status=pending');
  return (data || []).map((r) => ({
    id: r.id,
    email: r.user_email,
    reason: r.reason
  }));
}

export async function resolveUnlockRequest(id, action) {
  const path = action === 'approve' ? 'approve' : 'reject';
  const { data } = await apiClient.post(`/admin/unlock-requests/${id}/${path}/`, {
    decision_note: ''
  });
  return data;
}

export async function listTemplates() {
  const { data } = await apiClient.get('/admin/templates/');
  return (data || []).map((t) => ({
    id: t.id,
    name: t.name,
    key: t.category,
    isPremium: t.tier === 'premium',
    previewImage: t.preview_image || null,
    templateFile: t.template_file || null,
    raw: t
  }));
}

export async function updateTemplatePermissions(id, payload) {
  const tier = payload?.isPremium ? 'premium' : 'free';
  const body = { tier };
  if (payload?.previewImageFile || payload?.templateFile) {
    const formData = new FormData();
    formData.append('tier', tier);
    if (payload.previewImageFile) formData.append('preview_image', payload.previewImageFile);
    if (payload.templateFile) formData.append('template_file', payload.templateFile);
    const { data } = await apiClient.patch(`/admin/templates/${id}/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return {
      id: data.id,
      name: data.name,
      key: data.category,
      isPremium: data.tier === 'premium',
      previewImage: data.preview_image || null,
      templateFile: data.template_file || null,
      raw: data
    };
  }
  const { data } = await apiClient.patch(`/admin/templates/${id}/`, body);
  return {
    id: data.id,
    name: data.name,
    key: data.category,
    isPremium: data.tier === 'premium',
    previewImage: data.preview_image || null,
    templateFile: data.template_file || null,
    raw: data
  };
}

export async function createTemplate(payload) {
  const formData = new FormData();
  formData.append('name', payload?.name || '');
  formData.append('category', payload?.category || 'cv');
  formData.append('tier', payload?.isPremium ? 'premium' : 'free');
  formData.append('is_active', 'true');
  if (payload?.previewImageFile) formData.append('preview_image', payload.previewImageFile);
  if (payload?.templateFile) formData.append('template_file', payload.templateFile);
  const { data } = await apiClient.post('/admin/templates/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  return {
    id: data.id,
    name: data.name,
    key: data.category,
    isPremium: data.tier === 'premium',
    previewImage: data.preview_image || null,
    templateFile: data.template_file || null,
    raw: data
  };
}

export async function listUsers() {
  const { data } = await apiClient.get('/admin/users/');
  return data || [];
}

export async function updateUserRole(id, role) {
  const { data } = await apiClient.patch(`/admin/users/${id}/role/`, { role });
  return data;
}

export async function lockUser(id, reason = '') {
  const { data } = await apiClient.post(`/admin/users/${id}/lock/`, { reason });
  return data;
}

export async function unlockUser(id, reason = '') {
  const { data } = await apiClient.post(`/admin/users/${id}/unlock/`, { reason });
  return data;
}

export async function listAuditLogs({ event_type, target_user_id } = {}) {
  const params = new URLSearchParams();
  if (event_type) params.set('event_type', event_type);
  if (target_user_id) params.set('target_user_id', target_user_id);
  const query = params.toString();
  const url = query ? `/admin/audit-logs/?${query}` : '/admin/audit-logs/';
  const { data } = await apiClient.get(url);
  return data || [];
}

export async function getRBACMatrix() {
  const { data } = await apiClient.get('/admin/rbac/');
  return {
    roles: data?.roles || [],
    permissions: data?.permissions || [],
    matrix: data?.matrix || {}
  };
}

export async function updateRolePermissions(roleId, permissionIds) {
  const { data } = await apiClient.put(`/admin/rbac/roles/${roleId}/permissions/`, {
    permission_ids: permissionIds
  });
  return data;
}

export async function listPublicTemplatePreviews() {
  const { data } = await apiClient.get('/admin/templates/public/');
  return data || [];
}

