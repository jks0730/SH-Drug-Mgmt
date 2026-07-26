<template>
  <div class="inventory-container">
    <PlatformHeader active-nav="inventory" />

    <!-- 库存管理主内容区域 -->
    <div class="main-content">
      <div class="inventory-tabs">
        <div
          v-for="tab in inventoryTabs"
          :key="tab.key"
          class="tab-item"
          :class="{ active: activeInventoryTab === tab.key }"
          @click="setActiveInventoryTab(tab.key)"
        >
          {{ tab.label }}
        </div>
      </div>

      <div v-if="activeInventoryTab === 'overview'" class="tab-panel">
        <div v-if="myTenantId">
          <div class="section my-tenant-overview enhanced-overview-section">
            <div v-if="myTenantLoading" class="info-placeholder">正在加载企业信息...</div>
            <div v-else-if="myTenantError" class="info-placeholder error">
              {{ myTenantError }}
              <button class="ghost-btn retry-btn" @click="reloadMyTenant">重新加载</button>
            </div>
            <div v-else-if="myTenantDetail" class="tenant-overview-content">
              <div class="enterprise-info-card">
                <div class="enterprise-basic-info">
                  <div class="enterprise-details">
                    <h3 class="enterprise-name">{{ myTenantDetail.name }}</h3>
                    <p class="enterprise-address">{{ myTenantDetail.address }}</p>
                    <div class="enterprise-meta">
                      <span class="enterprise-type">{{ myTenantDetail.type }}</span>
                      <span class="enterprise-status" :class="{ active: myTenantDetail.is_active }">
                        {{ myTenantDetail.is_active ? '在营' : '停业' }}
                      </span>
                    </div>
                  </div>
                </div>
                <div class="enterprise-stats">
                  <div class="stat-item">
                    <span class="stat-number">{{ myTenantStats.total_batches }}</span>
                    <span class="stat-label">库存批次</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-number">{{ myTenantStats.unique_drugs }}</span>
                    <span class="stat-label">药品种类</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-number">{{ myTenantStats.total_quantity }}</span>
                    <span class="stat-label">总库存量</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-number">{{ myLatestUpdateText }}</span>
                    <span class="stat-label">最近更新</span>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="info-placeholder">暂无企业信息</div>
          </div>

          <div class="section my-tenant-inventory enhanced-inventory-section">
            <div class="section-header">
              <div>
                <h2 class="section-title">企业库存明细</h2>
                <p class="section-subtitle">当前企业的全部库存批次详情</p>
              </div>
              <div class="search-controls">
                <input
                  type="text"
                  placeholder="输入批次号、药品或供应商"
                  v-model="myInventoryKeyword"
                  @keyup.enter="searchMyInventory"
                />
                <button class="search-btn" :disabled="myInventoryLoading" @click="searchMyInventory">搜索</button>
                <button
                  class="ghost-btn"
                  :disabled="!myInventoryKeyword || myInventoryLoading"
                  @click="resetMyInventorySearch"
                >
                  重置
                </button>
              </div>
            </div>
            <div v-if="myInventoryLoading" class="info-placeholder">正在加载库存...</div>
            <div v-else-if="myInventoryError" class="info-placeholder error">{{ myInventoryError }}</div>
            <div v-else-if="!myInventory.length" class="info-placeholder">暂无库存数据</div>
            <div v-else class="table-wrapper">
              <table class="result-table my-inventory-table">
                <thead>
                  <tr>
                    <th>批次号</th>
                    <th>药品</th>
                    <th>数量</th>
                    <th>单价</th>
                    <th>生产日期</th>
                    <th>有效期</th>
                    <th>更新时间</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="item in myInventory" :key="item.id">
                    <td class="table-cell">
                      <template v-if="isAuthenticatedViewer">{{ item.batch_number }}</template>
                      <template v-else>—</template>
                    </td>
                    <td class="table-cell drug-cell">
                      <div class="drug-name">{{ item.drug_name || '—' }}</div>
                      <div class="drug-brand">{{ item.drug_brand }}</div>
                    </td>
                    <td class="table-cell">
                      <template v-if="isAuthenticatedViewer">{{ item.quantity }}</template>
                      <template v-else>需认证后查看</template>
                    </td>
                    <td class="table-cell">
                      <template v-if="isAuthenticatedViewer">{{ formatPrice(item.unit_price) }}</template>
                      <template v-else>—</template>
                    </td>
                    <td class="table-cell">{{ formatDate(item.production_date) }}</td>
                    <td class="table-cell">{{ formatDate(item.expiry_date) }}</td>
                    <td class="table-cell">{{ formatDateTime(item.updated_at) }}</td>
                  </tr>
                </tbody>
              </table>
              <Pagination
                v-model:current-page="myInventoryPagination.page"
                v-model:page-size="myInventoryPagination.per_page"
                :page-sizes="[10, 20, 50]"
                :total="myInventoryPagination.total"
                @current-change="changeMyInventoryPage"
                @size-change="changeMyInventoryPageSize"
              />
            </div>
          </div>
        </div>
        <div v-else class="info-placeholder">
          当前账号未关联企业，无法展示库存概览。
        </div>
      </div>

      <div v-else-if="activeInventoryTab === 'maintenance'" class="tab-panel">
        <div v-if="myTenantId && canManageInventory" class="section manual-inventory-section">
          <div class="section-header">
            <div></div>
          </div>
          <InventoryManagePanel />
        </div>
        <div v-else class="info-placeholder">
          该功能仅对已认证企业开放，请先完成企业认证或切换具备权限的账户。
        </div>
      </div>

      <div v-else class="tab-panel">
        <div class="section inventory-warning-section">
          <div class="section-header">
            <div></div>
          </div>
          <div style="padding: 10px 0">
            <InventoryWarning />
          </div>
        </div>
      </div>

    </div>
  </div>
</template>

<script>
import { useRouter, useRoute } from 'vue-router'
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { getCurrentUser } from '@/utils/authSession'
import { fetchInventory, fetchTenantDetail } from '@/api/catalog'
import PlatformHeader from '@/component/PlatformHeader.vue'
import InventoryWarning from '@/component/InventoryWarning.vue'
import InventoryManagePanel from '@/component/InventoryManagePanel.vue'
import Pagination from '@/component/Pagination.vue'

export default {
  name: 'Inventory',
  components: { PlatformHeader, InventoryWarning, InventoryManagePanel, Pagination },
  setup() {
    const router = useRouter()
    const route = useRoute()
    const currentUser = ref(getCurrentUser())
    const inventoryTabs = [
      { key: 'overview', label: '我的企业库存概览' },
      { key: 'maintenance', label: '库存维护' },
      { key: 'warning', label: '库存预警管理' }
    ]
    const activeInventoryTab = ref('overview')
    const isSupplier = computed(() => currentUser.value && currentUser.value.role === 'supplier')
    const isPharmacy = computed(() => currentUser.value && currentUser.value.role === 'pharmacy')
    const isAdmin = computed(() => currentUser.value && currentUser.value.role === 'admin')
    const isAuthenticatedViewer = computed(() => Boolean(currentUser.value && currentUser.value.role && currentUser.value.role !== 'unauth'))
    const canManageInventory = computed(() => isPharmacy.value || isSupplier.value || isAdmin.value)
    const myTenantId = computed(() => currentUser.value?.tenant_id || null)
    const createDefaultStats = () => ({
      total_batches: 0,
      unique_drugs: 0,
      total_quantity: 0,
      latest_update: null
    })
    const myTenantDetail = ref(null)
    const myTenantStats = ref(createDefaultStats())
    const myTenantLoading = ref(false)
    const myTenantError = ref('')
    const myInventory = ref([])
    const myInventoryKeyword = ref('')
    const myInventoryPagination = ref({ page: 1, per_page: 10, total: 0 })
    const myInventoryLoading = ref(false)
    const myInventoryError = ref('')

    const myInventoryTotalPages = computed(() => {
      const total = myInventoryPagination.value.total || 0
      const size = myInventoryPagination.value.per_page || 1
      return Math.max(1, Math.ceil(total / size))
    })

    const fetchMyTenantInfo = async () => {
      if (!myTenantId.value) return
      myTenantLoading.value = true
      myTenantError.value = ''
      try {
        const response = await fetchTenantDetail(myTenantId.value)
        myTenantDetail.value = response.tenant
        myTenantStats.value = response.stats || createDefaultStats()
      } catch (error) {
        myTenantError.value = error.message || '企业信息加载失败'
        myTenantDetail.value = null
        myTenantStats.value = createDefaultStats()
      } finally {
        myTenantLoading.value = false
      }
    }

    const fetchMyInventoryData = async () => {
      if (!myTenantId.value) return
      myInventoryLoading.value = true
      myInventoryError.value = ''
      try {
        const response = await fetchInventory({
          tenantId: myTenantId.value,
          keyword: myInventoryKeyword.value.trim(),
          page: myInventoryPagination.value.page,
          perPage: myInventoryPagination.value.per_page
        })
        myInventory.value = response.items || []
        myInventoryPagination.value = {
          page: response.page ?? myInventoryPagination.value.page,
          per_page: response.per_page ?? myInventoryPagination.value.per_page,
          total: typeof response.total === 'number' ? response.total : (response.items || []).length
        }
      } catch (error) {
        myInventoryError.value = error.message || '库存加载失败'
        myInventory.value = []
      } finally {
        myInventoryLoading.value = false
      }
    }

    const searchMyInventory = () => {
      myInventoryPagination.value = { ...myInventoryPagination.value, page: 1, total: 0 }
      fetchMyInventoryData()
    }

    const resetMyInventorySearch = () => {
      myInventoryKeyword.value = ''
      myInventoryPagination.value = { ...myInventoryPagination.value, page: 1, total: 0 }
      fetchMyInventoryData()
    }

    const changeMyInventoryPage = (page) => {
      const total = Math.max(1, myInventoryTotalPages.value)
      if (page < 1 || page > total) return
      myInventoryPagination.value = { ...myInventoryPagination.value, page }
      fetchMyInventoryData()
    }

    const changeMyInventoryPageSize = (size) => {
      myInventoryPagination.value = { ...myInventoryPagination.value, page: 1, per_page: size }
      fetchMyInventoryData()
    }

    const formatDate = (value) => {
      if (!value) return '—'
      return String(value).slice(0, 10)
    }

    const formatPrice = (value) => {
      if (value === null || value === undefined || value === '') return '—'
      return `¥${Number(value).toFixed(2)}`
    }

    const formatDateTime = (value) => {
      if (!value) return '—'
      return String(value).replace('T', ' ').replace('Z', '')
    }

    const myLatestUpdateText = computed(() => {
      if (!myTenantStats.value.latest_update) return '—'
      return formatDateTime(myTenantStats.value.latest_update)
    })

    const reloadMyTenant = () => {
      if (!myTenantId.value) return
      fetchMyTenantInfo()
      fetchMyInventoryData()
    }

    watch(myTenantId, (tenantId) => {
      if (!tenantId) {
        myTenantDetail.value = null
        myTenantError.value = ''
        myTenantStats.value = createDefaultStats()
        myInventory.value = []
        return
      }
      myInventoryPagination.value = { ...myInventoryPagination.value, page: 1, total: 0 }
      fetchMyTenantInfo()
      fetchMyInventoryData()
    }, { immediate: true })

    const setActiveInventoryTab = (tab) => {
      activeInventoryTab.value = tab
    }

    const refreshUser = () => {
      currentUser.value = getCurrentUser()
    }

    onMounted(() => {
      window.addEventListener('storage', refreshUser)
    })
    onBeforeUnmount(() => {
      window.removeEventListener('storage', refreshUser)
    })

    return {
      inventoryTabs,
      activeInventoryTab,
      setActiveInventoryTab,
      currentUser,
      isAuthenticatedViewer,
      isSupplier,
      isAdmin,
      isPharmacy,
      canManageInventory,
      myTenantId,
      myTenantDetail,
      myTenantStats,
      myTenantLoading,
      myTenantError,
      myLatestUpdateText,
      reloadMyTenant,
      myInventory,
      myInventoryKeyword,
      myInventoryPagination,
      myInventoryLoading,
      myInventoryError,
      myInventoryTotalPages,
      searchMyInventory,
      resetMyInventorySearch,
      changeMyInventoryPage,
      changeMyInventoryPageSize,
      formatDate,
      formatPrice,
      formatDateTime
    }
  }
}
</script>

<style scoped>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

.inventory-container {
  min-height: 100vh;
  background-color: #f5f7fa;
  font-family: "Microsoft YaHei", Arial, sans-serif;
  display: flex;
  flex-direction: column;
  line-height: 1.6;
}

/* 顶部导航栏样式 - 与Home.vue保持一致 */
.header {
  background-color: #fff;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  padding: 15px 0;
  width: 100%;
}

/* 确保 header 内部不受父容器 line-height 影响 */
.header {
  line-height: normal;
}

.header-content {
  width: 100%;
  max-width: 100%;
  margin: 0 auto;
  padding: 0 20px;
}

.platform-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.platform-title {
  font-size: 24px;
  font-weight: bold;
  color: #1a73e8;
  margin: 0;
}

.current-date {
  color: #666;
  font-size: 16px;
}

.nav-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1px solid #eee;
  padding-top: 15px;
}

.nav-menu {
  display: flex;
  gap: 30px;
}

.nav-item {
  font-size: 16px;
  color: #333;
  cursor: pointer;
  padding: 5px 0;
  transition: color 0.3s;
}

.nav-item:hover {
  color: #1a73e8;
}

.nav-item.active {
  color: #1a73e8;
  border-bottom: 2px solid #1a73e8;
}

.user-actions {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  padding: 6px 16px;
  border-radius: 999px;
  background-color: #f0f5ff;
  color: #1a73e8;
  font-size: 14px;
  font-weight: 600;
  margin-right: 10px;
}

.user-info {
  display: flex;
  align-items: center;
  padding: 6px 12px;
  border-radius: 999px;
  background-color: #f0f5ff;
  color: #1a73e8;
  font-size: 14px;
  font-weight: 600;
  margin-right: 10px;
  gap: 8px;
}
.user-name {
  white-space: nowrap;
}
.user-role {
  padding: 2px 10px;
  border-radius: 999px;
  background-color: #fff;
  border: 1px solid rgba(26, 115, 232, 0.2);
  font-size: 12px;
  color: #1a73e8;
}
.auth-btn {
  background-color: #fff;
  color: #1a73e8;
  border: 1px solid #1a73e8;
  padding: 8px 16px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  margin-right: 10px;
}

.auth-btn:hover {
  background-color: rgba(26, 115, 232, 0.08);
}

.review-btn {
  background-color: #fff7e6;
  color: #b76c00;
  border: 1px solid #f3e5b8;
  padding: 8px 14px;
  border-radius: 4px;
  cursor: pointer;
  margin-right: 10px;
}

.review-btn:hover {
  background-color: #ffeccc;
}

.admin-btn {
  background-color: #f0f5ff;
  color: #1a73e8;
  border: 1px solid #d6e4ff;
  padding: 8px 14px;
  border-radius: 4px;
  cursor: pointer;
  margin-right: 10px;
}

.admin-btn:hover {
  background-color: #e5edff;
}

.change-btn {
  border: 1px solid #1a73e8;
  background-color: transparent;
  color: #1a73e8;
  padding: 6px 14px;
  border-radius: 4px;
  cursor: pointer;
  margin-right: 10px;
  transition: background-color 0.3s;
}

.change-btn:hover {
  background-color: rgba(26, 115, 232, 0.08);
}

.login-btn {
  background-color: #1a73e8;
  color: white;
  border: none;
  padding: 8px 20px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background-color 0.3s;
}

.login-btn:hover {
  background-color: #0d62d9;
}

/* 精确覆盖：确保库存页面顶栏行距与 Home.vue 完全一致 */
.header .platform-title {
  font-size: 24px;
  font-weight: bold;
  line-height: 1;
  margin: 0;
}
.header .platform-info {
  margin-bottom: 15px;
}
.header {
  padding: 15px 0;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}
.nav-section {
  padding-top: 15px;
}
.nav-menu {
  gap: 30px;
}
.nav-item {
  padding: 5px 0;
}

/* 按钮垂直间距调整，增加上下呼吸感 */
.user-actions button,
.search-controls button,
.filters > button,
.ghost-btn,
.auth-btn,
.review-btn,
.admin-btn,
.login-btn,
.search-btn {
  margin-top: 8px;
  margin-bottom: 8px;
}

/* 主内容区域样式 */
.main-content {
  flex: 1;
  width: 100%;
  max-width: 100%;
  margin: 0;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}


.inventory-tabs {
  display: flex;
  gap: 40px;
  padding: 0 8px;
  border-bottom: 1px solid #e5e5e5;
  background: transparent;
}

.tab-item {
  position: relative;
  padding: 10px 0;
  font-size: 14px;
  color: #555;
  cursor: pointer;
  transition: color 0.2s ease;
}

.tab-item::after {
  content: '';
  position: absolute;
  left: 0;
  bottom: 0;
  height: 2px;
  width: 100%;
  background-color: transparent;
  transition: background-color 0.2s ease;
}

.tab-item.active {
  color: #1a73e8;
  font-weight: 600;
}

.tab-item.active::after {
  background-color: #1a73e8;
}

.tab-panel {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.section {
  background-color: #fff;
  border-radius: 8px;
  box-shadow: 0 1px 6px rgba(10, 20, 30, 0.04);
  padding: 20px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 16px;
  color: #222;
}

.section-subtitle {
  margin-top: 6px;
  color: #6b7280;
  font-size: 14px;
}

.warning-note {
  font-size: 12px;
  color: #9ca3af;
}

.tag {
  padding: 4px 12px;
  border-radius: 999px;
  background-color: #e8f0fe;
  color: #1a73e8;
  font-size: 13px;
  height: fit-content;
}

.ghost-btn {
  background-color: transparent;
  border: 1px solid #1a73e8;
  color: #1a73e8;
  padding: 8px 14px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}

.ghost-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.ghost-btn:not(:disabled):hover {
  background-color: #e8f2ff;
}

.table-wrapper {
  overflow-x: auto;
}

.result-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0 12px;
}

.result-table th,
.result-table td {
  text-align: left;
  border-bottom: none;
  font-size: 14px;
  vertical-align: middle;
}

.result-table tbody tr:hover {
  background-color: rgba(33, 150, 243, 0.04);
}

.result-table th {
  background-color: #f7f9fc;
  color: #555;
}

.info-placeholder {
  text-align: center;
  color: #6b7280;
  padding: 28px 0;
}

.info-placeholder.error {
  color: #d93025;
}

.retry-btn {
  margin-left: 12px;
}

.tenant-overview-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 无填充的区块框：用于将若干元组信息视觉分组 */
.tuple-box {
  border: 1px solid rgba(26, 115, 232, 0.12);
  border-radius: 8px;
  padding: 10px;
  background-color: transparent;
  display: block;
}
.tuple-box.small {
  padding: 6px 8px;
  font-size: 13px;
}

.tenant-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.tenant-address {
  color: #6b7280;
  margin-top: 4px;
}

.tenant-tags {
  display: flex;
  gap: 12px;
  align-items: center;
}

.status {
  font-size: 13px;
  padding: 4px 12px;
  border-radius: 999px;
  background-color: #f5f5f5;
  color: #999;
}

.status.active {
  background-color: #e6f4ea;
  color: #1e8e3e;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 16px;
}

.stat-card {
  background-color: #fbfdff;
  border-radius: 6px;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.stat-label {
  font-size: 13px;
  color: #6b7280;
}

.stat-value {
  font-size: 20px;
  font-weight: bold;
  color: #1a73e8;
}

.my-inventory-table .drug-name {
  font-weight: 600;
}

.my-inventory-table .drug-brand {
  font-size: 12px;
  color: #6b7280;
}

.search-btn {
  background: linear-gradient(135deg, #2196f3 0%, #1976d2 100%);
  color: white;
  border: none;
  padding: 8px 16px;
  border-radius: 0 4px 4px 0;
  cursor: pointer;
  font-weight: 500;
  transition: all 0.2s ease;
}

.search-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(33, 150, 243, 0.3);
}

/* 增强的库存概览部分样式 */
.enhanced-overview-section {
  background: linear-gradient(135deg, #ffffff 0%, #f8fbff 100%);
  border: 1px solid #e1f5fe;
  box-shadow: 0 2px 16px rgba(33, 150, 243, 0.08);
  border-radius: 12px;
}

.enhanced-overview-section .section-title {
  color: #1976d2;
  font-size: 18px;
  font-weight: 700;
}

.enhanced-overview-section .section-subtitle {
  color: #546e7a;
  font-size: 14px;
  margin-top: 4px;
}

/* 企业信息卡片 */
.enterprise-info-card {
  background: #ffffff;
  border-radius: 8px;
  padding: 20px;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  box-shadow: 0 1px 6px rgba(33, 150, 243, 0.06);
  border: 1px solid #e3f2fd;
  gap: 32px;
}

.enterprise-basic-info {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  flex: 1;
}

.enterprise-details {
  flex: 1;
}

.enterprise-name {
  color: #1565c0;
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 8px 0;
  line-height: 1.2;
}

.enterprise-address {
  color: #78909c;
  font-size: 14px;
  margin: 0 0 12px 0;
  line-height: 1.4;
}

.enterprise-meta {
  display: flex;
  gap: 12px;
  align-items: center;
}

.enterprise-type {
  padding: 4px 12px;
  border-radius: 16px;
  background-color: #e3f2fd;
  color: #1976d2;
  font-size: 12px;
  font-weight: 500;
}

.enterprise-status {
  padding: 4px 12px;
  border-radius: 16px;
  background-color: #f5f5f5;
  color: #757575;
  font-size: 12px;
  font-weight: 500;
}

.enterprise-status.active {
  background-color: #e8f5e8;
  color: #2e7d32;
}

/* 企业统计数据 */
.enterprise-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  min-width: 400px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px 8px;
  background: linear-gradient(135deg, #f8fbff 0%, #ffffff 100%);
  border-radius: 8px;
  border: 1px solid #e1f5fe;
  text-align: center;
  transition: all 0.2s ease;
}

.stat-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(33, 150, 243, 0.12);
}

.stat-number {
  color: #1565c0;
  font-size: 16px;
  font-weight: 700;
  line-height: 1.2;
  margin-bottom: 2px;
}

.stat-label {
  color: #78909c;
  font-size: 11px;
  font-weight: 500;
}

/* 增强的库存明细部分样式 */
.enhanced-inventory-section {
  background: linear-gradient(135deg, #ffffff 0%, #f8fbff 100%);
  border: 1px solid #e1f5fe;
  box-shadow: 0 2px 16px rgba(33, 150, 243, 0.08);
  border-radius: 12px;
  margin-top: 40px;
}

.enhanced-inventory-section .section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 2px solid #e3f2fd;
}

.enhanced-inventory-section .section-title {
  color: #1976d2;
  font-size: 18px;
  font-weight: 700;
}

.enhanced-inventory-section .section-subtitle {
  color: #546e7a;
  font-size: 14px;
  margin-top: 4px;
}

.search-controls {
  display: flex;
  gap: 8px;
  align-items: center;
}

.search-controls input {
  padding: 10px 16px;
  border: 2px solid #e1f5fe;
  border-radius: 8px 0 0 8px;
  font-size: 14px;
  width: 280px;
  outline: none;
  transition: border-color 0.2s;
  background: #ffffff;
}

.search-controls input:focus {
  border-color: #2196f3;
  box-shadow: 0 0 0 2px rgba(33, 150, 243, 0.1);
}

.enhanced-inventory-section .search-btn {
  background: linear-gradient(135deg, #2196f3 0%, #1976d2 100%);
  color: white;
  border: none;
  padding: 10px 16px;
  border-radius: 0 8px 8px 0;
  cursor: pointer;
  font-weight: 500;
  transition: all 0.2s ease;
}

.enhanced-inventory-section .search-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(33, 150, 243, 0.3);
}

.enhanced-inventory-section .my-inventory-table {
  background-color: #ffffff;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 1px 8px rgba(33, 150, 243, 0.06);
  border: 1px solid #e3f2fd;
}

.enhanced-inventory-section .my-inventory-table th {
  background: linear-gradient(135deg, #1976d2 0%, #1565c0 100%);
  color: white;
  font-weight: 600;
  padding: 14px 16px;
  text-align: left;
  font-size: 13px;
  letter-spacing: 0.5px;
  border: none;
}

.enhanced-inventory-section .my-inventory-table .table-cell {
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
  font-size: 14px;
  color: #333;
  vertical-align: middle;
  transition: background-color 0.2s ease;
}

.enhanced-inventory-section .my-inventory-table .drug-cell {
  padding: 10px 16px;
}

.enhanced-inventory-section .my-inventory-table tbody tr {
  transition: all 0.2s ease;
}

.enhanced-inventory-section .my-inventory-table tbody tr:last-child .table-cell {
  border-bottom: none;
}

.enhanced-inventory-section .my-inventory-table tbody tr:nth-child(even) {
  background-color: #f8fbff;
}

.enhanced-inventory-section .my-inventory-table tbody tr:hover {
  background-color: #e3f2fd;
  transform: none;
  transition: all 0.2s ease;
}

.enhanced-inventory-section .my-inventory-table tbody tr:hover .table-cell {
  background-color: transparent;
}

.enhanced-inventory-section .my-inventory-table .drug-name {
  font-weight: 600;
  color: #333;
  margin-bottom: 2px;
}

.enhanced-inventory-section .my-inventory-table .drug-brand {
  font-size: 12px;
  color: #78909c;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .platform-info {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  
  .nav-section {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .nav-menu {
    flex-wrap: wrap;
  }
  
  .main-content {
    padding: 10px;
  }
  
  .enterprise-info-card {
    flex-direction: column;
    align-items: flex-start;
    gap: 20px;
  }
  
  .enterprise-basic-info {
    width: 100%;
  }
  
  .enterprise-stats {
    width: 100%;
    min-width: auto;
    grid-template-columns: repeat(2, 1fr);
  }
  
  .stats-row {
    flex-direction: column;
    gap: 12px;
  }
  
  .stat-item {
    width: 100%;
  }
  
  .search-controls {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }
  
  .search-controls input {
    width: 100%;
    border-radius: 8px;
  }
  
  .enhanced-inventory-section .search-btn {
    border-radius: 8px;
  }
}
</style>


