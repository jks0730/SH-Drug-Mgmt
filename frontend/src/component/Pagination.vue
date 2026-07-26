<template>
  <div v-if="shouldRender" class="shared-pagination">
    <el-pagination
      v-model:current-page="localCurrentPage"
      v-model:page-size="localPageSize"
      :total="total"
      :page-sizes="pageSizes"
      :layout="layout"
      :background="background"
      :pager-count="pagerCount"
      :hide-on-single-page="hideOnSinglePage"
      :disabled="disabled"
      @size-change="handleSizeChange"
      @current-change="handleCurrentChange"
    />
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  currentPage: {
    type: Number,
    default: 1
  },
  pageSize: {
    type: Number,
    default: 20
  },
  total: {
    type: Number,
    default: 0
  },
  pageSizes: {
    type: Array,
    default: () => [10, 20, 50, 100]
  },
  layout: {
    type: String,
    default: 'total, sizes, prev, pager, next, jumper'
  },
  background: {
    type: Boolean,
    default: false
  },
  pagerCount: {
    type: Number,
    default: 7
  },
  hideOnSinglePage: {
    type: Boolean,
    default: false
  },
  hideWhenEmpty: {
    type: Boolean,
    default: true
  },
  disabled: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits([
  'update:current-page',
  'update:page-size',
  'current-change',
  'size-change',
  'change'
])

const shouldRender = computed(() => !props.hideWhenEmpty || props.total > 0)

const localCurrentPage = computed({
  get: () => props.currentPage,
  set: (value) => emit('update:current-page', value)
})

const localPageSize = computed({
  get: () => props.pageSize,
  set: (value) => emit('update:page-size', value)
})

const emitChange = (page = props.currentPage, pageSize = props.pageSize) => {
  emit('change', { page, pageSize })
}

const handleCurrentChange = (page) => {
  emit('current-change', page)
  emitChange(page, props.pageSize)
}

const handleSizeChange = (pageSize) => {
  emit('size-change', pageSize)
  emitChange(props.currentPage, pageSize)
}
</script>

<style scoped>
.shared-pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
  width: 100%;
}

.shared-pagination :deep(.el-pagination) {
  flex-wrap: wrap;
  gap: 6px;
  justify-content: center;
}
</style>
