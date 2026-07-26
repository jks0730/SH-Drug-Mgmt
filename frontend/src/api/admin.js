import apiClient from './client'

const BASE = '/api/admin'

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

async function request(path, { method = 'GET', body, params } = {}) {
  try {
    const response = await apiClient.request({
      url: `${BASE}${path}`,
      method,
      data: body,
      params: sanitizeParams(params),
    })
    return response.data
  } catch (error) {
    throw new Error(resolveErrorMessage(error, '请求失败'))
  }
}

export function fetchUsers({ keyword, role, status, page = 1, perPage = 10 } = {}) {
  return request('/users', { params: { keyword, role, status, page, per_page: perPage } })
}

export function updateUserStatus(userId, action) {
  return request(`/users/${userId}/status`, { method: 'POST', body: { action } })
}

export function getUserDetail(userId) {
  return request(`/users/${userId}`)
}

export function deleteUser(userId) {
  return request(`/users/${userId}`, { method: 'DELETE' })
}

export function updateUserRole(userId, { role, markAuthenticated }) {
  const body = { role }
  if (markAuthenticated !== undefined) {
    body.mark_authenticated = markAuthenticated
  }
  return request(`/users/${userId}/role`, { method: 'POST', body })
}

export function fetchSystemStatus() {
  return request('/system/status')
}

export async function exportUsersFile(format = 'csv') {
  try {
    const response = await apiClient.get(`${BASE}/users/export`, {
      params: sanitizeParams({ format }),
      responseType: 'blob',
    })
    return response.data
  } catch (error) {
    let message = '导出用户失败'
    const data = error?.response?.data
    if (data) {
      if (data instanceof Blob) {
        try {
          const text = await data.text()
          try {
            const json = JSON.parse(text)
            if (json?.msg) message = json.msg
            else if (text) message = text
          } catch {
            if (text) message = text
          }
        } catch {}
      } else if (data?.msg) {
        message = data.msg
      } else if (typeof data === 'string' && data.trim()) {
        message = data
      }
    }
    throw new Error(message)
  }
}

export function fetchAdminAuditLogs({
  adminId,
  action,
  targetUserId,
  start,
  end,
  page = 1,
  perPage = 20,
} = {}) {
  return request('/audit-logs', {
    params: {
      admin_id: adminId,
      action,
      target_user_id: targetUserId,
      start,
      end,
      page,
      per_page: perPage,
    },
  })
}

export default {
  fetchUsers,
  updateUserStatus,
  getUserDetail,
  deleteUser,
  updateUserRole,
  fetchSystemStatus,
  fetchAdminAuditLogs,
  exportUsersFile,
}
