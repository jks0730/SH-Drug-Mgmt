import { defineStore } from 'pinia'
import { orderApi } from '@/api/orders'
import { supplyApi } from '@/api/supply'
import { logisticsApi } from '@/api/logistics'
import { formatDate } from '@/utils/date'

// ── 默认值工厂 ──────────────────────────────────────────────
const defaultFilters = () => ({
  orderNumber: '',
  status: '',
  drugName: ''
})

const defaultPagination = () => ({
  page: 1,
  perPage: 20,
  total: 0
})

const defaultRejectForm = () => ({
  reason: ''
})

const defaultShipForm = () => ({
  tracking_number: '',
  logistics_tenant_id: null,
  notes: ''
})

const defaultCreateForm = () => ({
  supply_info_id: null,
  quantity: null,
  expected_delivery_date: null,
  notes: ''
})

// ── 订单状态映射（供视图直接引用） ──────────────────────────
export const ORDER_STATUS_MAP = {
  PENDING: { text: '待确认', type: 'warning' },
  CONFIRMED: { text: '已确认', type: 'primary' },
  SHIPPED: { text: '已发货', type: 'info' },
  IN_TRANSIT: { text: '运输中', type: 'info' },
  DELIVERED: { text: '已送达', type: 'success' },
  COMPLETED: { text: '已完成', type: 'success' },
  CANCELLED_BY_PHARMACY: { text: '买方取消', type: 'danger' },
  CANCELLED_BY_SUPPLIER: { text: '已拒绝', type: 'danger' },
  EXPIRED_CANCELLED: { text: '超时取消', type: 'danger' }
}

/** 取消类状态集合，用于前端合并筛选 */
const CANCELLED_STATUSES = ['CANCELLED_BY_PHARMACY', 'CANCELLED_BY_SUPPLIER', 'EXPIRED_CANCELLED']

// ── Store ───────────────────────────────────────────────────
export const useOrderStore = defineStore('order', {
  state: () => ({
    // 列表 & 加载
    loading: false,
    items: [],

    // 筛选 & 分页
    filters: defaultFilters(),
    pagination: defaultPagination(),
    currentStatusFilter: '',   // 统计卡片当前选中状态（空=全部）

    // 统计
    stats: {},

    // 当前选中订单
    selectedOrder: null,

    // 弹窗控制
    showDetailDialog: false,
    showRejectDialog: false,
    showShipDialog: false,
    showCreateDialog: false,

    // 操作加载
    rejectLoading: false,
    shipLoading: false,
    submitLoading: false,       // 创建订单提交中

    // 拒绝/发货/创建表单
    rejectForm: defaultRejectForm(),
    shipForm: defaultShipForm(),
    createForm: defaultCreateForm(),

    // 供应信息搜索（创建订单时使用）
    supplyOptions: [],
    supplySearchLoading: false,

    // 物流公司列表（发货时使用）
    logisticsList: [],

    // 预选供应信息去重
    processedSupplyId: null,
    processedSupplyTimestamp: 0
  }),

  getters: {
    /** 是否有任何订单 */
    hasOrders: (state) => state.items.length > 0,

    /** 待确认订单数 */
    pendingCount: (state) => state.stats?.pending || 0,

    /** 创建订单时选中的供应信息 */
    selectedSupplyInfo: (state) =>
      state.supplyOptions.find(s => s.id === state.createForm.supply_info_id) || null
  },

  actions: {
    // ── 列表 & 统计 ──────────────────────────────────────

    async fetchOrders(roleFilter) {
      this.loading = true
      try {
        // 处理"已取消"虚拟过滤器：后端无 CANCELLED 单一状态，前端合并三种取消状态
        const effectiveStatus =
          this.currentStatusFilter === 'CANCELLED' ? undefined : (this.filters.status || this.currentStatusFilter || undefined)

        const params = {
          page: this.pagination.page,
          per_page: this.pagination.perPage,
          order_number: this.filters.orderNumber?.trim() || undefined,
          status: effectiveStatus,
          drug_name: this.filters.drugName?.trim() || undefined,
          role_filter: roleFilter
        }

        // 清理 undefined 参数
        Object.keys(params).forEach((k) => {
          if (params[k] === undefined) delete params[k]
        })

        const response = await orderApi.getOrders(params)
        const data = response.data?.data || {}
        let items = data.items || []

        // "已取消"过滤器：前端二次过滤
        if (this.currentStatusFilter === 'CANCELLED') {
          items = items.filter(order => CANCELLED_STATUSES.includes(order.status))
        }

        this.items = items
        this.pagination.total = data.pagination?.total || 0
        return this.items
      } finally {
        this.loading = false
      }
    },

    async fetchOrderStats() {
      try {
        const response = await orderApi.getOrderStats()
        this.stats = response.data?.data || {}
      } catch {
        // 统计失败不影响主流程
      }
    },

    /** 一次拉取订单列表+统计 */
    async refreshAll(roleFilter) {
      await Promise.all([this.fetchOrders(roleFilter), this.fetchOrderStats()])
    },

    // ── 筛选 & 分页 ──────────────────────────────────────

    /** 通过统计卡片点击切换状态过滤 */
    filterByStatus(status) {
      this.currentStatusFilter = status
      this.filters.status = ''
      this.pagination.page = 1
    },

    setPage(page) {
      this.pagination.page = page
    },

    setPageSize(size) {
      this.pagination.perPage = size
      this.pagination.page = 1
    },

    resetFilters() {
      this.filters = defaultFilters()
      this.currentStatusFilter = ''
      this.pagination.page = 1
    },

    // ── 创建订单 ─────────────────────────────────────────

    /** 搜索供应信息（远程搜索） */
    async searchSupplyInfo(query) {
      if (!query) {
        this.supplyOptions = []
        return
      }
      this.supplySearchLoading = true
      try {
        const response = await supplyApi.getSupplyList({
          drug_name: query,
          per_page: 20
        })
        this.supplyOptions = response.data?.data?.items || []
      } finally {
        this.supplySearchLoading = false
      }
    },

    /** 按 ID 获取单个供应信息并预选 */
    async preselectSupply(supplyId) {
      this.supplySearchLoading = true
      try {
        const response = await supplyApi.getSupplyInfo(supplyId)
        if (response.data?.data) {
          this.supplyOptions = [response.data.data]
          this.createForm.supply_info_id = response.data.data.id
          this.createForm.quantity = response.data.data.min_order_quantity || 1
          this.showCreateDialog = true
        }
      } finally {
        this.supplySearchLoading = false
      }
    },

    /** 供应信息变更时自动设置起订量 */
    onSupplyInfoChange() {
      const supply = this.selectedSupplyInfo
      if (supply) {
        this.createForm.quantity = supply.min_order_quantity || 1
      }
    },

    /** 提交创建订单 */
    async submitCreateOrder() {
      this.submitLoading = true
      try {
        const orderData = {
          supply_info_id: this.createForm.supply_info_id,
          quantity: this.createForm.quantity,
          expected_delivery_date: this.createForm.expected_delivery_date
            ? formatDate(this.createForm.expected_delivery_date)
            : undefined,
          notes: this.createForm.notes || undefined
        }
        const response = await orderApi.createOrder(orderData)
        this.showCreateDialog = false
        return response.data
      } finally {
        this.submitLoading = false
      }
    },

    openCreateDialog() {
      this.createForm = defaultCreateForm()
      this.supplyOptions = []
      this.showCreateDialog = true
    },

    closeCreateDialog() {
      this.showCreateDialog = false
      this.createForm = defaultCreateForm()
      this.supplyOptions = []
    },

    // ── 物流 ─────────────────────────────────────────────

    async fetchLogisticsCompanies() {
      try {
        const response = await logisticsApi.getCompanies()
        this.logisticsList = response.data?.data || []
      } catch {
        // 非关键操作
      }
    },

    // ── 订单操作 ─────────────────────────────────────────

    /**
     * 创建订单（药店下单）- 原始 API 封装
     * @param {Object} payload — { supply_id, items, expected_delivery_date, notes }
     */
    async createOrder(payload) {
      const response = await orderApi.createOrder(payload)
      return response.data
    },

    /**
     * 供应商确认订单
     * @param {number} orderId
     * @param {'accept'|'reject'} action
     * @param {string} [reason] — 拒绝时必填
     */
    async confirmOrder(orderId, action, reason) {
      const payload = { action }
      if (reason) payload.reason = reason
      const response = await orderApi.confirmOrder(orderId, payload)
      return response.data
    },

    /** 药店取消订单 */
    async cancelOrder(orderId, reason) {
      const payload = reason ? { reason } : {}
      const response = await orderApi.cancelOrder(orderId, payload)
      return response.data
    },

    /** 供应商发货 */
    async shipOrder(orderId, trackingNumber) {
      const payload = { tracking_number: trackingNumber }
      const response = await orderApi.shipOrder(orderId, payload)
      return response.data
    },

    /** 药店确认收货 */
    async receiveOrder(orderId) {
      const response = await orderApi.receiveOrder(orderId, {})
      return response.data
    },

    /** 物流/管理员更新订单状态 */
    async updateStatus(orderId, status) {
      const response = await orderApi.updateOrderStatus(orderId, status)
      return response.data
    },

    // ── 弹窗 & 表单 ──────────────────────────────────────

    openDetail(order) {
      this.selectedOrder = order
      this.showDetailDialog = true
    },

    closeDetail() {
      this.selectedOrder = null
      this.showDetailDialog = false
    },

    openReject(order) {
      this.selectedOrder = order
      this.rejectForm = defaultRejectForm()
      this.showRejectDialog = true
      this.showDetailDialog = false
    },

    closeReject() {
      this.selectedOrder = null
      this.showRejectDialog = false
    },

    openShip(order) {
      this.selectedOrder = order
      this.shipForm = defaultShipForm()
      this.showShipDialog = true
      this.showDetailDialog = false
    },

    closeShip() {
      this.selectedOrder = null
      this.showShipDialog = false
    },

    /** 拒绝提交（封装 confirmOrder + UI 重置） */
    async submitReject(orderId) {
      this.rejectLoading = true
      try {
        await this.confirmOrder(orderId, 'reject', this.rejectForm.reason)
        this.closeReject()
      } finally {
        this.rejectLoading = false
      }
    },

    /** 发货提交（封装 shipOrder + UI 重置） */
    async submitShip(orderId) {
      this.shipLoading = true
      try {
        // 构建发货数据，支持物流公司选择
        const shipData = {}
        if (this.shipForm.tracking_number) shipData.tracking_number = this.shipForm.tracking_number
        if (this.shipForm.logistics_tenant_id) shipData.logistics_tenant_id = this.shipForm.logistics_tenant_id
        if (this.shipForm.notes) shipData.notes = this.shipForm.notes

        await orderApi.shipOrder(orderId, shipData)
        this.closeShip()
      } finally {
        this.shipLoading = false
      }
    },

    // ── 预选供应信息去重 ─────────────────────────────────

    markSupplyProcessed(supplyId, timestamp) {
      this.processedSupplyId = supplyId
      this.processedSupplyTimestamp = timestamp || Date.now()
    },

    isSupplyAlreadyProcessed(supplyId, routeTimestamp) {
      if (routeTimestamp > 0 && this.processedSupplyTimestamp === routeTimestamp) return true
      if (routeTimestamp === 0 && this.processedSupplyId === supplyId) {
        return (Date.now() - this.processedSupplyTimestamp) < 1000
      }
      return false
    }
  }
})
