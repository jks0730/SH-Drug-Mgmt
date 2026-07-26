import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import Pagination from '@/component/Pagination.vue'

const ElPaginationStub = {
  name: 'ElPagination',
  props: [
    'currentPage',
    'pageSize',
    'total',
    'pageSizes',
    'layout',
    'hideOnSinglePage',
    'disabled'
  ],
  emits: ['update:current-page', 'update:page-size', 'current-change', 'size-change'],
  template: `
    <div class="el-pagination-stub">
      <span class="meta">{{ currentPage }} / {{ pageSize }} / {{ total }}</span>
      <button class="next-page" @click="$emit('update:current-page', 2); $emit('current-change', 2)">page</button>
      <button class="change-size" @click="$emit('update:page-size', 50); $emit('size-change', 50)">size</button>
    </div>
  `
}

const mountPagination = (props = {}) => mount(Pagination, {
  props,
  global: {
    stubs: {
      ElPagination: ElPaginationStub
    }
  }
})

describe('Pagination', () => {
  it('hides empty pagination by default', () => {
    const wrapper = mountPagination({ total: 0 })

    expect(wrapper.find('.shared-pagination').exists()).toBe(false)
  })

  it('renders the unified pagination when total is greater than zero', () => {
    const wrapper = mountPagination({
      currentPage: 1,
      pageSize: 20,
      total: 42
    })

    expect(wrapper.find('.shared-pagination').exists()).toBe(true)
    expect(wrapper.find('.meta').text()).toBe('1 / 20 / 42')
  })

  it('emits model and change events for page changes', async () => {
    const wrapper = mountPagination({
      currentPage: 1,
      pageSize: 20,
      total: 42
    })

    await wrapper.find('.next-page').trigger('click')

    expect(wrapper.emitted('update:current-page')).toEqual([[2]])
    expect(wrapper.emitted('current-change')).toEqual([[2]])
    expect(wrapper.emitted('change')).toEqual([[{ page: 2, pageSize: 20 }]])
  })

  it('emits model and change events for page size changes', async () => {
    const wrapper = mountPagination({
      currentPage: 3,
      pageSize: 20,
      total: 100
    })

    await wrapper.find('.change-size').trigger('click')

    expect(wrapper.emitted('update:page-size')).toEqual([[50]])
    expect(wrapper.emitted('size-change')).toEqual([[50]])
    expect(wrapper.emitted('change')).toEqual([[{ page: 3, pageSize: 50 }]])
  })
})
