<template>
  <div class="smart-dispatch-container">
    <PlatformHeader active-nav="service" />

    <!-- main: left controls, right map -->
    <div class="main-content">
      <!-- 消息提示 -->
      <div v-if="successMessage" class="message success-message">
        {{ successMessage }}
      </div>
      <div v-if="errorMessage" class="message error-message">
        {{ errorMessage }}
      </div>

      <div class="panel-grid">
        <aside class="control-panel">
          <h3>配送路径规划</h3>

          <div class="form-row autocomplete-wrapper">
            <label>起点（仓库坐标或地址）</label>
            <input 
              v-model="start.input" 
              @input="onStartInputChange"
              @focus="onStartInputFocus"
              @blur="onStartInputBlur"
              placeholder="经度,纬度 或 地址文本" 
              autocomplete="off"
            />
            <div v-if="startSuggestions.length > 0 && showStartSuggestions" class="suggestions-dropdown">
              <div 
                v-for="(suggestion, index) in startSuggestions" 
                :key="index"
                class="suggestion-item"
                @mousedown.prevent="selectStartSuggestion(suggestion)"
              >
                <div class="suggestion-name">{{ suggestion.name }}</div>
                <div class="suggestion-address">{{ suggestion.district }} {{ suggestion.address }}</div>
                <div class="suggestion-meta">城市: {{ suggestion.city || '-' }} &nbsp; adcode: {{ suggestion.adcode || '-' }}</div>
                <div class="suggestion-coords" v-if="suggestion.location">坐标: {{ suggestion.location.longitude }}, {{ suggestion.location.latitude }}</div>
              </div>
            </div>
            <small class="muted">支持经纬度（如 121.48,31.23）或地址</small>
            <div v-if="start.coords" class="start-coords-info">
              <span>当前起点坐标：</span>
              <span style="color:#1a73e8;font-weight:500;">{{ start.coords[0] }}, {{ start.coords[1] }}</span>
            </div>
          </div>

          <div class="form-row destinations">
            <div class="section-head">
              <label>目的地（配送点）</label>
              <span class="section-tip">支持多目的地与时间窗口，拖动排序可后续扩展</span>
            </div>
            <div v-for="(d, i) in destinations" :key="d.id" class="dest-card">
              <div class="dest-card-head">
                <strong>目的地 {{ i + 1 }}</strong>
                <button class="small danger" @click="removeDestination(i)" :disabled="destinations.length === 1">删除</button>
              </div>
              <div class="dest-grid">
                <input v-model="d.name" placeholder="名称（如 药店 A）" />
                <input v-model="d.input" placeholder="经度,纬度 或 地址" />
                <input v-model="d.timeWindowStart" type="datetime-local" placeholder="开始时间窗口" />
                <input v-model="d.timeWindowEnd" type="datetime-local" placeholder="结束时间窗口" />
              </div>
              <textarea v-model="d.note" class="dest-note" rows="2" placeholder="备注（可选，如收货联系人、楼层、门禁要求）"></textarea>
            </div>
            <button @click="addDestination" class="add-btn">+ 添加目的地</button>
          </div>

          <div class="form-row">
            <label>距离计算方式</label>
            <div class="distance-options">
              <label class="radio-option">
                <input type="radio" v-model="useApiDistance" :value="false" />
                <span>直线距离（快速）</span>
              </label>
              <label class="radio-option">
                <input type="radio" v-model="useApiDistance" :value="true" />
                <span>驾车距离（精确）</span>
              </label>
            </div>
            <small class="muted">驾车距离计算更准确但速度较慢</small>
          </div>

          <div class="form-row actions">
            <button class="primary" @click="geocodeAllAndOptimize" :disabled="computing">
              {{ computing ? '计算中...' : '计算最优配送顺序' }}
            </button>
            <button @click="clearRoute" :disabled="computing">清除地图</button>
          </div>

          <div class="form-row output">
            <div class="section-head">
              <label>配送结果</label>
              <span class="section-tip">展示排序结果、时间窗口和路线摘要</span>
            </div>
            <div class="result-summary" v-if="routeResult">
              <div class="summary-item">
                <span class="summary-label">总距离</span>
                <strong>{{ routeResult.total_distance_text }}</strong>
              </div>
              <div class="summary-item">
                <span class="summary-label">配送点</span>
                <strong>{{ routeResult.stop_count }} 个</strong>
              </div>
              <div class="summary-item">
                <span class="summary-label">路线类型</span>
                <strong :style="{ color: useApiDistance ? '#4caf50' : '#1a73e8' }">{{ useApiDistance ? '驾车路线' : '直线距离' }}</strong>
              </div>
              <div class="summary-item">
                <span class="summary-label">时间窗口</span>
                <strong>{{ routeResult.time_window_count }} 个</strong>
              </div>
            </div>
            <div class="order-list">
              <div v-if="deliveryOrder.length===0" class="muted">未计算</div>
              <ol v-else>
                <li v-for="(p, idx) in deliveryOrder" :key="idx" class="route-item">
                  <div class="route-head">
                    <strong>{{ p.order }}. {{ p.name }}</strong>
                    <el-tag size="small" :type="getWindowTagType(p.windowText)">{{ p.windowText || '未设置时间窗口' }}</el-tag>
                  </div>
                  <div class="sub">坐标: {{ p.coordsText }}</div>
                  <div v-if="p.distanceFromPrev" class="sub">距上一点: {{ p.distanceFromPrev }}</div>
                  <div v-if="p.note" class="sub">备注: {{ p.note }}</div>
                </li>
              </ol>
            </div>
          </div>
        </aside>

        <section class="map-area">
          <div id="dispatch-amap-container" class="map-container">地图加载中...</div>
          <div class="map-info" v-if="routeResult">
            <div class="info-item">
              <span class="info-label">路线类型:</span>
              <span class="info-value" :style="{ color: useApiDistance ? '#4caf50' : '#1a73e8' }">
                {{ useApiDistance ? '驾车路线' : '直线距离' }}
              </span>
            </div>
            <div class="info-item">
              <span class="info-label">配送点:</span>
              <span class="info-value">{{ routeResult.stop_count }} 个</span>
            </div>
            <div class="info-item">
              <span class="info-label">地图标记:</span>
              <span class="info-value">{{ markers.length }} 个</span>
            </div>
            <div class="info-item">
              <span class="info-label">时间窗口:</span>
              <span class="info-value">{{ routeResult.time_window_count }} 个</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getCurrentUser, clearAuth, getToken } from '@/utils/authSession'
import { roleToRoute } from '@/utils/roleRoute'
import { getRoleLabel } from '@/utils/roleLabel'
import apiClient from '@/api/client'
import { ElMessage } from 'element-plus'
import PlatformHeader from '@/component/PlatformHeader.vue'
import { loadAmap } from '@/utils/amapLoader'

let map = null
let markers = []
let polylines = []
let mapResizeTimer = null

const createDestination = (preset = {}) => ({
  id: preset.id || Date.now() + Math.random(),
  name: preset.name || '',
  input: preset.input || '',
  coords: preset.coords || null,
  timeWindowStart: preset.timeWindowStart || '',
  timeWindowEnd: preset.timeWindowEnd || '',
  note: preset.note || '',
})

export default {
  name: 'SmartDispatch',
  components: { PlatformHeader },
  setup() {
    const router = useRouter()
    const route = useRoute()
    const mapRouteToNav = (name) => {
      if (!name) return 'home'
      if (name === 'home') return 'home'
      if (name === 'inventory' || name === 'tenant-inventory') return 'inventory'
      if (name === 'nearby-suppliers') return 'nearby'
      if (name === 'b2b') return 'b2b'
      if (name === 'circulation') return 'circulation'
      if (name === 'analysis') return 'analysis'
      if (name === 'service') return 'service'
      if (name === 'compliance-report') return 'compliance'
      return 'home'
    }

    const activeNav = ref(mapRouteToNav(route.name))
    watch(() => route.name, (n) => { activeNav.value = mapRouteToNav(n) }, { immediate: true })
    const currentUser = ref(getCurrentUser())
    const isLogistics = computed(() => currentUser.value && currentUser.value.role === 'logistics')
    const isSupplier = computed(() => currentUser.value && currentUser.value.role === 'supplier')
    const isPharmacy = computed(() => currentUser.value && currentUser.value.role === 'pharmacy')
    const isRegulator = computed(() => currentUser.value && currentUser.value.role === 'regulator')
    const isAdmin = computed(() => currentUser.value && currentUser.value.role === 'admin')
    const canViewAnalysis = computed(() => isRegulator.value || isAdmin.value)
    const userDisplayName = computed(() => currentUser.value?.displayName || currentUser.value?.username || '')
    const userRoleLabel = computed(() => getRoleLabel(currentUser.value?.role))

    const currentDate = computed(() => {
      const now = new Date()
      return `${now.getFullYear()}年${now.getMonth()+1}月${now.getDate()}日`
    })

    // 起点与目的地数据模型
    const start = ref({ input: '', coords: null })
    const destinations = ref([
      createDestination({ id: 1, name: '药店 A', input: '121.48,31.23' }),
      createDestination({ id: 2, name: '药店 B', input: '121.50,31.22' })
    ])

    const computing = ref(false)
    const deliveryOrder = ref([])
    const routeResult = ref(null)
    const errorMessage = ref('')
    const successMessage = ref('')
    const useApiDistance = ref(false) // 是否使用驾车距离（API），默认使用直线距离
    
    // 地址搜索相关
    const startSuggestions = ref([])
    const showStartSuggestions = ref(false)
    let searchTimeout = null

    const goToLogin = () => router.push('/login')
    const goToChangePassword = () => {
      if (!currentUser.value) {
        router.push({ name: 'login', query: { redirect: '/change-password' } })
        return
      }
      router.push({ name: 'change-password' })
    }
    const goToEnterpriseAuth = () => {
      if (!currentUser.value) {
        router.push({ name: 'login', query: { redirect: '/enterprise-auth' } })
        return
      }
      if (['regulator','admin'].includes(currentUser.value.role)) return
      router.push('/enterprise-auth')
    }
    const goToEnterpriseReview = () => {
      if (!currentUser.value) return router.push('/login')
      if (currentUser.value.role !== 'admin') return
      router.push('/enterprise-review')
    }
    const goToSystemStatus = () => {
      if (!currentUser.value) return router.push('/login')
      if (currentUser.value.role !== 'admin') return
      router.push('/admin/status')
    }
    const goToAdminUsers = () => {
      if (!currentUser.value) return router.push('/login')
      if (currentUser.value.role !== 'admin') return
      router.push('/admin/users')
    }
    const goToAuditLogs = () => {
      if (!currentUser.value) return router.push('/login')
      if (currentUser.value.role !== 'admin') return
      router.push('/admin/audit-logs')
    }
    const handleLogout = () => { clearAuth(); currentUser.value = null; router.push('/login') }
    const goToUserHome = () => { const u = currentUser.value; if(!u) return router.push('/login'); router.push(roleToRoute(u.role)) }

    const navigateTo = (page) => {
      switch(page) {
        case 'home': router.push('/'); break
        case 'inventory':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/inventory' } }); break }
          if (currentUser.value.role === 'unauth') { router.push({ name: 'unauth', query: { active: 'inventory' } }); break }
          router.push('/inventory'); break
        case 'nearby':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/nearby-suppliers' } }); break }
          if (currentUser.value.role === 'unauth') { router.push({ name: 'unauth', query: { active: 'nearby' } }); break }
          router.push('/nearby-suppliers'); break
        case 'b2b':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/b2b' } }); break }
          if (currentUser.value.role === 'unauth') { router.push({ name: 'unauth', query: { active: 'b2b' } }); break }
          router.push('/b2b'); break
        case 'circulation':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/circulation' } }); break }
          if (currentUser.value.role === 'unauth') { router.push({ name: 'unauth', query: { active: 'circulation' } }); break }
          router.push('/circulation'); break
        case 'analysis':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/analysis' } }); break }
          if (currentUser.value.role === 'unauth') { router.push({ name: 'unauth', query: { active: 'analysis' } }); break }
          router.push('/analysis'); break
        case 'service':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/service' } }); break }
          if (currentUser.value.role === 'unauth') { router.push({ name: 'unauth', query: { active: 'service' } }); break }
          router.push('/service'); break
        case 'logistics-orders':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/logistics-orders' } }); break }
          if (currentUser.value.role === 'unauth') { router.push({ name: 'unauth', query: { active: 'orders' } }); break }
          router.push('/logistics-orders'); break
        case 'compliance':
          if (!currentUser.value) { router.push({ name: 'login', query: { redirect: '/compliance-report' } }); break }
          if (currentUser.value.role !== 'regulator') { router.push('/'); break }
          router.push({ name: 'compliance-report' }); break
        default: router.push('/');
      }
    }

    const addDestination = () => destinations.value.push(createDestination())
    const removeDestination = (i) => { destinations.value.splice(i,1) }

    const getWindowText = (destination) => {
      const startText = destination.timeWindowStart ? destination.timeWindowStart.replace('T', ' ') : ''
      const endText = destination.timeWindowEnd ? destination.timeWindowEnd.replace('T', ' ') : ''
      if (!startText && !endText) return ''
      return `${startText || '不限'} 至 ${endText || '不限'}`
    }

    const getWindowTagType = (windowText) => {
      if (!windowText) return 'info'
      return windowText.includes('不限') ? 'warning' : 'success'
    }

    // 起点输入框变化时搜索地址
    const onStartInputChange = () => {
      const input = start.value.input?.trim()
      
      // 如果是经纬度格式，不进行搜索
      if (parseCoords(input)) {
        startSuggestions.value = []
        showStartSuggestions.value = false
        return
      }
      
      // 输入为空或太短，不搜索
      if (!input || input.length < 2) {
        startSuggestions.value = []
        showStartSuggestions.value = false
        return
      }
      
      // 防抖处理
      if (searchTimeout) {
        clearTimeout(searchTimeout)
      }
      
      searchTimeout = setTimeout(() => {
        searchAddress(input)
      }, 300)
    }

    // 调用后端API搜索地址
    const searchAddress = async (keyword) => {
      try {
        const token = getAuthToken()
        if (!token) {
          ElMessage.warning('请先登录')
          return
        }

        const response = await apiClient.post(
          '/api/dispatch/search_address',
          { keyword, city: '上海' },
          {
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json'
            }
          }
        )

        if (response.data.success) {
          // 直接使用后端返回的数据，并保留原始字段用于排查
          startSuggestions.value = response.data.suggestions.map(s => ({
            id: s.id,
            name: s.name,
            address: s.address,
            district: s.district,
            city: s.city,
            adcode: s.adcode,
            typecode: s.typecode,
            location: s.location,
            formatted: `${s.name} - ${s.district || ''}${s.address || ''}`
          }))
          showStartSuggestions.value = startSuggestions.value.length > 0
        } else {
          startSuggestions.value = []
          showStartSuggestions.value = false
        }
      } catch (error) {
        startSuggestions.value = []
        showStartSuggestions.value = false
        ElMessage.warning('地址搜索失败，请稍后重试')
      }
    }

    // 选择地址建议
    const selectStartSuggestion = (suggestion) => {
      start.value.input = suggestion.formatted
      // 设置坐标
      if (suggestion.location && suggestion.location.longitude !== undefined) {
        start.value.coords = [suggestion.location.longitude, suggestion.location.latitude]
      } else if (suggestion.location && suggestion.location.lng !== undefined) {
        start.value.coords = [suggestion.location.lng, suggestion.location.lat]
      } else {
        start.value.coords = null
      }
      startSuggestions.value = []
      showStartSuggestions.value = false
    }

    // 输入框获得焦点
    const onStartInputFocus = () => {
      if (startSuggestions.value.length > 0) {
        showStartSuggestions.value = true
      }
    }

    // 输入框失去焦点
    const onStartInputBlur = () => {
      // 延迟隐藏，以便点击事件能够触发
      setTimeout(() => {
        showStartSuggestions.value = false
      }, 200)
    }

    // 获取 token（使用统一 authSession）
    const getAuthToken = () => {
      return getToken()
    }

    // 调用后端API进行路径优化
    const geocodeAllAndOptimize = async () => {
      computing.value = true
      deliveryOrder.value = []
      routeResult.value = null
      errorMessage.value = ''
      successMessage.value = ''
      
      try {
        const token = getAuthToken()
        if (!token) {
          errorMessage.value = '请先登录'
          ElMessage.warning('请先登录')
          router.push('/login')
          return
        }

        // 构建请求数据
        // 如果用户已经通过下拉选择了起点（start.coords 有值），优先使用经纬度字符串发送给后端，避免二次地理编码导致歧义
        const startParam = (start.value.coords && Array.isArray(start.value.coords) && start.value.coords.length === 2)
          ? `${start.value.coords[0]},${start.value.coords[1]}`
          : start.value.input

        const requestData = {
          start: startParam,
          destinations: destinations.value.map(d => ({
            name: d.name || '未命名',
            // 如果目的地也存了 coords（未来可支持），优先使用 coords
            location: (d.coords && Array.isArray(d.coords) && d.coords.length === 2) ? `${d.coords[0]},${d.coords[1]}` : d.input,
            time_window_start: d.timeWindowStart || null,
            time_window_end: d.timeWindowEnd || null,
            note: d.note || ''
          })),
          use_api: useApiDistance.value,  // 使用用户选择的距离计算方式
          algorithm: 'greedy'  // 使用贪心算法（快速）
        }

        // 调用后端API
        const response = await apiClient.post(
          '/api/dispatch/optimize_route',
          requestData,
          {
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json'
            }
          }
        )

        if (response.data.success) {
          const result = response.data
          
          // 更新起点坐标
          start.value.coords = [result.start.longitude, result.start.latitude]
          routeResult.value = {
            total_distance_text: result.total_distance_text || '未知',
            stop_count: Array.isArray(result.route) ? result.route.length : 0,
            time_window_count: destinations.value.filter(d => d.timeWindowStart || d.timeWindowEnd).length,
            route_type: useApiDistance.value ? '驾车路线' : '直线距离',
          }
          
          // 更新配送顺序
          deliveryOrder.value = result.route.map(r => ({
            name: r.name,
            coordsText: `${r.longitude.toFixed(6)},${r.latitude.toFixed(6)}`,
            order: r.order,
            distanceFromPrev: r.distance_from_prev_text,
            note: (destinations.value.find(d => d.name === r.name)?.note) || '',
            windowText: getWindowText(destinations.value.find(d => d.name === r.name) || {})
          }))
          
          // 在地图上绘制路线
          try {
            await drawRouteOnMap(result.start, result.route)
          } catch (drawError) {
            errorMessage.value = '路线绘制失败: ' + drawError.message
            ElMessage.error(errorMessage.value)
          }
          
          const distanceType = useApiDistance.value ? '驾车距离' : '直线距离'
          successMessage.value = `路径优化成功！总距离：${result.total_distance_text}（${distanceType}）`
        } else {
          errorMessage.value = response.data.message || '路径优化失败'
          ElMessage.error(errorMessage.value)
        }
      } catch (error) {
        if (error.response) {
          errorMessage.value = error.response.data?.message || '服务器错误'
        } else if (error.request) {
          errorMessage.value = '网络连接失败，请检查后端服务是否运行'
        } else {
          errorMessage.value = error.message || '未知错误'
        }
        ElMessage.error(`路径优化失败：${errorMessage.value}`)
      } finally {
        computing.value = false
      }
    }

    // 在地图上绘制路线（调用高德地图驾车规划API）
    let _drivingPluginLoaded = false
    const ensureDrivingPlugin = () => {
      return new Promise((resolve) => {
        if (!window.AMap) {
          return resolve(false)
        }

        // 如果已经存在 Driving 类或之前已加载插件，直接返回
        if (window.AMap.Driving || _drivingPluginLoaded) {
          _drivingPluginLoaded = true
          return resolve(true)
        }

        // 如果脚本在 index.html 中通过 plugin 参数加载，AMap.Driving 可能会在短时间后存在
        // 这里尝试使用 AMap.plugin 加载，如果该方法不可用或抛错则返回 false
        try {
          if (typeof AMap.plugin === 'function') {
            AMap.plugin(['AMap.Driving'], () => {
              _drivingPluginLoaded = true
              resolve(true)
            })
            // 给 AMap.plugin 的异步回调一些时间，如果未触发则在超时后检查 AMap.Driving
            setTimeout(() => {
              if (window.AMap.Driving) {
                _drivingPluginLoaded = true
                resolve(true)
              }
            }, 800)
          } else {
            // 直接检查 AMap.Driving 并返回
            resolve(!!window.AMap.Driving)
          }
        } catch (e) {
          resolve(false)
        }
      })
    }

    const drawRouteOnMap = async (startPoint, orderedPoints) => {
      clearMapOverlays()
      if (!map || !window.AMap) {
        ElMessage.warning('地图未初始化，暂无法绘制路线')
        return
      }

      try {
        // 添加起点标记（使用红色标记）
        const startMarker = new AMap.Marker({
          position: [startPoint.longitude, startPoint.latitude],
          title: '起点（仓库）',
          icon: new AMap.Icon({
            size: new AMap.Size(40, 40),
            image: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAiIGhlaWdodD0iNDAiIHZpZXdCb3g9IjAgMCA0MCA0MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48Y2lyY2xlIGN4PSIyMCIgY3k9IjIwIiByPSIxOCIgZmlsbD0iI2VmNDQ0NCIvPjxjaXJjbGUgY3g9IjIwIiBjeT0iMjAiIHI9IjEyIiBmaWxsPSIjZmZmIi8+PHRleHQgeD0iMjAiIHk9IjI1IiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmb250LXNpemU9IjE0IiBmb250LXdlaWdodD0iYm9sZCIgZmlsbD0iI2VmNDQ0NCI+UzwvdGV4dD48L3N2Zz4=',
            imageSize: new AMap.Size(40, 40)
          }),
          offset: new AMap.Pixel(-20, -20),
          zIndex: 200
        })
        markers.push(startMarker)

        // 添加目的地标记（带编号的蓝色标记）
        orderedPoints.forEach((p, idx) => {
          const markerIcon = new AMap.Icon({
            size: new AMap.Size(36, 36),
            image: `data:image/svg+xml;base64,${btoa(`<svg width="36" height="36" viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg"><circle cx="18" cy="18" r="16" fill="#1a73e8"/><circle cx="18" cy="18" r="11" fill="#fff"/><text x="18" y="22" text-anchor="middle" font-size="14" font-weight="bold" fill="#1a73e8">${idx + 1}</text></svg>`)}`,
            imageSize: new AMap.Size(36, 36)
          })
          
          const m = new AMap.Marker({
            position: [p.longitude, p.latitude],
            title: `${idx + 1}. ${p.name}`,
            icon: markerIcon,
            offset: new AMap.Pixel(-18, -18),
            zIndex: 150
          })
          markers.push(m)
        })

        // 将所有标记添加到地图
        map.add(markers)

        // 根据用户选择决定是否使用驾车规划
        const shouldUseDriving = useApiDistance.value

        // 逐段绘制路线
        for (let i = 0; i < orderedPoints.length; i++) {
          const origin = (i === 0)
            ? [startPoint.longitude, startPoint.latitude]
            : [orderedPoints[i - 1].longitude, orderedPoints[i - 1].latitude]
          const dest = [orderedPoints[i].longitude, orderedPoints[i].latitude]
          // 使用后端API获取驾车路径（安全且支持签名）
          if (shouldUseDriving) {
            // 获取当前用户 token，后端接口需要鉴权
            const token = getAuthToken()
            if (!token) {
              const pl = new AMap.Polyline({
                path: [origin, dest],
                strokeColor: '#ff9800',
                strokeWeight: 4,
                strokeOpacity: 0.6,
                strokeStyle: 'dashed',
                zIndex: 100
              })
              polylines.push(pl)
              map.add(pl)
              // continue to next segment
              // eslint-disable-next-line no-await-in-loop
              await new Promise(resolve => setTimeout(resolve, 200))
              continue
            }
            try {
              // eslint-disable-next-line no-await-in-loop
              const response = await apiClient.post(
                '/api/dispatch/get_driving_route',
                {
                  origin: `${origin[0]},${origin[1]}`,
                  destination: `${dest[0]},${dest[1]}`
                },
                {
                  headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                  }
                }
              )

              if (response.data.success && response.data.path && response.data.path.length > 0) {
                const pl = new AMap.Polyline({
                  path: response.data.path,
                  strokeColor: '#1a73e8',
                  strokeWeight: 6,
                  strokeOpacity: 0.8,
                  showDir: true,
                  lineJoin: 'round',
                  zIndex: 100
                })
                polylines.push(pl)
                map.add(pl)
              } else {
                const pl = new AMap.Polyline({
                  path: [origin, dest],
                  strokeColor: '#ff9800',
                  strokeWeight: 4,
                  strokeOpacity: 0.6,
                  strokeStyle: 'dashed',
                  zIndex: 100
                })
                polylines.push(pl)
                map.add(pl)
              }
            } catch (error) {
              ElMessage.warning(`路段 ${i + 1} 驾车路径获取失败，已使用直线绘制`)
              const pl = new AMap.Polyline({
                path: [origin, dest],
                strokeColor: '#ff9800',
                strokeWeight: 4,
                strokeOpacity: 0.6,
                strokeStyle: 'dashed',
                zIndex: 100
              })
              polylines.push(pl)
              map.add(pl)
            }
            // 添加延迟避免API限流
            // eslint-disable-next-line no-await-in-loop
            await new Promise(resolve => setTimeout(resolve, 200))
          } else {
            // 使用直线绘制
            const pl = new AMap.Polyline({
              path: [origin, dest],
              strokeColor: shouldUseDriving ? '#ff9800' : '#1a73e8', // 如果用户选了驾车但插件失败，用橙色提示
              strokeWeight: 4,
              strokeOpacity: 0.7,
              strokeStyle: 'solid',
              zIndex: 100
            })
            polylines.push(pl)
            map.add(pl)
          }
        }

        // 自适应视野
        try {
          const allOverlays = markers.concat(polylines)
          if (allOverlays.length > 0) {
            map.setFitView(allOverlays, false, [60, 60, 60, 60])
          }
        } catch (e) {
          ElMessage.warning('地图视野调整失败')
        }
      } catch (error) {
        ElMessage.error('绘制路线失败，请稍后重试')
      }
    }

    // 基本工具：解析 "lng,lat"
    const parseCoords = (text) => {
      if (!text) return null
      const parts = text.split(',').map(s => s.trim())
      if (parts.length === 2 && !isNaN(parseFloat(parts[0])) && !isNaN(parseFloat(parts[1]))) {
        return [parseFloat(parts[0]), parseFloat(parts[1])]
      }
      return null
    }

    const clearRoute = () => { clearMapOverlays(); deliveryOrder.value = []; routeResult.value = null; errorMessage.value = ''; successMessage.value = '' }

    // 地图辅助：清理
    const clearMapOverlays = () => {
      if (!map) {
        return
      }
      try {
        if (markers.length) { 
          map.remove(markers)
          markers = []
        }
        if (polylines.length) { 
          map.remove(polylines)
          polylines = []
        }
      } catch (e) {
        markers = []
        polylines = []
        ElMessage.warning('清理地图覆盖物失败')
      }
    }

    const refreshMapLayout = () => {
      if (!map) {
        return
      }

      if (mapResizeTimer) {
        clearTimeout(mapResizeTimer)
      }

      mapResizeTimer = setTimeout(() => {
        try {
          map.resize()
        } catch (error) {
          console.warn('智能调度地图 resize 失败:', error)
        }
      }, 100)
    }

    // 初始化地图
    const initMap = async () => {
      try {
        await loadAmap()
      } catch (error) {
        ElMessage.warning(error.message || '高德地图 JS API 未加载')
        return
      }
      try {
        map = new AMap.Map('dispatch-amap-container', { 
          zoom: 12, 
          center: [121.48, 31.23], 
          viewMode: '2D',
          mapStyle: 'amap://styles/normal'
        })
        
        // 添加控件
        try {
          map.addControl(new AMap.Scale())
          map.addControl(new AMap.ToolBar())
        } catch (e) {
          ElMessage.warning('地图控件初始化失败')
        }

        refreshMapLayout()
        console.log('地图初始化成功')
      } catch (e) {
        ElMessage.error('地图初始化失败')
      }
    }

    const refreshUser = () => { currentUser.value = getCurrentUser() }

    onMounted(async () => {
      window.addEventListener('storage', refreshUser)
      await nextTick()
      initMap()
      window.addEventListener('resize', refreshMapLayout)
    })

    onBeforeUnmount(() => {
      window.removeEventListener('storage', refreshUser)
      window.removeEventListener('resize', refreshMapLayout)
      if (searchTimeout) {
        clearTimeout(searchTimeout)
      }
      if (mapResizeTimer) {
        clearTimeout(mapResizeTimer)
        mapResizeTimer = null
      }
      if(map) { map.destroy(); map = null }
    })

    return {
      activeNav,
      currentUser,
      isLogistics,
      isSupplier,
      isPharmacy,
      isRegulator,
      isAdmin,
      canViewAnalysis,
      userDisplayName,
      userRoleLabel,
      currentDate,
      navigateTo,
      goToLogin,
  goToChangePassword,
  goToEnterpriseAuth,
  goToEnterpriseReview,
  goToSystemStatus,
  goToAdminUsers,
      goToAuditLogs,
      handleLogout,
      goToUserHome,
      // inputs
      start,
      destinations,
      addDestination,
      removeDestination,
      geocodeAllAndOptimize,
      deliveryOrder,
      routeResult,
      computing,
      clearRoute,
      errorMessage,
      successMessage,
      useApiDistance,
      getWindowTagType,
      // 地址搜索
      startSuggestions,
      showStartSuggestions,
      onStartInputChange,
      onStartInputFocus,
      onStartInputBlur,
      selectStartSuggestion,
      // 地图状态（用于显示信息）
      markers: computed(() => markers),
      polylines: computed(() => polylines)
    }
  }
}
</script>

<style scoped>
/* 基本重置与容器 */
* { margin: 0; padding: 0; box-sizing: border-box; }
.smart-dispatch-container { min-height: 100vh; background-color: #f5f7fa; font-family: "Microsoft YaHei", Arial, sans-serif; display: flex; flex-direction: column; }

/* Header  */
.header { background-color: #fff; box-shadow: 0 2px 10px rgba(0,0,0,0.1); padding: 15px 0; width: 100%; }
.header-content { width: 100%; max-width: 100%; margin: 0 auto; padding: 0 20px; }
.platform-info { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
.platform-title { font-size: 24px; font-weight: bold; color: #1a73e8; margin: 0; }
.current-date { color: #666; font-size: 16px; }
.nav-section { display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #eee; padding-top: 15px; flex-wrap: wrap; gap: 15px; }
.nav-menu { display: flex; gap: 30px; flex-wrap: wrap; }
.nav-item { font-size: 16px; color: #333; cursor: pointer; padding: 5px 0; transition: color 0.3s; }
.nav-item:hover { color: #1a73e8; }
.nav-item.active { color: #1a73e8; border-bottom: 2px solid #1a73e8; }
.user-actions { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; }
.user-info { display: flex; align-items: center; padding: 6px 16px; border-radius: 999px; background-color: #f0f5ff; color: #1a73e8; font-size: 14px; font-weight: 600; gap: 8px; }
.user-role { padding: 2px 10px; border-radius: 999px; background-color: #fff; border: 1px solid rgba(26,115,232,0.2); font-size: 12px; color: #1a73e8; }
.auth-btn, .review-btn, .admin-btn, .change-btn, .login-btn { font-size: 14px; }
.change-btn { border: 1px solid #1a73e8; background-color: transparent; color: #1a73e8; padding: 6px 14px; border-radius: 4px; cursor: pointer; margin-right: 10px; transition: background-color 0.3s; }
.change-btn:hover { background-color: rgba(26,115,232,0.08); }
.auth-btn { background-color: #fff; color: #1a73e8; border: 1px solid #1a73e8; padding: 8px 16px; border-radius: 4px; cursor: pointer; font-size: 14px; margin-right: 10px; }
.auth-btn:hover { background-color: rgba(26,115,232,0.08); }
.review-btn { background-color: #fff7e6; color: #b76c00; border: 1px solid #f3e5b8; padding: 8px 14px; border-radius: 4px; cursor: pointer; }
.review-btn:hover { background-color: #ffeccc; }
.admin-btn { background-color: #f0f5ff; color: #1a73e8; border: 1px solid #d6e4ff; padding: 8px 14px; border-radius: 4px; cursor: pointer; }
.admin-btn:hover { background-color: #e5edff; }
.login-btn { background-color: #1a73e8; color: white; border: none; padding: 8px 20px; border-radius: 4px; cursor: pointer; transition: background-color 0.3s; }
.login-btn:hover { background-color: #0d62d9; }

/* 消息提示（保留原样式） */
.message { padding: 12px 20px; margin: 16px 18px; border-radius: 6px; font-size: 14px; animation: slideDown 0.3s ease; }
.success-message { background-color: #f0f9ff; color: #0c66e4; border: 1px solid #d0e7ff; }
.error-message { background-color: #fff5f5; color: #c53030; border: 1px solid #feb2b2; }
@keyframes slideDown { from { opacity: 0; transform: translateY(-10px); } to { opacity: 1; transform: translateY(0); } }

/* 主区域与控制面板（保留 SmartDispatch 特有样式） */
.main-content { padding: 18px; }
.panel-grid { display: grid; grid-template-columns: 360px 1fr; gap: 18px; }
.control-panel { background: #fff; padding: 16px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }
.control-panel h3 { margin-bottom: 10px; color: #333; }
.form-row { margin-bottom: 12px; }
.form-row label { display: block; color: #333; margin-bottom: 8px; font-size: 15px; font-weight: 600; }
.form-row input { width: 100%; padding: 10px 12px; border: 1px solid #ddd; border-radius: 6px; font-size: 14px; }
.muted { color: #777; font-size: 13px; }

/* 距离计算方式选择 */
.distance-options {
  display: flex;
  gap: 20px;
  margin-bottom: 8px;
}
.radio-option {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  font-weight: 400;
  font-size: 14px;
  color: #333;
}
.radio-option input[type="radio"] {
  width: auto;
  cursor: pointer;
  margin: 0;
}
.radio-option:hover {
  color: #1a73e8;
}

/* 地址搜索自动补全样式 */
.autocomplete-wrapper { position: relative; }
.suggestions-dropdown { 
  position: absolute; 
  top: 100%; 
  left: 0; 
  right: 0; 
  background: white; 
  border: 1px solid #ddd; 
  border-radius: 6px; 
  box-shadow: 0 4px 12px rgba(0,0,0,0.15); 
  max-height: 300px; 
  overflow-y: auto; 
  z-index: 1000;
  margin-top: -16px;
}
.suggestion-item { 
  padding: 12px 14px; 
  cursor: pointer; 
  transition: background-color 0.2s;
  border-bottom: 1px solid #f0f0f0;
}
.suggestion-item:last-child { 
  border-bottom: none; 
}
.suggestion-item:hover { 
  background-color: #f5f7fa; 
}
.suggestion-name { 
  font-size: 14px; 
  color: #333; 
  font-weight: 500; 
  margin-bottom: 4px;
}
.suggestion-address { 
  font-size: 12px; 
  color: #999; 
}

.destinations .dest-row { display: flex; gap: 8px; margin-bottom: 10px; }
.dest-row input { flex: 1; padding: 10px 12px; font-size: 14px; }
.small { background: #f3f3f3; border: none; padding: 6px 8px; border-radius: 4px; cursor: pointer; }
.small:hover { background: #e8e8e8; }
.add-btn { background: transparent; border: 1px dashed #ccc; padding: 6px 10px; border-radius: 4px; cursor: pointer; width: 100%; }
.add-btn:hover { border-color: #1a73e8; color: #1a73e8; }
.actions { display: flex; gap: 10px; }
.actions .primary { background: #1a73e8; color: #fff; padding: 10px 14px; border: none; border-radius: 6px; font-size: 15px; flex: 1; cursor: pointer; }
.actions .primary:hover { background: #0d62d9; }
.actions .primary:disabled { background: #ccc; cursor: not-allowed; }
.actions button:not(.primary) { background: #f3f3f3; border: 1px solid #ddd; padding: 10px 14px; border-radius: 6px; cursor: pointer; }
.actions button:not(.primary):hover { background: #e8e8e8; }
.actions button:not(.primary):disabled { background: #f9f9f9; cursor: not-allowed; color: #999; }
.output .order-list { max-height: 220px; overflow: auto; padding: 10px; border: 1px dashed #eee; border-radius: 6px; background: #fafafa; }
.order-list ol { padding-left: 18px; }
.order-list li { margin-bottom: 8px; line-height: 1.6; }
.order-list .sub { color: #999; font-size: 12px; margin-left: 6px; margin-top: 2px; }

/* 地图样式保留 */
.map-area .map-container { width: 100%; height: 520px; background: #f8f9fa; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.04); display: flex; align-items: center; justify-content: center; }

/* 地图信息显示 */
.map-info { 
  margin-top: 12px; 
  padding: 12px; 
  background: #fff; 
  border-radius: 8px; 
  box-shadow: 0 2px 8px rgba(0,0,0,0.04); 
  display: grid; 
  grid-template-columns: repeat(4, 1fr); 
  gap: 12px;
}
.info-item { 
  display: flex; 
  flex-direction: column; 
  align-items: center; 
  padding: 8px;
  background: #f5f7fa;
  border-radius: 6px;
}
.info-label { 
  font-size: 12px; 
  color: #999; 
  margin-bottom: 4px;
}
.info-value { 
  font-size: 16px; 
  color: #1a73e8; 
  font-weight: 600;
}

.suggestion-meta {
  font-size: 11px;
  color: #ccc;
  margin-top: 2px;
}

.suggestion-coords {
  font-size: 11px;
  color: #1a73e8;
  margin-top: 2px;
  font-family: monospace;
}

.start-coords-info {
  margin-top: 8px;
  padding: 8px;
  background: #f0f5ff;
  border-radius: 4px;
  font-size: 13px;
  color: #333;
}

@media (max-width: 1000px) { .panel-grid { grid-template-columns: 1fr; } .map-area .map-container { height: 360px; } .map-info { grid-template-columns: repeat(2, 1fr); } }
</style>
