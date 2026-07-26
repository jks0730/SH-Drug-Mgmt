/**
 * 公告与资讯 API
 */
import apiClient from './client'

const BASE = '/api/announcements'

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

/**
 * 获取公告列表
 * @param {Object} params - { type, status, page, perPage }
 */
export function fetchAnnouncements({ type, status, page = 1, perPage = 10 } = {}) {
  return request('', { params: { type, status, page, per_page: perPage } })
}

/**
 * 获取单个公告详情
 */
export function getAnnouncement(id) {
  return request(`/${id}`)
}

/**
 * 创建公告（管理员）
 */
export function createAnnouncement(data) {
  return request('', { method: 'POST', body: data })
}

/**
 * 更新公告（管理员）
 */
export function updateAnnouncement(id, data) {
  return request(`/${id}`, { method: 'PUT', body: data })
}

/**
 * 删除公告（管理员）
 */
export function deleteAnnouncement(id) {
  return request(`/${id}`, { method: 'DELETE' })
}

/**
 * 切换公告状态（管理员）
 */
export function toggleAnnouncement(id) {
  return request(`/${id}/toggle`, { method: 'POST' })
}

export default {
  fetchAnnouncements,
  getAnnouncement,
  createAnnouncement,
  updateAnnouncement,
  deleteAnnouncement,
  toggleAnnouncement,
}
