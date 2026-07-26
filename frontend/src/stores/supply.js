import { defineStore } from 'pinia'
import { supplyApi, drugApi } from '@/api/supply'
import { orderApi } from '@/api/orders'

const defaultFilters = () => ({
  drugName: '',
  status: '',
  onlyMine: true
})

const defaultPagination = () => ({
  page: 1,
  perPage: 20,
  total: 0
})

const defaultForm = () => ({
  drug_id: '',
  available_quantity: 1,
  unit_price: 0.01,
  min_order_quantity: 1,
  valid_until: '',
  description: ''
})

const formatDateForSubmit = (date) => {
  if (!date) return ''
  if (typeof date === 'string') return date.slice(0, 10)

  const value = new Date(date)
  const year = value.getFullYear()
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export const validateSupplyForm = (form) => {
  const errors = []

  if (!form.drug_id) {
    errors.push('请选择药品')
  }
  if (!Number.isFinite(Number(form.available_quantity)) || Number(form.available_quantity) <= 0) {
    errors.push('可供数量必须大于0')
  }
  if (!Number.isFinite(Number(form.unit_price)) || Number(form.unit_price) <= 0) {
    errors.push('单价必须大于0')
  }
  if (!Number.isFinite(Number(form.min_order_quantity)) || Number(form.min_order_quantity) <= 0) {
    errors.push('最小起订量必须大于0')
  }
  if (!form.valid_until) {
    errors.push('请选择有效期')
  }

  return {
    valid: errors.length === 0,
    errors
  }
}

export const buildSupplyPayload = (form) => ({
  drug_id: form.drug_id,
  available_quantity: form.available_quantity,
  unit_price: form.unit_price,
  min_order_quantity: form.min_order_quantity,
  valid_until: formatDateForSubmit(form.valid_until),
  description: form.description
})

export const useSupplyStore = defineStore('supply', {
  state: () => ({
    loading: false,
    submitting: false,
    drugsLoading: false,
    items: [],
    drugOptions: [],
    filters: defaultFilters(),
    pagination: defaultPagination(),
    form: defaultForm(),
    editingItem: null,
    hasPendingOrders: false,
    pendingOrdersCount: 0,

    // B2B 首页最新记录
    b2bRecordsLoading: false,
    b2bRecords: []
  }),

  getters: {
    isValidForm: (state) => validateSupplyForm(state.form).valid
  },

  actions: {
    async fetchSupplyList() {
      this.loading = true
      try {
        const params = {
          page: this.pagination.page,
          per_page: this.pagination.perPage,
          only_mine: this.filters.onlyMine,
          drug_name: this.filters.drugName?.trim() || undefined,
          status: this.filters.status || undefined
        }

        const response = await supplyApi.getSupplyList(params)
        const data = response.data?.data || {}
        this.items = data.items || []
        this.pagination.total = data.pagination?.total || 0
        return this.items
      } finally {
        this.loading = false
      }
    },

    async searchDrugs(query) {
      const keyword = query?.trim() || ''
      if (!keyword) {
        this.drugOptions = []
        return []
      }

      this.drugsLoading = true
      try {
        const response = await drugApi.getDrugList({ search: keyword, per_page: 50 })
        this.drugOptions = response.data?.data?.items || []
        return this.drugOptions
      } finally {
        this.drugsLoading = false
      }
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
      this.pagination.page = 1
    },

    resetForm() {
      this.form = defaultForm()
      this.editingItem = null
      this.hasPendingOrders = false
      this.pendingOrdersCount = 0
      this.drugOptions = []
    },

    startCreate() {
      this.resetForm()
    },

    async startEdit(item) {
      this.editingItem = item
      this.form = {
        drug_id: item.drug_id,
        available_quantity: item.available_quantity,
        unit_price: item.unit_price,
        min_order_quantity: item.min_order_quantity,
        valid_until: item.valid_until,
        description: item.description || ''
      }
      this.drugOptions = item.drug ? [item.drug] : []
      await this.checkPendingOrders(item.id)
    },

    async checkPendingOrders(supplyId) {
      const response = await supplyApi.getSupplyInfo(supplyId)
      const supplyInfo = response.data?.data
      this.hasPendingOrders = Boolean(supplyInfo?.has_pending_orders)
      this.pendingOrdersCount = supplyInfo?.pending_orders_count || 0
    },

    async submitForm() {
      const validation = validateSupplyForm(this.form)
      if (!validation.valid) {
        const error = new Error(validation.errors[0] || '表单校验失败')
        error.validationErrors = validation.errors
        throw error
      }

      this.submitting = true
      try {
        const payload = buildSupplyPayload(this.form)
        if (this.editingItem) {
          await supplyApi.updateSupplyInfo(this.editingItem.id, payload)
          return { mode: 'update' }
        }

        await supplyApi.createSupplyInfo(payload)
        return { mode: 'create' }
      } catch (error) {
        const errorData = error.response?.data
        if (errorData?.pending_orders_count) {
          this.hasPendingOrders = true
          this.pendingOrdersCount = errorData.pending_orders_count
        }
        throw error
      } finally {
        this.submitting = false
      }
    },

    async updateStatus(item, status) {
      await supplyApi.updateSupplyInfo(item.id, { status })
    },

    async deleteSupplyInfo(item) {
      await supplyApi.deleteSupplyInfo(item.id)
    },

    // ── B2B 首页最新记录 ─────────────────────────────────

    /** 获取 B2B 首页最新供应+订单记录（合并展示） */
    async fetchB2BRecords() {
      this.b2bRecordsLoading = true
      try {
        const records = []

        // 获取最新供应信息
        try {
          const supplyResponse = await supplyApi.getSupplyList({ per_page: 5 })
          if (supplyResponse.data?.data?.items) {
            supplyResponse.data.data.items.forEach(item => {
              records.push({
                type: 'supply',
                typeName: '供应信息',
                drugName: item.drug?.generic_name || '未知药品',
                quantityAndPrice: `${item.available_quantity}个 / ¥${item.unit_price}`,
                status: item.status,
                statusText: item.status === 'ACTIVE' ? '有效' : '无效',
                date: this._formatShortDate(item.created_at),
                operatorName: item.tenant?.name || '未知',
                createdAt: item.created_at
              })
            })
          }
        } catch {
          // 获取供应信息失败不影响订单记录
        }

        // 获取最新订单
        try {
          const ordersResponse = await orderApi.getOrders({ per_page: 5 })
          if (ordersResponse.data?.data?.items) {
            ordersResponse.data.data.items.forEach(item => {
              const drugName = item.items?.[0]?.drug?.generic_name || '未知药品'
              const quantity = item.items?.[0]?.quantity || 0
              const unitPrice = item.items?.[0]?.unit_price || 0

              records.push({
                type: 'order',
                typeName: '采购订单',
                drugName,
                quantityAndPrice: `${quantity}个 / ¥${unitPrice}`,
                status: item.status,
                statusText: this._getOrderStatusText(item.status),
                date: this._formatShortDate(item.created_at),
                operatorName: item.buyer_tenant?.name || '未知',
                createdAt: item.created_at
              })
            })
          }
        } catch {
          // 获取订单信息失败不影响供应记录
        }

        // 按创建时间排序，最新的在前
        records.sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt))
        this.b2bRecords = records.slice(0, 10)
      } finally {
        this.b2bRecordsLoading = false
      }
    },

    /** 格式化短日期（月日 时:分） */
    _formatShortDate(dateStr) {
      if (!dateStr) return ''
      const date = new Date(dateStr)
      return date.toLocaleDateString('zh-CN', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    },

    /** 订单状态文案 */
    _getOrderStatusText(status) {
      const map = {
        PENDING: '待确认', CONFIRMED: '已确认', SHIPPED: '已发货',
        IN_TRANSIT: '运输中', DELIVERED: '已送达', COMPLETED: '已完成',
        CANCELLED_BY_PHARMACY: '药店取消', CANCELLED_BY_SUPPLIER: '供应商取消',
        EXPIRED_CANCELLED: '超时取消'
      }
      return map[status] || status
    }
  }
})
