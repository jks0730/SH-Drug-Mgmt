import apiClient from './client'

const BASE = '/api/enterprise'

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

async function request(path, { method = 'GET', body, formData = false, params } = {}) {
  try {
    const headers = formData ? { 'Content-Type': 'multipart/form-data' } : undefined
    const response = await apiClient.request({
      url: `${BASE}${path}`,
      method,
      data: body,
      params: sanitizeParams(params),
      headers,
    })
    return response.data
  } catch (error) {
    throw new Error(resolveErrorMessage(error, '请求失败'))
  }
}

export function fetchRequirements() {
  return request('/requirements')
}

export function fetchMyApplication() {
  return request('/me')
}

export function submitApplication({ role, form, files = [] }) {
  const fd = new FormData()
  fd.append('role', role)
  Object.entries(form || {}).forEach(([key, value]) => fd.append(key, value ?? ''))
  files.forEach((file) => {
    if (file) fd.append('files', file.raw || file)
  })
  return request('/submit', { method: 'POST', body: fd, formData: true })
}

export function fetchApplications({ status = 'pending', role } = {}) {
  return request('/applications', { params: { status, role } })
}

export function fetchApplicationDetail(id) {
  return request(`/applications/${id}`)
}

export function reviewCertificationByCert({ certId, decision, reasonCode, remark }) {
  return request(`/review/${certId}`, {
    method: 'POST',
    body: { decision, reason_code: reasonCode, remark },
  })
}

export default {
  fetchRequirements,
  fetchMyApplication,
  submitApplication,
  fetchApplications,
  fetchApplicationDetail,
  reviewCertificationByCert,
}
