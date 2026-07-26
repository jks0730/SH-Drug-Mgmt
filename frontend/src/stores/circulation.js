import { defineStore } from 'pinia'
import {
  reportCirculation,
  getCirculationRecords,
  traceDrug,
  getDashboard
} from '@/api/circulation'
import { orderApi } from '@/api/orders'

// ── 默认值工厂 ──────────────────────────────────────────────
const defaultTraceForm = () => ({
  tracking_number: ''
})

const defaultReportForm = () => ({
  tracking_number: '',
  transport_status: '',
  timestamp: '',
  latitude: null,
  longitude: null,
  remarks: ''
})

const defaultRegulatorPagination = () => ({
  page: 1,
  per_page: 20,
  total: 0,
  pages: 0,
  has_next: false,
  has_prev: false
})

// ── 运输状态映射（供视图引用） ──────────────────────────────
export const TRANSPORT_STATUS_MAP = {
  SHIPPED: { text: '待揽收', type: 'info' },
  IN_TRANSIT: { text: '运输中', type: 'warning' },
  DELIVERED: { text: '已送达', type: 'success' }
}

/** 合法的正向流转顺序 */
export const STATUS_FLOW_ORDER = ['SHIPPED', 'IN_TRANSIT', 'DELIVERED']

// ── Store ───────────────────────────────────────────────────
export const useCirculationStore = defineStore('circulation', {
  state: () => ({
    // ── 追溯查询 ──────────────────────────────────────
    traceForm: defaultTraceForm(),
    traceResult: null,
    tracing: false,

    // ── 流通数据上报 ──────────────────────────────────
    reportForm: defaultReportForm(),
    submitting: false,

    // ── 监管看板 ──────────────────────────────────────
    dashboardLoading: false,
    dashboardData: null,

    // ── 监管订单总览 ──────────────────────────────────
    regulatorOrders: [],
    regulatorOrdersLoading: false,
    regulatorPagination: defaultRegulatorPagination(),

    // ── 流通记录列表 ──────────────────────────────────
    recordsLoading: false,
    records: []
  }),

  getters: {
    /** 上报表单是否缺少 GPS 坐标 */
    hasGpsLocation: (state) =>
      state.reportForm.latitude !== null && state.reportForm.longitude !== null,

    /** 追溯结果是否有数据 */
    hasTraceResult: (state) => state.traceResult !== null,

    /** 追溯时间轴 */
    timeline: (state) => state.traceResult?.timeline || [],

    /** 追溯 Sankey 图数据 */
    sankey: (state) => state.traceResult?.sankey || null,

    /** 监管订单总数 */
    regulatorOrdersTotal: (state) => state.regulatorPagination.total
  },

  actions: {
    // ── 追溯查询 ──────────────────────────────────────

    /** 按运单号追溯药品全生命周期 */
    async executeTrace(trackingNumber) {
      this.tracing = true
      this.traceResult = null
      try {
        const result = await traceDrug({ tracking_number: trackingNumber })
        this.traceResult = result
        return result
      } finally {
        this.tracing = false
      }
    },

    resetTrace() {
      this.traceForm = defaultTraceForm()
      this.traceResult = null
    },

    // ── 流通数据上报 ──────────────────────────────────

    /** 提交一条流通上报 */
    async submitReport() {
      this.submitting = true
      try {
        const payload = {
          tracking_number: this.reportForm.tracking_number.trim(),
          transport_status: this.reportForm.transport_status,
          timestamp: new Date(this.reportForm.timestamp).toISOString(),
          latitude: parseFloat(this.reportForm.latitude),
          longitude: parseFloat(this.reportForm.longitude)
        }
        if (this.reportForm.remarks) {
          payload.remarks = this.reportForm.remarks.trim()
        }
        const result = await reportCirculation(payload)
        return result
      } finally {
        this.submitting = false
      }
    },

    resetReportForm() {
      this.reportForm = defaultReportForm()
    },

    // ── 流通记录查询 ──────────────────────────────────

    async fetchCirculationRecords(trackingNumber) {
      this.recordsLoading = true
      try {
        const result = await getCirculationRecords(trackingNumber)
        this.records = result?.records || []
        return this.records
      } finally {
        this.recordsLoading = false
      }
    },

    // ── 监管看板 ──────────────────────────────────────

    async fetchDashboard(params = {}) {
      this.dashboardLoading = true
      try {
        const result = await getDashboard(params)
        this.dashboardData = result
        return result
      } finally {
        this.dashboardLoading = false
      }
    },

    // ── 监管订单总览 ──────────────────────────────────

    async fetchRegulatorOrders(page) {
      this.regulatorOrdersLoading = true
      try {
        const resp = await orderApi.getOrders({
          page: page || this.regulatorPagination.page,
          per_page: this.regulatorPagination.per_page
        })
        const data = resp.data?.data || {}
        this.regulatorOrders = data.items || []
        this.regulatorPagination = data.pagination || this.regulatorPagination
      } finally {
        this.regulatorOrdersLoading = false
      }
    },

    changeRegulatorPage(page) {
      if (page < 1 || page > Math.max(1, this.regulatorPagination.pages || 1)) return
      this.fetchRegulatorOrders(page)
    },

    changeRegulatorPageSize(size) {
      this.regulatorPagination = {
        ...this.regulatorPagination,
        page: 1,
        per_page: size
      }
      this.fetchRegulatorOrders(1)
    }
  }
})
