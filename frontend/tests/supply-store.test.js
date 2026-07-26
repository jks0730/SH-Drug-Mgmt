import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useSupplyStore, buildSupplyPayload, validateSupplyForm } from '@/stores/supply'
import { drugApi, supplyApi } from '@/api/supply'

vi.mock('@/api/supply', () => ({
  supplyApi: {
    getSupplyList: vi.fn(),
    getSupplyInfo: vi.fn(),
    createSupplyInfo: vi.fn(),
    updateSupplyInfo: vi.fn(),
    deleteSupplyInfo: vi.fn()
  },
  drugApi: {
    getDrugList: vi.fn()
  }
}))

describe('Supply Store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('validates required supply form fields', () => {
    const result = validateSupplyForm({
      drug_id: '',
      available_quantity: 0,
      unit_price: 0,
      min_order_quantity: 0,
      valid_until: ''
    })

    expect(result.valid).toBe(false)
    expect(result.errors).toEqual([
      '请选择药品',
      '可供数量必须大于0',
      '单价必须大于0',
      '最小起订量必须大于0',
      '请选择有效期'
    ])
  })

  it('builds a submit payload with local YYYY-MM-DD date format', () => {
    const payload = buildSupplyPayload({
      drug_id: 3,
      available_quantity: 120,
      unit_price: 18.6,
      min_order_quantity: 10,
      valid_until: new Date(2026, 3, 15),
      description: '首批供应'
    })

    expect(payload).toEqual({
      drug_id: 3,
      available_quantity: 120,
      unit_price: 18.6,
      min_order_quantity: 10,
      valid_until: '2026-04-15',
      description: '首批供应'
    })
  })

  it('fetches supply list with trimmed search text and default per_page=20', async () => {
    supplyApi.getSupplyList.mockResolvedValue({
      data: {
        data: {
          items: [{ id: 1, drug_name: '阿莫西林' }],
          pagination: { total: 1 }
        }
      }
    })
    const store = useSupplyStore()
    store.filters.drugName = ' 阿莫西林 '

    await store.fetchSupplyList()

    expect(supplyApi.getSupplyList).toHaveBeenCalledWith({
      page: 1,
      per_page: 20,
      only_mine: true,
      drug_name: '阿莫西林',
      status: undefined
    })
    expect(store.items).toEqual([{ id: 1, drug_name: '阿莫西林' }])
    expect(store.pagination.total).toBe(1)
  })

  it('submits new supply info through the store', async () => {
    supplyApi.createSupplyInfo.mockResolvedValue({ data: { data: { id: 8 } } })
    const store = useSupplyStore()
    Object.assign(store.form, {
      drug_id: 3,
      available_quantity: 120,
      unit_price: 18.6,
      min_order_quantity: 10,
      valid_until: '2026-04-15',
      description: '首批供应'
    })

    const result = await store.submitForm()

    expect(supplyApi.createSupplyInfo).toHaveBeenCalledWith({
      drug_id: 3,
      available_quantity: 120,
      unit_price: 18.6,
      min_order_quantity: 10,
      valid_until: '2026-04-15',
      description: '首批供应'
    })
    expect(result).toEqual({ mode: 'create' })
  })

  it('clears drug options for blank search text', async () => {
    const store = useSupplyStore()
    store.drugOptions = [{ id: 1 }]

    await store.searchDrugs('   ')

    expect(drugApi.getDrugList).not.toHaveBeenCalled()
    expect(store.drugOptions).toEqual([])
  })
})
