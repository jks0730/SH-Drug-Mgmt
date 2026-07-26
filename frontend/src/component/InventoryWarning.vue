<template>
  <div class="inventory-warning">
    <div class="header">
      <div>
        <h3>库存预警管理</h3>
        <p>按严重预警、低库存、近效期分模块查看库存风险。</p>
      </div>
      <div class="header-actions">
        <el-button :loading="loading" :icon="Refresh" circle @click="refreshWarnings" />
        <el-button v-if="userRole === 'admin'" type="primary" :loading="scanLoading" :icon="Search" @click="triggerManualScan">
          手动扫描
        </el-button>
      </div>
    </div>

    <el-row :gutter="16" class="stats-panel">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="stats-card critical" shadow="never" @click="switchType('critical')">
          <strong>{{ summaryData.critical_count || 0 }}</strong>
          <span>严重预警</span>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="stats-card low-stock" shadow="never" @click="switchType('low_stock')">
          <strong>{{ summaryData.low_stock_count || 0 }}</strong>
          <span>低库存</span>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="stats-card near-expiry" shadow="never" @click="switchType('near_expiry')">
          <strong>{{ summaryData.near_expiry_count || 0 }}</strong>
          <span>近效期</span>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="stats-card total" shadow="never" @click="switchType('all')">
          <strong>{{ summaryData.total_warnings || 0 }}</strong>
          <span>全部预警</span>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never">
      <el-tabs v-model="activeType" @tab-change="handleTypeChange">
        <el-tab-pane label="全部预警" name="all" />
        <el-tab-pane label="严重预警" name="critical" />
        <el-tab-pane label="低库存" name="low_stock" />
        <el-tab-pane label="近效期" name="near_expiry" />
      </el-tabs>

      <div v-loading="loading" class="warnings-list-container">
        <el-empty v-if="!loading && warningsList.length === 0" description="暂无预警信息" :image-size="80" />

        <el-table v-else :data="warningsList" stripe>
          <el-table-column label="药品名称" min-width="180">
            <template #default="{ row }">
              <div class="drug-name">{{ getDrugName(row) }}</div>
              <div v-if="getDrugBrand(row)" class="drug-brand">{{ getDrugBrand(row) }}</div>
            </template>
          </el-table-column>

          <el-table-column prop="batch_number" label="生产批号" width="140" />

          <el-table-column prop="quantity" label="库存数量" width="110" align="right">
            <template #default="{ row }">
              <span :class="{ danger: row.quantity === 0, warning: row.quantity > 0 && row.quantity < 10 }">
                {{ row.quantity }}
              </span>
            </template>
          </el-table-column>

          <el-table-column label="有效期" width="130">
            <template #default="{ row }">
              <span :class="getExpiryClass(row.expiry_date)">{{ formatDate(row.expiry_date) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="预警类型" min-width="180">
            <template #default="{ row }">
              <el-tag
                v-for="warningType in row.warning_types || []"
                :key="warningType.type"
                :type="warningType.severity === 'critical' ? 'danger' : 'warning'"
                size="small"
                class="warning-tag"
              >
                {{ warningType.message || getWarningTypeText(warningType.type) }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="级别" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="getMaxSeverity(row.warning_types) === 'critical' ? 'danger' : 'warning'" size="small">
                {{ getMaxSeverity(row.warning_types) === 'critical' ? '严重' : '预警' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>

        <Pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.perPage"
          :page-sizes="[10, 20, 50]"
          :total="pagination.total"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, Search } from '@element-plus/icons-vue'
import { inventoryWarningApi } from '@/api/inventory'
import { formatDate } from '@/utils/date'
import { getCurrentUser } from '@/utils/authSession'
import Pagination from '@/component/Pagination.vue'

const loading = ref(false)
const scanLoading = ref(false)
const activeType = ref('all')
const warningsList = ref([])
const summaryData = ref({})

const currentUser = getCurrentUser()
const userRole = computed(() => currentUser?.role || '')

const pagination = reactive({
  page: 1,
  perPage: 20,
  total: 0
})

const warningFetchers = {
  all: (params) => inventoryWarningApi.getWarnings({ ...params, warning_type: 'all' }),
  critical: (params) => inventoryWarningApi.getCriticalWarnings(params),
  low_stock: (params) => inventoryWarningApi.getLowStockWarnings(params),
  near_expiry: (params) => inventoryWarningApi.getNearExpiryWarnings(params)
}

const fetchWarnings = async () => {
  loading.value = true
  try {
    const data = await warningFetchers[activeType.value]({
      page: pagination.page,
      per_page: pagination.perPage
    })
    warningsList.value = data.warnings || []
    pagination.total = data.pagination?.total || 0
    if (data.statistics) summaryData.value = data.statistics
  } catch (error) {
    ElMessage.error(error.message || '获取预警列表失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

const fetchWarningSummary = async () => {
  try {
    const data = await inventoryWarningApi.getWarningSummary()
    summaryData.value = data.summary || {}
  } catch (error) {
    ElMessage.warning(error.message || '获取预警摘要失败')
  }
}

const refreshWarnings = () => {
  fetchWarnings()
  fetchWarningSummary()
}

const switchType = (type) => {
  activeType.value = type
  handleTypeChange()
}

const handleTypeChange = () => {
  pagination.page = 1
  fetchWarnings()
}

const handleSizeChange = (size) => {
  pagination.perPage = size
  pagination.page = 1
  fetchWarnings()
}

const handleCurrentChange = (page) => {
  pagination.page = page
  fetchWarnings()
}

const triggerManualScan = async () => {
  scanLoading.value = true
  try {
    await inventoryWarningApi.scanWarnings()
    ElMessage.success('预警扫描完成')
    refreshWarnings()
  } catch (error) {
    ElMessage.error(error.message || '扫描失败，请稍后重试')
  } finally {
    scanLoading.value = false
  }
}

const getDrugName = (row = {}) => row.drug?.generic_name || row.drug_name || row.drug?.brand_name || row.drug_brand || '未知药品'
const getDrugBrand = (row = {}) => row.drug?.brand_name || row.drug_brand || ''

const getExpiryClass = (dateStr) => {
  if (!dateStr) return ''
  const diffDays = Math.ceil((new Date(dateStr).getTime() - Date.now()) / (1000 * 60 * 60 * 24))
  if (diffDays < 0) return 'danger'
  if (diffDays <= 30) return 'warning'
  return ''
}

const getWarningTypeText = (type) => {
  const map = {
    low_stock: '低库存',
    near_expiry: '近效期'
  }
  return map[type] || type
}

const getMaxSeverity = (warningTypes) => {
  if (!warningTypes || warningTypes.length === 0) return 'warning'
  return warningTypes.some((warning) => warning.severity === 'critical') ? 'critical' : 'warning'
}

onMounted(refreshWarnings)
</script>

<style scoped>
.inventory-warning {
  padding: 12px;
}

.header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
  margin-bottom: 16px;
}

.header h3 {
  margin: 0 0 4px;
  color: #303133;
  font-size: 18px;
}

.header p {
  margin: 0;
  color: #606266;
  font-size: 14px;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.stats-panel {
  margin-bottom: 16px;
}

.stats-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-height: 88px;
  cursor: pointer;
}

.stats-card strong {
  font-size: 28px;
  line-height: 1;
}

.stats-card span {
  color: #606266;
}

.stats-card.critical strong,
.danger {
  color: #f56c6c;
}

.stats-card.low-stock strong,
.warning {
  color: #e6a23c;
}

.stats-card.near-expiry strong {
  color: #409eff;
}

.stats-card.total strong {
  color: #67c23a;
}

.warnings-list-container {
  min-height: 280px;
}

.drug-name {
  font-weight: 600;
  color: #303133;
}

.drug-brand {
  margin-top: 2px;
  color: #909399;
  font-size: 12px;
}

.warning-tag {
  margin: 2px 4px 2px 0;
}

@media (max-width: 768px) {
  .header {
    flex-direction: column;
  }
}
</style>
