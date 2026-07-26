<template>
  <div class="circulation-trace-container">
    <AppHeader :active-nav="activeNav" @navigate="navigateTo" />

    <!-- 主内容区域 -->
    <div class="main-content">
      <div class="content-wrapper">
        <!-- 监管用户：药品追溯查询 -->
        <div v-if="isRegulator" class="regulator-content">
          <div class="section trace-query">
            <h3 class="section-title">药品追溯查询</h3>
            <div class="trace-form">
              <div class="form-group">
                <label class="form-label">运单号 <span class="required">*</span></label>
                <div class="input-with-button">
                  <input
                    type="text"
                    class="form-input"
                    v-model="traceForm.tracking_number"
                    placeholder="请输入运单号"
                    :disabled="tracing"
                    @keyup.enter="handleTrace"
                  >
                  <button
                    class="query-btn"
                    @click="handleTrace"
                    :disabled="tracing || !traceForm.tracking_number.trim()"
                  >
                    {{ tracing ? '查询中...' : '查询' }}
                  </button>
                </div>
              </div>
            </div>

            <!-- 追溯结果 -->
            <div v-if="traceResult" class="trace-result">
              <div v-if="traceResult.drug" class="drug-info">
                <h5>药品信息</h5>
                <div class="info-grid">
                  <div><span class="label">通用名：</span>{{ traceResult.drug.generic_name }}</div>
                  <div><span class="label">运单号：</span>{{ traceResult.tracking_number }}</div>
                  <div v-if="traceResult.drug.manufacturer">
                    <span class="label">生产厂家：</span>{{ traceResult.drug.manufacturer }}
                  </div>
                </div>
              </div>

              <div class="trace-summary">
                <div class="summary-item">
                  <span class="summary-label">流通记录数：</span>
                  <span class="summary-value">{{ traceResult.summary.total_records }}</span>
                </div>
                <div class="summary-item">
                  <span class="summary-label">关联订单数：</span>
                  <span class="summary-value">{{ traceResult.summary.total_orders }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 时间轴视图 -->
          <div v-if="traceResult && traceResult.timeline && traceResult.timeline.length > 0" class="section timeline-section">
            <h3 class="section-title">时间轴视图</h3>
            <div class="timeline-container">
              <div class="timeline">
                <div
                  v-for="(item, index) in traceResult.timeline"
                  :key="item.id"
                  class="timeline-item"
                  :class="`status-${item.status.toLowerCase()}`"
                >
                  <div class="timeline-dot"></div>
                  <div class="timeline-content">
                    <div class="timeline-header">
                      <span class="timeline-status">{{ item.status_text }}</span>
                      <span class="timeline-time">{{ formatTime(item.timestamp) }}</span>
                    </div>

                    <!-- 位置信息显示 -->
                    <div v-if="item.latitude && item.longitude" class="timeline-gps">
                      📍 GPS坐标: {{ item.latitude.toFixed(6) }}, {{ item.longitude.toFixed(6) }}
                    </div>
                    <div v-if="item.location" class="timeline-location">
                      📍 位置描述: {{ item.location }}
                    </div>
                    <div v-if="!item.latitude && !item.longitude && !item.location" class="timeline-no-location">
                      📍 位置信息: 未记录
                    </div>

                    <div v-if="item.remarks" class="timeline-remarks">
                      💬 备注: {{ item.remarks }}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 流通记录详细表格 -->
          <div v-if="traceResult && traceResult.timeline && traceResult.timeline.length > 0" class="section records-table-section">
            <h3 class="section-title">流通记录详情</h3>
            <div class="records-table-container">
              <table class="records-table">
                <thead>
                  <tr>
                    <th>时间</th>
                    <th>状态</th>
                    <th>GPS坐标</th>
                    <th>位置描述</th>
                    <th>备注</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="(item, index) in traceResult.timeline"
                    :key="item.id"
                    :class="`status-row-${item.status.toLowerCase()}`"
                  >
                    <td class="time-cell">{{ formatTime(item.timestamp) }}</td>
                    <td class="status-cell">
                      <span :class="`status-badge status-${item.status.toLowerCase()}`">
                        {{ item.status_text }}
                      </span>
                    </td>
                    <td class="gps-cell">
                      <span v-if="item.latitude && item.longitude" class="gps-coords">
                        {{ item.latitude.toFixed(6) }}, {{ item.longitude.toFixed(6) }}
                      </span>
                      <span v-else class="no-gps">-</span>
                    </td>
                    <td class="location-cell">
                      <span v-if="item.location">{{ item.location }}</span>
                      <span v-else class="no-location">-</span>
                    </td>
                    <td class="remarks-cell">
                      <span v-if="item.remarks">{{ item.remarks }}</span>
                      <span v-else class="no-remarks">-</span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Sankey流向图 -->
          <div v-if="traceResult && traceResult.sankey" class="section sankey-section">
            <h3 class="section-title">流向图</h3>
            <div class="sankey-container">
              <div ref="sankeyChart" class="sankey-chart"></div>
            </div>
          </div>

          <!-- 全部订单列表（监管视角） -->
          <div class="section regulator-orders-section">
            <h3 class="section-title">全部订单列表（监管用户可见）</h3>
            <p class="section-subtitle">
              显示平台内所有订单的基础信息与物流信息，无需输入查询条件；可与上方运单号追溯功能配合使用。
            </p>

            <div v-if="regulatorOrdersLoading" class="regulator-orders-loading">
              正在加载订单数据...
            </div>

            <div v-else class="regulator-orders-table-wrapper">
              <table class="regulator-orders-table">
                <thead>
                  <tr>
                    <th>订单号</th>
                    <th>买方企业</th>
                    <th>卖方企业</th>
                    <th>状态</th>
                    <th>运单号</th>
                    <th>创建时间</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="!regulatorOrders.length">
                    <td colspan="6" class="empty-cell">暂无订单数据</td>
                  </tr>
                  <tr v-for="order in regulatorOrders" :key="order.id">
                    <td>{{ order.order_number }}</td>
                    <td>{{ order.buyer_tenant?.name || '-' }}</td>
                    <td>{{ order.supplier_tenant?.name || '-' }}</td>
                    <td>{{ order.status }}</td>
                    <td>{{ order.tracking_number || '-' }}</td>
                    <td>{{ formatTime(order.created_at) }}</td>
                  </tr>
                </tbody>
              </table>

              <Pagination
                v-model:current-page="regulatorPagination.page"
                v-model:page-size="regulatorPagination.per_page"
                :total="regulatorPagination.total"
                :page-sizes="[20, 50, 100]"
                @current-change="changeRegulatorOrdersPage"
                @size-change="changeRegulatorOrdersPageSize"
              />
            </div>
          </div>
        </div>

        <!-- 非监管用户：无权限提示 -->
        <div v-else class="unauthorized-content">
          <div class="section unauthorized-notice">
            <h3 class="section-title">访问受限</h3>
            <div class="notice-content">
              <div class="notice-icon">🔒</div>
              <div class="notice-text">
                <p>此功能仅对<strong>监管用户</strong>开放，用于药品追溯查询。</p>
                <p>请使用监管账户登录后访问。</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { useRouter } from 'vue-router'
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { storeToRefs } from 'pinia'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { getCurrentUser, isAuthenticated as checkAuth } from '@/utils/authSession'
import { useCirculationStore } from '@/stores/circulation'
import AppHeader from '@/component/AppHeader.vue'
import Pagination from '@/component/Pagination.vue'

export default {
  name: 'CirculationTrace',
  components: {
    AppHeader,
    Pagination
  },
  setup() {
    const router = useRouter()
    const activeNav = ref('circulation')
    const currentUser = ref(getCurrentUser())
    const isRegulator = computed(() => currentUser.value && currentUser.value.role === 'regulator')

    // 认证状态
    const isAuthenticated = computed(() => checkAuth())

    // ── 流通 Store ────────────────────────────────────────
    const circulationStore = useCirculationStore()
    const {
      traceForm, traceResult, tracing,
      regulatorOrders, regulatorOrdersLoading, regulatorPagination
    } = storeToRefs(circulationStore)

    // ── 图表 DOM ref ─────────────────────────────────────
    const sankeyChart = ref(null)
    let sankeyChartInstance = null

    // ── 格式化时间（本地工具函数） ────────────────────────
    const formatTime = (timestamp) => {
      if (!timestamp) return ''
      const date = new Date(timestamp)
      return date.toLocaleString('zh-CN', {
        year: 'numeric', month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit', second: '2-digit'
      })
    }

    // ── 追溯查询 ─────────────────────────────────────────
    const handleTrace = async () => {
      if (!traceForm.value.tracking_number.trim()) {
        ElMessage.warning('请输入运单号')
        return
      }
      if (!isAuthenticated.value) {
        ElMessage.warning('请先登录后再查询')
        router.push({ name: 'login', query: { redirect: '/circulation-trace' } })
        return
      }
      if (currentUser.value?.role !== 'regulator') {
        ElMessage.error('只有监管用户才能查询药品追溯')
        return
      }

      try {
        await circulationStore.executeTrace(traceForm.value.tracking_number.trim())
        ElMessage.success('查询成功')
        await nextTick()
        renderSankeyChart()
      } catch (error) {
        ElMessage.error(error.message || '查询失败，请稍后重试')
      }
    }

    // ── 监管订单总览 ─────────────────────────────────────
    const fetchRegulatorOrders = (page = 1) => {
      if (!isRegulator.value) return
      circulationStore.fetchRegulatorOrders(page).catch(err => ElMessage.error(err.message || '获取订单列表失败'))
    }

    const changeRegulatorOrdersPage = (page) => circulationStore.changeRegulatorPage(page)
    const changeRegulatorOrdersPageSize = (size) => circulationStore.changeRegulatorPageSize(size)

    // 渲染Sankey流向图
    const renderSankeyChart = () => {
      if (!traceResult.value || !traceResult.value.sankey) return
      if (!sankeyChart.value) return

      // 销毁旧图表
      if (sankeyChartInstance) {
        sankeyChartInstance.dispose()
      }

      const sankeyData = traceResult.value.sankey

      // 构建ECharts Sankey图数据
      const nodes = sankeyData.nodes.map((node, index) => ({
        name: node.name,
        itemStyle: {
          color: getNodeColor(node.category)
        }
      }))

      const links = sankeyData.links.map(link => ({
        source: nodes[link.source].name,
        target: nodes[link.target].name,
        value: link.value
      }))

      // 创建图表实例
      sankeyChartInstance = echarts.init(sankeyChart.value)

      const option = {
        title: {
          text: '药品流向图',
          left: 'center',
          textStyle: {
            fontSize: 16
          }
        },
        tooltip: {
          trigger: 'item',
          triggerOn: 'mousemove',
          formatter: (params) => {
            if (params.dataType === 'node') {
              return `${params.data.name}<br/>类别: ${params.data.category || '未知'}`
            } else if (params.dataType === 'edge') {
              return `${params.data.source} → ${params.data.target}<br/>流通次数: ${params.data.value}`
            }
            return ''
          }
        },
        series: [{
          type: 'sankey',
          data: nodes,
          links: links,
          emphasis: {
            focus: 'adjacency'
          },
          lineStyle: {
            color: 'gradient',
            curveness: 0.5
          },
          label: {
            fontSize: 12
          }
        }]
      }

      sankeyChartInstance.setOption(option)

      // 响应式调整
      const resizeHandler = () => {
        if (sankeyChartInstance) {
          sankeyChartInstance.resize()
        }
      }
      window.addEventListener('resize', resizeHandler)

      // 保存resize handler以便后续移除
      if (!window._sankeyResizeHandlers) {
        window._sankeyResizeHandlers = []
      }
      window._sankeyResizeHandlers.push(resizeHandler)
    }

    // 获取节点颜色
    const getNodeColor = (category) => {
      const colorMap = {
        'manufacturer': '#5470c6',
        'shipped': '#91cc75',
        'in_transit': '#fac858',
        'delivered': '#ee6666'
      }
      return colorMap[category] || '#73c0de'
    }

    // 监听追溯结果变化，自动渲染图表
    watch(() => traceResult.value, () => {
      if (traceResult.value && traceResult.value.sankey) {
        nextTick(() => {
          renderSankeyChart()
        })
      }
    })

    const refreshUser = () => { currentUser.value = getCurrentUser() }

    const navigateTo = (page) => {
      // 保持 activeNav 的可控性：对于特定页面我们希望使用统一的高亮键
      if (page === 'logistics-orders') {
        activeNav.value = 'orders'
      } else {
        activeNav.value = page
      }

      switch(page) {
        case 'home':
          router.push('/')
          break
        case 'inventory':
          router.push('/inventory')
          break
        case 'nearby':
          if (!currentUser.value) {
            router.push({ name: 'login', query: { redirect: '/nearby-suppliers' } })
            break
          }
          if (currentUser.value.role === 'unauth') {
            router.push({ name: 'unauth', query: { active: 'nearby' } })
            break
          }
          router.push('/nearby-suppliers')
          break
        case 'b2b':
          router.push('/b2b')
          break
        case 'circulation':
          router.push('/circulation')
          break
        case 'circulation-trace':
          router.push('/circulation-trace')
          break
        case 'circulation-report':
          router.push('/circulation-report')
          break
        case 'analysis':
          router.push('/analysis')
          break
        case 'service':
          router.push('/service')
          break
        case 'logistics-orders':
          if (!currentUser.value) {
            router.push({ name: 'login', query: { redirect: '/logistics-orders' } })
            break
          }
          if (currentUser.value.role === 'unauth') {
            router.push({ name: 'unauth', query: { active: 'orders' } })
            break
          }
          router.push('/logistics-orders')
          break
        case 'compliance':
          if (!currentUser.value) {
            router.push({ name: 'login', query: { redirect: '/compliance-report' } })
            break
          }
          if (currentUser.value.role !== 'regulator') {
            router.push('/')
            break
          }
          router.push({ name: 'compliance-report' })
          break
        default:
          router.push('/')
      }
    }

    onMounted(() => {
      window.addEventListener('storage', refreshUser)

      // 监管用户进入页面时，自动拉取订单总览
      if (isRegulator.value) {
        fetchRegulatorOrders(1)
      }
    })

    onBeforeUnmount(() => {
      window.removeEventListener('storage', refreshUser)
      // 销毁图表实例
      if (sankeyChartInstance) {
        sankeyChartInstance.dispose()
        sankeyChartInstance = null
      }
      // 清理 resize handlers
      if (window._sankeyResizeHandlers) {
        window._sankeyResizeHandlers.forEach(handler => {
          window.removeEventListener('resize', handler)
        })
        window._sankeyResizeHandlers = []
      }
    })

    return {
      navigateTo,
      activeNav,
      traceForm,
      traceResult,
      tracing,
      sankeyChart,
      isAuthenticated,
      handleTrace,
      fetchRegulatorOrders,
      regulatorOrders,
      regulatorOrdersLoading,
      regulatorPagination,
      changeRegulatorOrdersPage,
      changeRegulatorOrdersPageSize,
      formatTime,
      currentUser,
      isRegulator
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

.circulation-trace-container {
  min-height: 100vh;
  background-color: #f5f7fa;
  font-family: "Microsoft YaHei", Arial, sans-serif;
  display: flex;
  flex-direction: column;
}

/* 主内容区域样式 */
.main-content {
  flex: 1;
  width: 100%;
  max-width: 100%;
  margin: 0;
  padding: 20px;
}

.content-wrapper {
  width: 100%;
  height: 100%;
}

/* 监管用户内容布局 */
.regulator-content {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* 无权限用户内容 */
.unauthorized-content .unauthorized-notice {
  text-align: center;
  padding: 60px 20px;
}

.unauthorized-content .notice-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
  max-width: 500px;
  margin: 0 auto;
}

.unauthorized-content .notice-icon {
  font-size: 48px;
  opacity: 0.6;
}

.unauthorized-content .notice-text {
  color: #666;
  line-height: 1.6;
}

/* 通用区块样式 */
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

/* 表单样式 */
.form-group {
  margin-bottom: 16px;
}

.form-label {
  display: block;
  margin-bottom: 6px;
  font-weight: 600;
  color: #333;
}

.required {
  color: #d93025;
}

.form-input, .form-select, .form-textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 14px;
  transition: border-color 0.2s;
}

.form-input:focus, .form-select:focus, .form-textarea:focus {
  outline: none;
  border-color: #1a73e8;
  box-shadow: 0 0 0 2px rgba(26, 115, 232, 0.1);
}

.input-with-button {
  display: flex;
  gap: 8px;
}

.input-with-button .form-input {
  flex: 1;
}

.query-btn {
  background: linear-gradient(135deg, #2196f3 0%, #1976d2 100%);
  color: white;
  border: none;
  padding: 10px 16px;
  border-radius: 4px;
  cursor: pointer;
  font-weight: 500;
  transition: all 0.2s ease;
}

.query-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(33, 150, 243, 0.3);
}

.query-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* 追溯结果样式 */
.trace-result {
  margin-top: 20px;
  padding: 16px;
  background-color: #f8f9fa;
  border-radius: 4px;
}

.drug-info h5 {
  margin-bottom: 12px;
  color: #333;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 8px;
  margin-bottom: 16px;
}

.info-grid div {
  font-size: 14px;
}

.info-grid .label {
  font-weight: 600;
  color: #666;
}

.trace-summary {
  display: flex;
  gap: 24px;
  margin-top: 12px;
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.summary-label {
  font-size: 12px;
  color: #666;
}

.summary-value {
  font-size: 18px;
  font-weight: 600;
  color: #1a73e8;
}

/* 时间轴样式 */
.timeline-container {
  padding: 20px;
}

.timeline {
  position: relative;
  padding-left: 30px;
}

.timeline::before {
  content: '';
  position: absolute;
  left: 15px;
  top: 0;
  bottom: 0;
  width: 2px;
  background-color: #e0e0e0;
}

.timeline-item {
  position: relative;
  margin-bottom: 24px;
}

.timeline-dot {
  position: absolute;
  left: -22px;
  top: 0;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background-color: #1a73e8;
  border: 2px solid #fff;
  box-shadow: 0 0 0 3px #1a73e8;
}

.timeline-content {
  background-color: #fff;
  padding: 16px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.timeline-status {
  font-weight: 600;
  color: #333;
}

.timeline-time {
  color: #666;
  font-size: 13px;
}

.timeline-location {
  color: #666;
  font-size: 14px;
  margin-top: 5px;
}

.timeline-gps {
  color: #1976d2;
  font-size: 13px;
  margin-top: 5px;
  font-family: 'Courier New', monospace;
}

.timeline-no-location {
  color: #999;
  font-size: 13px;
  margin-top: 5px;
  font-style: italic;
}

.timeline-remarks {
  color: #888;
  font-size: 13px;
  margin-top: 5px;
  font-style: italic;
}

/* 流通记录表格样式 */
.records-table-section {
  margin-top: 24px;
}

.records-table-container {
  overflow-x: auto;
  border-radius: 8px;
  border: 1px solid #e0e0e0;
}

.records-table {
  width: 100%;
  border-collapse: collapse;
  background-color: #fff;
  font-size: 14px;
}

.records-table th {
  background-color: #f5f7fa;
  color: #333;
  font-weight: 600;
  padding: 12px;
  text-align: left;
  border-bottom: 2px solid #e0e0e0;
  white-space: nowrap;
}

.records-table td {
  padding: 12px;
  border-bottom: 1px solid #f0f0f0;
  vertical-align: top;
}

.records-table tbody tr:hover {
  background-color: #f9f9f9;
}

.records-table tbody tr:last-child td {
  border-bottom: none;
}

/* 状态行样式 */
.status-row-shipped {
  border-left: 4px solid #91cc75;
}

.status-row-in_transit {
  border-left: 4px solid #fac858;
}

.status-row-delivered {
  border-left: 4px solid #ee6666;
}

/* 单元格样式 */
.time-cell {
  min-width: 160px;
  font-family: 'Courier New', monospace;
}

.status-cell {
  min-width: 100px;
}

.status-badge {
  padding: 4px 8px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
}

.status-badge.status-shipped {
  background-color: #f0f9ff;
  color: #0369a1;
  border: 1px solid #bae6fd;
}

.status-badge.status-in_transit {
  background-color: #fefce8;
  color: #a16207;
  border: 1px solid #fde047;
}

.status-badge.status-delivered {
  background-color: #f0fdf4;
  color: #166534;
  border: 1px solid #bbf7d0;
}

.gps-cell {
  min-width: 180px;
  font-family: 'Courier New', monospace;
}

.gps-coords {
  color: #1976d2;
  font-size: 13px;
}

.location-cell {
  min-width: 150px;
  max-width: 200px;
  word-wrap: break-word;
}

.remarks-cell {
  max-width: 200px;
  word-wrap: break-word;
}

.no-gps, .no-location, .no-remarks {
  color: #ccc;
  font-style: italic;
}

/* Sankey图样式 */
.sankey-container {
  padding: 20px;
}

.sankey-chart {
  width: 100%;
  height: 500px;
  min-height: 400px;
}

/* 监管用户订单总览表 */
.regulator-orders-section {
  margin-top: 24px;
}

.section-subtitle {
  font-size: 13px;
  color: #666;
  margin-bottom: 10px;
}

.regulator-orders-loading {
  padding: 16px;
  color: #666;
  font-size: 14px;
}

.regulator-orders-table-wrapper {
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  overflow: hidden;
  background-color: #fff;
}

.regulator-orders-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.regulator-orders-table th {
  background-color: #f5f7fa;
  padding: 10px 12px;
  text-align: left;
  border-bottom: 1px solid #e0e0e0;
  white-space: nowrap;
}

.regulator-orders-table td {
  padding: 10px 12px;
  border-bottom: 1px solid #f0f0f0;
  vertical-align: middle;
}

.regulator-orders-table tbody tr:hover {
  background-color: #fafafa;
}

.regulator-orders-table .empty-cell {
  text-align: center;
  color: #999;
  font-style: italic;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .main-content {
    padding: 10px;
  }
}
</style>
