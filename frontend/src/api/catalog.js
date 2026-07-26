import apiClient from './client'

const BASE = '/api/catalog';

function sanitizeParams(params = {}) {
  const cleaned = {}
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') return
    cleaned[key] = value
  })
  return cleaned
}

function resolveErrorMessage(error, fallback = '请求失败') {
  const data = error?.response?.data
  if (data?.msg) return data.msg
  if (typeof data === 'string' && data.trim()) return data
  return error?.message || fallback
}

async function request(path, params) {
  try {
    const response = await apiClient.get(`${BASE}${path}`, {
      params: sanitizeParams(params),
    })
    return response.data
  } catch (error) {
    throw new Error(resolveErrorMessage(error, '请求失败'))
  }
}

export function fetchDrugs({ keyword, page = 1, perPage = 10, category, prescriptionType } = {}) {
  return request('/drugs', {
    keyword,
    page,
    per_page: perPage,
    category,
    prescription_type: prescriptionType
  });
}

export function fetchTenants({ keyword, page = 1, perPage = 10, type, isActive } = {}) {
  return request('/tenants', {
    keyword,
    page,
    per_page: perPage,
    type,
    is_active: typeof isActive === 'boolean' ? String(isActive) : isActive
  });
}

export function fetchInventory({ keyword, page = 1, perPage = 10, tenantId, drugId } = {}) {
  return request('/inventory', {
    keyword,
    page,
    per_page: perPage,
    tenant_id: tenantId,
    drug_id: drugId
  });
}

export function fetchTenantDetail(tenantId) {
  if (!tenantId) {
    throw new Error('tenantId is required');
  }
  return request(`/tenants/${tenantId}`);
}

export default { fetchDrugs, fetchTenants, fetchInventory, fetchTenantDetail };
