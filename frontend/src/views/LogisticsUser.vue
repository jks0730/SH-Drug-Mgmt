<template>
  <RoleDashboardLayout
    v-model:active-key="activeTab"
    :header-tags="['物流管理员']"
    menu-title="物流控制台"
    eyebrow="物流用户"
    title="物流履约仪表盘"
    subtitle="集中处理物流订单、在途监控、冷链设备和路线规划。"
    :menu-items="menuItems"
    :quick-actions="quickActions"
    :profile="profile"
    @profile-action="editProfile"
  >
    <div v-if="activeTab === 'orders'" class="tab-content">
      <LogisticsOrderManagement />
    </div>

    <div v-else class="tab-content">
      <section class="cards-row">
        <el-card class="panel">
          <div class="panel-head">
            <span>智能调度中心</span>
            <el-button size="small" type="primary">新建任务</el-button>
          </div>
          <div class="kpis">
            <div class="kpi">
              <div class="kpi-title">待分配任务</div>
              <div class="kpi-value">3</div>
            </div>
            <div class="kpi">
              <div class="kpi-title">运输中任务</div>
              <div class="kpi-value">12</div>
            </div>
            <div class="kpi">
              <div class="kpi-title">准时率</div>
              <div class="kpi-value">98%</div>
            </div>
          </div>
          <div class="table-mini logistics-table">
            <div class="table-row table-head">
              <span>任务编号</span><span>状态</span><span>车辆</span><span>司机</span><span>操作</span>
            </div>
            <div class="table-row">
              <span>YD-2025-1001</span><span><em class="dot dot-info"></em>在途</span><span>沪A·12345</span><span>刘强</span><a href="#">轨迹</a>
            </div>
            <div class="table-row">
              <span>YD-2025-0996</span><span><em class="dot dot-success"></em>已送达</span><span>沪B·53210</span><span>王凯</span><a href="#">详情</a>
            </div>
            <div class="table-row">
              <span>YD-2025-0992</span><span><em class="dot dot-warn"></em>异常</span><span>沪C·98761</span><span>赵云</span><a href="#">处理</a>
            </div>
          </div>
        </el-card>

        <el-card class="panel">
          <div class="panel-head">
            <span>运力与统计</span>
            <div class="panel-actions">
              <el-button size="small" plain>导出</el-button>
              <el-button size="small" type="primary">同步</el-button>
            </div>
          </div>
          <div class="stats-tiles">
            <div class="tile"><div class="num">68</div><div class="label">车辆总数</div></div>
            <div class="tile"><div class="num">24</div><div class="label">在途车辆</div></div>
            <div class="tile"><div class="num">18</div><div class="label">冷链车</div></div>
            <div class="tile"><div class="num">9</div><div class="label">异常告警</div></div>
          </div>
        </el-card>
      </section>

      <section class="cards-row">
        <el-card class="panel full">
          <div class="panel-head">
            <span>货物与温控</span>
            <el-input class="search" placeholder="输入运单号/车牌号" size="small" clearable />
            <el-button size="small" type="primary">查询</el-button>
          </div>
          <div class="grid2">
            <div class="list">
              <div class="list-item">
                <div>
                  <div class="item-title">运单号 #YW202510016</div>
                  <div class="item-desc">温度恢复正常，冷机已重启</div>
                </div>
                <div class="item-date">2025-10-26</div>
              </div>
              <div class="list-item">
                <div>
                  <div class="item-title">运单号 #YW202510028</div>
                  <div class="item-desc">预计晚到 15 分钟，原因：道路拥堵</div>
                </div>
                <div class="item-date">2025-10-24</div>
              </div>
              <div class="list-item">
                <div>
                  <div class="item-title">车辆巡检 #CAR202509782</div>
                  <div class="item-desc">冷链车 A 类保养完成</div>
                </div>
                <div class="item-date">2025-10-23</div>
              </div>
              <div class="list-item">
                <div>
                  <div class="item-title">运单号 #YW202501056</div>
                  <div class="item-desc">到达签收，温控全程合规</div>
                </div>
                <div class="item-date">2025-10-22</div>
              </div>
            </div>
            <div class="chart">
              <div ref="donutRef" class="chart-box"></div>
            </div>
          </div>
        </el-card>
      </section>
    </div>
  </RoleDashboardLayout>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import RoleDashboardLayout from '../component/RoleDashboardLayout.vue'
import LogisticsOrderManagement from './LogisticsOrderManagement.vue'
import { getCurrentUser } from '@/utils/authSession'
import { getDashboardMenus } from '@/utils/navigationPermissions'

const menuItems = getDashboardMenus('logistics')
const activeTab = ref(menuItems[0]?.key || 'orders')
const chart = ref(null)
const donutRef = ref(null)
const currentUser = ref(getCurrentUser() || {})

const quickActions = [
  { key: 'orders', label: '物流订单', caption: '查看待运输订单' },
  { key: 'tracking', label: '在途监控', caption: '跟踪车辆与温控' },
  { key: 'equipment', label: '冷链设备', caption: '查看设备状态' },
  { label: '智能调度', caption: '进入路线规划', to: { name: 'service' } }
]

const profile = computed(() => ({
  name: currentUser.value.displayName || currentUser.value.username || currentUser.value.name || '物流用户',
  role: currentUser.value.company_name || currentUser.value.tenant_name || '物流公司',
  avatar: currentUser.value.avatar,
  status: '在线',
  actionLabel: '编辑信息',
  rows: [
    { label: '用户ID', value: currentUser.value.id },
    { label: '联系电话', value: currentUser.value.phone },
    { label: '所属公司', value: currentUser.value.company_name || currentUser.value.tenant_name },
    { label: '注册时间', value: formatDate(currentUser.value.created_at) }
  ]
}))

const initChart = () => {
  const el = donutRef.value
  if (!el) return
  if (!chart.value) {
    chart.value = echarts.init(el)
  }
  chart.value.setOption({
    tooltip: { trigger: 'item' },
    legend: { top: 'bottom' },
    series: [
      {
        name: '运力分布',
        type: 'pie',
        radius: ['45%', '70%'],
        itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
        label: { show: false },
        labelLine: { show: false },
        data: [
          { value: 26, name: '在途' },
          { value: 18, name: '空闲' },
          { value: 12, name: '冷链维护' },
          { value: 9, name: '异常处理' },
          { value: 3, name: '其他' }
        ]
      }
    ]
  })
}

const resize = () => {
  chart.value && chart.value.resize()
}

const editProfile = () => {
  ElMessage.info('编辑信息功能待实现')
}

function formatDate(dateString) {
  if (!dateString) return ''
  return new Date(dateString).toLocaleDateString('zh-CN')
}

watch(activeTab, async (value) => {
  if (value === 'orders') return
  await nextTick()
  initChart()
})

window.addEventListener('resize', resize)

onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  if (chart.value) {
    chart.value.dispose()
    chart.value = null
  }
})
</script>

<style scoped>
.tab-content {
  min-height: 100%;
}

.search {
  max-width: 220px;
}

.logistics-table :deep(.table-row) {
  grid-template-columns: 1.2fr 1fr 1fr 1fr .8fr;
}
</style>
