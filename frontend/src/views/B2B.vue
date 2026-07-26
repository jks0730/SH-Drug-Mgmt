<template>
  <div class="b2b-container">
    <PlatformHeader :active-nav="headerActiveNav" />

    <!-- 主内容区域 -->
    <div class="main-content">
      <div v-if="showCompliance" class="compliance-wrapper">
        <ComplianceReport embedded />
      </div>
      <template v-else>
        <!-- 标签切换（增加“查看供应信息”为第三个选项，点击只切换下方内容） -->
        <div class="tabs">
          <div
            v-for="tab in visibleTabs"
            :key="tab.key"
            class="tab-item"
            :class="{ active: activeTab === tab.key }"
            @click="setActiveTab(tab.key)"
          >
            {{ tab.label }}
          </div>
        </div>

        <div class="form-sections">
          <!-- 供给表单 -->
          <div v-if="activeTab==='supply'" class="card">
            <h3 class="card-title">发布药品供给信息</h3>
            <div style="padding:10px 0">
              <SupplyInfoManagement />
            </div>
          </div>

          <!-- 需求表单 -->
          <div v-else-if="activeTab==='demand'" class="card">
            <h3 class="card-title">发布药品需求信息</h3>
            <div class="sub-card">
              <h4 class="sub-title">需求基本信息</h4>
              <div class="form-grid">
                <div class="form-item">
                  <label>需求药品名称</label>
                  <input v-model="demandForm.drugName" placeholder="输入药品名称" />
                </div>
                <div class="form-item">
                  <label>需求数量</label>
                  <input v-model.number="demandForm.quantity" type="number" min="0" placeholder="输入数量" />
                </div>
                <div class="form-item">
                  <label>期望价格(元)</label>
                  <input v-model.number="demandForm.expectPrice" type="number" min="0" step="0.01" placeholder="输入期望价格" />
                </div>
                <div class="form-item">
                  <label>最晚交付日期</label>
                  <input v-model="demandForm.deadline" type="date" />
                </div>
              </div>
              <div class="form-actions">
                <button class="secondary-btn" @click="resetDemandForm">重置表单</button>
                <button class="primary-btn" @click="submitDemand">提交需求</button>
              </div>
            </div>
          </div>
          
          <!-- 查看供应信息（内联组件） -->
          <div v-else-if="activeTab==='list'" class="card">
            <h3 class="card-title">查看供应信息</h3>
            <div style="padding:10px 0">
              <SupplierList />
            </div>
          </div>

          <!-- 下单（内联组件） -->
          <div v-else-if="activeTab==='order'" class="card">
            <h3 class="card-title">下单</h3>
            <div style="padding:10px 0">
              <MockOrder :selectedSupplyId="route.query.supplyId" />
            </div>
          </div>
        </div>

        <!-- 已发布记录列表 -->
        <div class="records-section">
          <h3 class="section-title">最新发布记录</h3>
          <div v-loading="recordsLoading" class="records-container">
            <table class="records-table" v-if="realRecords.length > 0">
              <thead>
                <tr>
                  <th>类型</th>
                  <th>药品名称</th>
                  <th>数量/价格</th>
                  <th>状态</th>
                  <th>日期</th>
                  <th>操作方</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(record, index) in realRecords" :key="index">
                  <td>
                    <el-tag 
                      :type="record.type === 'supply' ? 'success' : record.type === 'order' ? 'primary' : 'info'"
                      size="small"
                    >
                      {{ record.typeName }}
                    </el-tag>
                  </td>
                  <td>{{ record.drugName }}</td>
                  <td>{{ record.quantityAndPrice }}</td>
                  <td>
                    <el-tag 
                      :type="getRecordStatusType(record.status)" 
                      size="small"
                    >
                      {{ record.statusText }}
                    </el-tag>
                  </td>
                  <td>{{ record.date }}</td>
                  <td>{{ record.operatorName }}</td>
                </tr>
              </tbody>
            </table>
            <el-empty 
              v-else-if="!recordsLoading"
              description="暂无记录" 
              :image-size="80"
            />
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { storeToRefs } from 'pinia'
// 引入 SupplierList 以支持路由跳转到组件视图
import PlatformHeader from '@/component/PlatformHeader.vue'
import SupplierList from '@/component/SupplierList.vue'
import SupplyInfoManagement from '@/component/SupplyInfoManagement.vue'
import MockOrder from '@/views/MockOrder.vue'
import ComplianceReport from '@/views/ComplianceReport.vue'
import { getCurrentUser } from '@/utils/authSession'
import { useSupplyStore } from '@/stores/supply'
import { ElMessage } from 'element-plus'

export default {
  name: 'B2BPlatform',
  components: { PlatformHeader, SupplierList, SupplyInfoManagement, MockOrder, ComplianceReport },
  setup() {
    const router = useRouter()
    const route = useRoute()
    const headerActiveNav = computed(() => (showCompliance.value ? 'compliance' : 'b2b'))
    const activeTab = ref('supply')
    const currentUser = ref(getCurrentUser())
    const showCompliance = ref(false)

    // ── 供应 Store（B2B 记录） ─────────────────────────────
    const supplyStore = useSupplyStore()
    const { b2bRecordsLoading: recordsLoading, b2bRecords: realRecords } = storeToRefs(supplyStore)

    // ── 角色计算 ──────────────────────────────────────────
    const isRegulator = computed(() => currentUser.value && currentUser.value.role === 'regulator')
    const userRole = computed(() => currentUser.value?.role || '')

  const canAccessSupply = computed(() => userRole.value !== 'pharmacy' && userRole.value !== 'regulator')
  const canAccessSupplyList = computed(() => userRole.value !== 'supplier')

  const tabMatrix = [
    { key: 'supply', label: '供给信息发布', guard: canAccessSupply },
    { key: 'list', label: '查看供应信息', guard: canAccessSupplyList },
    { key: 'order', label: '下单', guard: computed(() => true) }
  ]

  const visibleTabs = computed(() => tabMatrix.filter(tab => tab.guard.value))

  watch(visibleTabs, (tabs) => {
    if (!tabs.some(tab => tab.key === activeTab.value)) {
      activeTab.value = tabs[0]?.key || ''
    }
  }, { immediate: true })

    const currentDate = computed(() => {
      const now = new Date()
      return `${now.getFullYear()}年${now.getMonth()+1}月${now.getDate()}日`
    })

    const supplyForm = ref({
      drugId: '',
      manufacturer: '',
      drugName: '',
      spec: '',
      quantity: 0,
      prodDate: '',
      unitPrice: 0,
      expireDate: '',
      status: 'supplying'
    })

    const records = ref([])

    const totalPrice = computed(() => {
      const q = supplyForm.value.quantity || 0
      const p = supplyForm.value.unitPrice || 0
      return (q * p).toFixed(2)
    })

    const resetSupplyForm = () => {
      supplyForm.value = { drugId:'', manufacturer:'', drugName:'', spec:'', quantity:0, prodDate:'', unitPrice:0, expireDate:'', status:'supplying' }
    }

    const validateSupply = () => {
      return supplyForm.value.drugName && supplyForm.value.quantity > 0 && supplyForm.value.unitPrice > 0
    }

    const submitSupply = () => {
      if (!validateSupply()) {
        ElMessage.warning('请填写完整供给关键信息')
        return
      }
      records.value.unshift({
        kind: '供给',
        drugName: supplyForm.value.drugName,
        quantity: supplyForm.value.quantity,
        priceInfo: `${supplyForm.value.unitPrice} / ${totalPrice.value}`,
        status: supplyForm.value.status,
        date: currentDate.value
      })
      resetSupplyForm()
    }

    

    function setActiveTab(tab) {
      if (!visibleTabs.value.some(t => t.key === tab)) return
      activeTab.value = tab
    }

    const refreshUser = () => { currentUser.value = getCurrentUser() }

    const pageIsCompliance = (r) => r?.name === 'b2b' && r.query?.section === 'compliance'
    
    // 处理路由查询参数切换tab/合规内联展示
    watch(
      () => [route.query.tab, route.query.section],
      ([newTab, section]) => {
        if (newTab && visibleTabs.value.some(t => t.key === newTab)) {
          activeTab.value = newTab
        }
        if (section === 'compliance' && isRegulator.value) {
          showCompliance.value = true
        } else if (pageIsCompliance(route)) {
          showCompliance.value = true
        } else {
          showCompliance.value = false
        }
      },
      { immediate: true }
    )
    
    onMounted(() => {
      window.addEventListener('storage', refreshUser)
      loadRecentRecords()
    })
    onBeforeUnmount(() => { window.removeEventListener('storage', refreshUser) })

    // 获取最新记录数据（代理到供应 Store）
    const loadRecentRecords = () => {
      if (!currentUser.value || ['unauth', 'regulator'].includes(currentUser.value.role)) {
        realRecords.value = []
        return
      }
      supplyStore.fetchB2BRecords().catch(() => ElMessage.error('加载记录失败'))
    }

    const getRecordStatusType = (status) => {
      const statusTypeMap = {
        'ACTIVE': 'success',
        'PENDING': 'warning',
        'CONFIRMED': 'primary',
        'SHIPPED': 'info',
        'COMPLETED': 'success',
        'CANCELLED_BY_PHARMACY': 'danger',
        'CANCELLED_BY_SUPPLIER': 'danger',
        'EXPIRED_CANCELLED': 'danger'
      }
      return statusTypeMap[status] || 'info'
    }

  return { 
    headerActiveNav, activeTab, currentUser, visibleTabs, setActiveTab,
    currentDate, supplyForm, totalPrice, 
    resetSupplyForm, submitSupply, records,
    realRecords, recordsLoading, loadRecentRecords, getRecordStatusType,
    isRegulator,
    route, showCompliance
  }
  }
}
</script>

<style scoped>
* { margin:0; padding:0; box-sizing:border-box; }
.b2b-container { min-height:100vh; background:#f5f7fa; font-family:'Microsoft YaHei', Arial, sans-serif; display:flex; flex-direction:column; }
.header { background:#fff; box-shadow:0 2px 10px rgba(0,0,0,.1); padding:15px 0; }
.header-content { padding:0 20px; }
.platform-info { display:flex; justify-content:space-between; align-items:center; margin-bottom:15px; }
.platform-title { font-size:24px; font-weight:bold; color:#1a73e8; }
.current-date { color:#666; font-size:16px; }
.nav-section { display:flex; justify-content:space-between; align-items:center; border-top:1px solid #eee; padding-top:15px; }
.nav-menu { display:flex; gap:30px; }
.nav-item { font-size:16px; color:#333; cursor:pointer; padding:5px 0; transition:color .3s; }
.nav-item:hover { color:#1a73e8; }
.nav-item.active { color:#1a73e8; border-bottom:2px solid #1a73e8; }
.user-actions { display:flex; align-items:center; }
.user-info { display:flex; align-items:center; padding:6px 12px; border-radius:999px; background-color:#f0f5ff; color:#1a73e8; font-size:14px; font-weight:600; margin-right:10px; gap:8px; }
.user-name { white-space:nowrap; }
.user-role { padding:2px 10px; border-radius:999px; background-color:#fff; border:1px solid rgba(26,115,232,.2); font-size:12px; color:#1a73e8; }
.auth-btn { background-color: #fff; color: #1a73e8; border: 1px solid #1a73e8; padding: 8px 16px; border-radius: 4px; cursor: pointer; font-size: 14px; margin-right: 10px; }
.auth-btn:hover { background-color: rgba(26,115,232,0.06) }
.review-btn { background-color: #fff7e6; color: #b76c00; border: 1px solid #f3e5b8; padding: 6px 14px; border-radius: 4px; cursor: pointer; margin-right: 10px; font-size: 14px; }
.review-btn:hover { background-color: #ffeccc; }
.admin-btn { background-color: #f0f5ff; color: #1a73e8; border: 1px solid #d6e4ff; padding: 6px 14px; border-radius: 4px; cursor: pointer; margin-right: 10px; font-size: 14px; }
.admin-btn:hover { background-color: #e5edff; }
.change-btn { border: 1px solid #1a73e8; background: transparent; color: #1a73e8; padding: 6px 14px; border-radius: 4px; cursor: pointer; margin-right: 10px; }
.change-btn:hover { background-color: rgba(26,115,232,0.06); }
.login-btn { background:#1a73e8; color:#fff; border:none; padding:8px 20px; border-radius:4px; cursor:pointer; font-size:14px; }
.login-btn:hover { background:#0d62d9; }

.main-content { flex:1; padding:20px; }
.page-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:15px; }
.page-title { font-size:20px; font-weight:bold; color:#333; }
.page-date { font-size:14px; color:#666; }

.tabs-row { display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #e5e5e5; margin-bottom:20px; }
.tabs { display:flex; gap:40px; position:relative; z-index:20; /* debug: outline to visualize clickable area */ outline: none }
.tabs.debug-outline { outline: 3px dashed rgba(255,0,0,0.35) }
.tabs-actions { margin-left:20px }
.tab-item { padding:10px 0; cursor:pointer; font-size:14px; color:#555; position:relative; }
.tab-item.active { color:#1a73e8; font-weight:600; }
.tab-item.active::after { content:''; position:absolute; left:0; bottom:0; height:2px; width:100%; background:#1a73e8; }

.form-sections { margin-bottom:30px; }
.card { background:#fff; border-radius:8px; box-shadow:0 2px 10px rgba(0,0,0,.05); padding:20px; }
.card-title { font-size:16px; font-weight:bold; color:#333; margin-bottom:15px; }
.sub-card { border:1px solid #eef0f4; border-radius:6px; padding:15px 15px 10px; margin-bottom:20px; background:#fbfcfd; }
.sub-title { font-size:14px; font-weight:600; color:#1a1a1a; margin-bottom:12px; }
.form-grid { display:grid; grid-template-columns:repeat(2, 1fr); gap:16px 24px; }
.form-item { display:flex; flex-direction:column; }
.form-item label { font-size:12px; color:#555; margin-bottom:6px; }
.form-item input, .form-item select { height:36px; border:1px solid #d9d9d9; border-radius:4px; padding:0 10px; font-size:14px; outline:none; background:#fff; }
.form-item input:focus, .form-item select:focus { border-color:#1a73e8; box-shadow:0 0 0 2px rgba(26,115,232,.15); }
.form-actions { display:flex; justify-content:flex-end; gap:12px; margin-top:5px; }
.primary-btn { background:#1a73e8; color:#fff; border:none; padding:8px 18px; border-radius:4px; cursor:pointer; font-size:14px; }
.primary-btn:hover { background:#0d62d9; }
.secondary-btn { background:#fff; color:#333; border:1px solid #d9d9d9; padding:8px 18px; border-radius:4px; cursor:pointer; font-size:14px; }
.secondary-btn:hover { background:#f5f5f5; }

.records-section { background:#fff; border-radius:8px; box-shadow:0 2px 10px rgba(0,0,0,.05); padding:20px; }
.section-title { font-size:16px; font-weight:bold; color:#333; margin-bottom:15px; padding-bottom:10px; border-bottom:1px solid #eee; }
.records-container { min-height: 200px; }
.records-table { width:100%; border-collapse:collapse; font-size:14px; }
.records-table th, .records-table td { padding:10px 8px; border-bottom:1px solid #eee; text-align:left; }
.records-table th { background:#f8f9fa; font-weight:600; }
.records-table tbody tr:hover { background:#f5f7fa; }
.empty { text-align:center; color:#999; }

@media (max-width: 992px) {
  .form-grid { grid-template-columns:1fr; }
}
</style>
