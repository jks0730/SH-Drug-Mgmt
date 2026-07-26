import apiClient from './client'

const toData = (promise) => promise.then((response) => response.data)

// 库存预警相关API
export const inventoryWarningApi = {
  /**
   * 获取库存预警列表
   */
  getWarnings: (params = {}) => {
    return toData(apiClient.get('/api/v1/inventory/warnings', { params }))
  },

  getCriticalWarnings: (params = {}) => {
    return toData(apiClient.get('/api/v1/inventory/warnings/critical', { params }))
  },

  getLowStockWarnings: (params = {}) => {
    return toData(apiClient.get('/api/v1/inventory/warnings/low-stock', { params }))
  },

  getNearExpiryWarnings: (params = {}) => {
    return toData(apiClient.get('/api/v1/inventory/warnings/near-expiry', { params }))
  },

  /**
   * 获取预警统计摘要
   */
  getWarningSummary: () => {
    return toData(apiClient.get('/api/v1/inventory/warning-summary'))
  },

  /**
   * 手动触发预警扫描（管理员功能）
   */
  scanWarnings: () => {
    return toData(apiClient.post('/api/v1/inventory/scan-warnings'))
  }
}

// 库存明细手工管理相关API
export const inventoryItemApi = {
  /**
   * 查询当前企业的库存批次
   */
  list: (params = {}) => {
    return toData(apiClient.get('/api/v1/inventory/items', { params }))
  },

  /**
   * 查看单个库存批次
   */
  getDetail: (itemId) => {
    return toData(apiClient.get(`/api/v1/inventory/items/${itemId}`))
  },

  /**
   * 手工新增库存批次
   */
  create: (payload) => {
    return toData(apiClient.post('/api/v1/inventory/items', payload))
  },

  /**
   * 调整现有库存批次（数量改动、备注等）
   */
  update: (itemId, payload) => {
    return toData(apiClient.put(`/api/v1/inventory/items/${itemId}`, payload))
  }
}

export default apiClient
