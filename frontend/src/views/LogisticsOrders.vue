<template>
  <div class="orders-container">
    <AppHeader :active-nav="activeNav" @navigate="navigateTo" />

    <!-- 主内容区域 -->
    <div class="main-content">
      <div class="content-wrapper">
        <div class="section">
          <div class="page-header">
            <h2 class="page-title">物流订单列表</h2>
            <div class="page-date">当前时间：{{ currentTimestamp }}</div>
          </div>

          <!-- 权限提示 -->
          <div v-if="!isAuthenticated" class="permission-notice warning">
            <div class="notice-icon">⚠️</div>
            <div class="notice-text">请先登录后查看物流订单</div>
          </div>
          <div v-else-if="!isLogistics" class="permission-notice warning">
            <div class="notice-icon">⚠️</div>
            <div class="notice-text">当前角色无权查看物流订单，仅物流公司用户可访问该页面</div>
          </div>

          <div v-else>
            <div class="filters">
              <div class="form-row">
                <div class="form-group">
                  <label class="form-label">订单号</label>
                  <input type="text" class="form-input" v-model="filters.order_no" placeholder="按订单号搜索" @keyup.enter="fetchOrders" />
                </div>
                <div class="form-group">
                  <label class="form-label">运单号</label>
                  <input type="text" class="form-input" v-model="filters.tracking_number" placeholder="按运单号搜索" @keyup.enter="fetchOrders" />
                </div>
              </div>
              <div class="form-row">
                <div class="form-group">
                  <label class="form-label">状态</label>
                  <select class="form-select" v-model="filters.status">
                    <option value="">全部</option>
                    <option value="SHIPPED">已发货</option>
                    <option value="IN_TRANSIT">运输中</option>
                    <option value="DELIVERED">已送达</option>
                  </select>
                </div>
                <div class="form-group">
                  <label class="form-label">更新时间起</label>
                  <input type="date" class="form-input" v-model="filters.start_date" />
                </div>
                <div class="form-group">
                  <label class="form-label">更新时间止</label>
                  <input type="date" class="form-input" v-model="filters.end_date" />
                </div>
                <div class="form-group" style="align-self: end;">
                  <button class="query-btn" :disabled="loading" @click="fetchOrders">{{ loading ? '查询中...' : '查询' }}</button>
                </div>
              </div>
            </div>

            <!-- 列表 -->
            <div class="table-wrapper">
              <table class="orders-table">
                <thead>
                  <tr>
                    <th>订单号</th>
                    <th>运单号</th>
                    <th>药品批号</th>
                    <th>状态</th>
                    <th>收货地址</th>
                    <th>更新时间</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="orders.length === 0">
                    <td colspan="6" class="empty">暂无数据</td>
                  </tr>
                  <tr v-for="item in orders" :key="item.id">
                    <td>{{ item.order_no }}</td>
                    <td>{{ item.tracking_number || '-' }}</td>
                    <td>{{ item.batch_number || '-' }}</td>
                    <td>
                      <span class="status-badge" :class="'status-' + (item.status || '').toLowerCase()">{{ statusText(item.status) }}</span>
                    </td>
                    <td>{{ item.address || '-' }}</td>
                    <td>{{ formatTime(item.updated_at) }}</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <!-- 分页（简单占位） -->
            <div class="action-buttons">
              <button class="reset-btn" :disabled="loading" @click="resetFilters">重置</button>
              <button class="submit-btn" :disabled="loading" @click="fetchOrders">刷新</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
  </template>

<script>
import { useRouter } from 'vue-router'
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import AppHeader from '@/component/AppHeader.vue'
import { logisticsApi } from '@/api/logistics'
import { getCurrentUser, isAuthenticated as checkAuth } from '@/utils/authSession'

export default {
  name: 'LogisticsOrders',
  components: {
    AppHeader
  },
  setup() {
    const router = useRouter()
    const activeNav = ref('orders')
    const currentUser = ref(getCurrentUser())
    const isLogistics = computed(() => currentUser.value && currentUser.value.role === 'logistics')
    const loading = ref(false)

    const currentTimestamp = ref('')
    const updateTimestamp = () => {
      const now = new Date()
      currentTimestamp.value = now.toLocaleString('zh-CN', {
        year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit'
      })
    }

    const isAuthenticated = computed(() => checkAuth())

    const orders = ref([])
    const filters = ref({ order_no: '', tracking_number: '', status: '', start_date: '', end_date: '' })

    const fetchOrders = async () => {
      if (!isAuthenticated.value) {
        ElMessage.warning('请先登录后再查询')
        router.push({ name: 'login', query: { redirect: '/logistics-orders' } })
        return
      }
      if (!isLogistics.value) {
        ElMessage.error('只有物流用户才能查看物流订单')
        return
      }
      
      loading.value = true
      try {
        // 准备查询参数
        const params = {}
        
        if (filters.value.order_no) {
          params.order_no = filters.value.order_no
        }
        if (filters.value.tracking_number) {
          params.tracking_number = filters.value.tracking_number
        }
        if (filters.value.status) {
          params.status = filters.value.status
        }
        if (filters.value.start_date) {
          const d = new Date(filters.value.start_date)
          d.setHours(0, 0, 0, 0)
          params.start_date = d.toISOString()
        }
        if (filters.value.end_date) {
          const d = new Date(filters.value.end_date)
          d.setHours(23, 59, 59, 999)
          params.end_date = d.toISOString()
        }
        
        // 调用后端API
        const response = await logisticsApi.getOrders(params)
        
        // 处理响应数据
        if (response.data.success) {
          orders.value = Array.isArray(response.data.data) ? response.data.data : []
          
          if (orders.value.length === 0) {
            ElMessage.info('暂无符合条件的订单')
          }
        } else {
          ElMessage.error(response.data.message || '获取订单列表失败')
          orders.value = []
        }
      } catch (error) {
        // 根据错误类型显示不同的提示
        if (error.response) {
          // 服务器返回了错误响应
          const status = error.response.status
          const message = error.response.data?.message || error.response.data?.msg
          
          if (status === 401) {
            ElMessage.error('登录已过期，请重新登录')
            router.push({ name: 'login', query: { redirect: '/logistics-orders' } })
          } else if (status === 403) {
            ElMessage.error(message || '权限不足，无法访问物流订单')
          } else if (status === 500) {
            ElMessage.error('服务器错误，请稍后重试')
          } else {
            ElMessage.error(message || '获取订单列表失败')
          }
        } else if (error.request) {
          // 请求已发出但没有收到响应
          ElMessage.error('网络连接失败，请检查网络设置')
        } else {
          // 其他错误
          ElMessage.error('请求失败: ' + (error.message || '未知错误'))
        }
        
        orders.value = []
      } finally {
        loading.value = false
      }
    }

    const resetFilters = () => {
      filters.value = { order_no: '', tracking_number: '', status: '', start_date: '', end_date: '' }
      fetchOrders()
    }

    const formatTime = (timestamp) => {
      if (!timestamp) return '-'
      const date = new Date(timestamp)
      return date.toLocaleString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' })
    }

    const statusText = (s) => {
      const map = { SHIPPED: '已发货', IN_TRANSIT: '运输中', DELIVERED: '已送达' }
      return map[s] || s || '-'
    }

    const refreshUser = () => { currentUser.value = getCurrentUser() }

    const navigateTo = (page) => {
      activeNav.value = page
      switch(page) {
        case 'home': router.push('/'); break
        case 'inventory': router.push('/inventory'); break
        case 'nearby':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/nearby-suppliers' } }); break }
          if (currentUser.value.role === 'unauth') { router.push({ name: 'unauth', query: { active: 'nearby' } }); break }
          router.push('/nearby-suppliers'); break
        case 'b2b': router.push('/b2b'); break
        case 'circulation': router.push('/circulation'); break
        case 'analysis': router.push('/analysis'); break
        case 'service': router.push('/service'); break
        case 'compliance':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/compliance-report' } }); break }
          if (currentUser.value.role !== 'regulator') { router.push('/'); break }
          router.push({ name: 'compliance-report' }); break
        case 'logistics-orders': router.push('/logistics-orders'); break
        default: router.push('/')
      }
    }

    onMounted(() => {
      updateTimestamp()
      window.addEventListener('storage', refreshUser)
      fetchOrders()
      // 每秒更新时间
      const timer = setInterval(updateTimestamp, 1000)
      // 保存到实例以便清理（用闭包变量即可）
      // 这里简单保留，unmount时不需要访问timer变量
    })
    onBeforeUnmount(() => {
      window.removeEventListener('storage', refreshUser)
    })

    return {
      activeNav,
      currentTimestamp,
      currentUser,
      isLogistics,
      isAuthenticated,
      orders,
      filters,
      loading,
      fetchOrders,
      resetFilters,
      statusText,
      formatTime,
      navigateTo,
    }
  }
}
</script>

<style scoped>
* { margin: 0; padding: 0; box-sizing: border-box; }
.orders-container { min-height: 100vh; background-color: #f5f7fa; font-family: "Microsoft YaHei", Arial, sans-serif; display: flex; flex-direction: column; }
.main-content { flex: 1; width: 100%; max-width: 100%; margin: 0; padding: 20px; }
.content-wrapper { display: grid; grid-template-columns: 1fr; gap: 20px; height: 100%; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.page-title { font-size: 24px; font-weight: bold; color: #333; }
.page-date { color: #666; font-size: 16px; }
.section { background-color: #fff; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); padding: 20px; margin-bottom: 0; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
.form-group { margin-bottom: 15px; }
.form-label { display: block; font-size: 14px; color: #666; margin-bottom: 5px; }
.form-input, .form-select { width: 100%; padding: 8px 12px; border: 1px solid #ddd; border-radius: 4px; outline: none; font-size: 14px; }
.form-input:focus, .form-select:focus { border-color: #1a73e8; }
.query-btn { background-color: #1a73e8; color: #fff; border: none; padding: 10px 20px; border-radius: 4px; cursor: pointer; transition: background-color 0.3s; }
.query-btn:hover { background-color: #0d62d9; }
.table-wrapper { overflow-x: auto; }
.orders-table { width: 100%; border-collapse: collapse; }
.orders-table th, .orders-table td { padding: 10px; border-bottom: 1px solid #eee; text-align: left; font-size: 14px; }
.orders-table th { background: #f8f9fa; color: #333; }
.orders-table .empty { text-align: center; color: #888; }
.status-badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 12px; color: #fff; }
.status-shipped { background-color: #91cc75; }
.status-in_transit { background-color: #fac858; color: #333; }
.status-delivered { background-color: #ee6666; }
.action-buttons { display: flex; justify-content: flex-end; gap: 15px; padding: 20px 0; }
.reset-btn { background-color: #f8f9fa; border: 1px solid #dee2e6; color: #495057; padding: 10px 25px; border-radius: 4px; cursor: pointer; }
.reset-btn:hover { background-color: #e9ecef; }
.submit-btn { background-color: #1a73e8; color: white; border: none; padding: 10px 25px; border-radius: 4px; cursor: pointer; }
.submit-btn:hover { background-color: #0d62d9; }

@media (max-width: 992px) { .form-row { grid-template-columns: 1fr; } }
</style>
