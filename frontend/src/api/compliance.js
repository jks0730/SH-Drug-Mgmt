import apiClient from './client'

const BASE = '/api/compliance'

function sanitizeParams(params = {}) {
  const cleaned = {}
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') return
    cleaned[key] = value
  })
  return cleaned
}

function resolveErrorMessage(error, fallback) {
  const data = error?.response?.data
  if (data?.msg) return data.msg
  if (typeof data === 'string' && data.trim()) return data
  return error?.message || fallback
}

export async function fetchCompliancePreview({ start, end, region } = {}) {
  try {
    const response = await apiClient.get(`${BASE}/report/preview`, {
      params: sanitizeParams({ start, end, region }),
    })
    return response.data
  } catch (error) {
    throw new Error(resolveErrorMessage(error, '获取合规分析报告失败'))
  }
}

export async function exportComplianceReport({ start, end, region, format = 'pdf' } = {}) {
  try {
    const response = await apiClient.get(`${BASE}/report/export`, {
      params: sanitizeParams({ start, end, region, format }),
      responseType: 'blob',
    })
    return response.data
  } catch (error) {
    let message = '导出合规分析报告失败'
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

export default {
  fetchCompliancePreview,
  exportComplianceReport,
}


