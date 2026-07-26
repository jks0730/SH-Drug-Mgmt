<template>
  <div class="circulation-report-container">
    <AppHeader :active-nav="activeNav" @navigate="navigateTo" />

    <!-- 主内容区域 -->
    <div class="main-content">
      <div class="content-wrapper">
        <!-- 物流用户：流通数据上报 -->
        <div v-if="isLogistics" class="logistics-content">
          <!-- 左侧内容 -->
          <div class="left-content">
            <div class="section data-reporting">
              <h3 class="section-title">流通数据上报</h3>

              <div class="form-row">
                <div class="form-group">
                  <label class="form-label">运单号 <span class="required">*</span></label>
                  <input
                    type="text"
                    class="form-input"
                    v-model="reportForm.tracking_number"
                    placeholder="请输入运单号（必填）"
                    :disabled="!isAuthenticated || submitting"
                  >
                </div>

                <div class="form-group">
                  <label class="form-label">运输状态 <span class="required">*</span></label>
                  <select
                    class="form-select"
                    v-model="reportForm.transport_status"
                    :disabled="!isAuthenticated || submitting"
                  >
                    <option value="">请选择运输状态</option>
                    <option value="SHIPPED">待揽收</option>
                    <option value="IN_TRANSIT">运输中</option>
                    <option value="DELIVERED">已送达</option>
                  </select>
                </div>
              </div>

              <div class="form-group">
                <label class="form-label">时间戳</label>
                <input
                  type="datetime-local"
                  class="form-input"
                  v-model="reportForm.timestamp"
                  :disabled="!isAuthenticated || submitting"
                >
                <div class="timestamp-hint">系统自动设置，当前时间：{{ currentTimestamp }}</div>
              </div>

              <!-- 权限提示 -->
              <div v-if="!isAuthenticated" class="permission-notice warning">
                <div class="notice-icon">⚠️</div>
                <div class="notice-text">请先登录后再提交流通数据上报</div>
              </div>
              <div v-else-if="!isAllowedRole" class="permission-notice warning">
                <div class="notice-icon">⚠️</div>
                <div class="notice-text">当前角色无权上报流通数据，仅物流公司可以上报</div>
              </div>
              <div v-else class="permission-notice info">
                <div class="notice-icon">ℹ️</div>
                <div class="notice-text">状态流转规则：待揽收 → 运输中 → 已送达（正向流转，已送达 不可逆）</div>
              </div>
            </div>
          </div>

          <!-- 右侧内容 -->
          <div class="right-content">
            <!-- 位置信息 -->
            <div class="section location-info">
              <h3 class="section-title">位置信息</h3>

              <div class="location-form">
                <div class="gps-action">
                  <button class="gps-btn" @click="useCurrentLocation" :disabled="!isAuthenticated || submitting">
                    📍 获取GPS定位（必填）
                  </button>

                  <!-- GPS状态显示 -->
                  <div v-if="reportForm.longitude && reportForm.latitude" class="gps-status success">
                    <div class="status-icon">✅</div>
                    <div class="status-text">
                      <div class="status-title">GPS定位已获取</div>
                      <div class="gps-hint">经度 {{ reportForm.longitude }}, 纬度 {{ reportForm.latitude }}</div>
                    </div>
                  </div>

                  <div v-else class="gps-status warning">
                    <div class="status-icon">⚠️</div>
                    <div class="status-text">
                      <div class="status-title">请先获取GPS定位</div>
                      <div class="gps-hint">必须获取GPS位置信息才能提交</div>
                    </div>
                  </div>
                </div>

                <div class="form-group">
                  <label class="form-label">备注信息（可选）</label>
                  <textarea
                    class="form-textarea"
                    placeholder="可填写补充说明（若需）"
                    v-model="reportForm.remarks"
                    :disabled="!isAuthenticated || submitting"
                  ></textarea>
                </div>
              </div>
            </div>

            <!-- 操作提示 -->
            <div class="section operation-tips">
              <h3 class="section-title">操作提示</h3>
              <div class="tips-content">
                <ul class="tips-list">
                  <li>运单号必须与订单运单号一致</li>
                  <li>必须先使用GPS定位当前位置才能提交</li>
                  <li>运输状态必须按顺序流转：待揽收 → 运输中 → 已送达</li>
                  <li>已送达状态不可逆</li>
                  <li>运输中状态可以重复上报以更新位置信息</li>
                  <li>备注为可选字段</li>
                </ul>
              </div>
            </div>
          </div>

          <!-- 底部操作按钮 -->
          <div class="action-buttons">
            <button
              class="reset-btn"
              @click="resetForm"
              :disabled="submitting"
            >
              重置
            </button>
            <button
              class="submit-btn"
              @click="submitProcess"
              :disabled="!isAuthenticated || !isAllowedRole || submitting || !reportForm.latitude || !reportForm.longitude"
              :loading="submitting"
            >
              {{ submitting ? '提交中...' : '提交' }}
            </button>
          </div>
        </div>

        <!-- 非物流用户：无权限提示 -->
        <div v-else class="unauthorized-content">
          <div class="section unauthorized-notice">
            <h3 class="section-title">访问受限</h3>
            <div class="notice-content">
              <div class="notice-icon">🔒</div>
              <div class="notice-text">
                <p>此功能仅对<strong>物流用户</strong>开放，用于流通数据上报。</p>
                <p>请使用物流公司账户登录后访问。</p>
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
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { storeToRefs } from 'pinia'
import { ElMessage } from 'element-plus'
import { getCurrentUser, isAuthenticated as checkAuth } from '@/utils/authSession'
import { useCirculationStore } from '@/stores/circulation'
import AppHeader from '@/component/AppHeader.vue'

export default {
  name: 'CirculationReport',
  components: {
    AppHeader
  },
  setup() {
    const router = useRouter()
    const activeNav = ref('circulation')
    const currentUser = ref(getCurrentUser())
    const isLogistics = computed(() => currentUser.value && currentUser.value.role === 'logistics')
    const currentTimestamp = ref('')

    // 认证状态
    const isAuthenticated = computed(() => checkAuth())

    // 允许的角色 - 只有物流用户可以上报数据
    const ALLOWED_ROLES = ['logistics']
    const isAllowedRole = computed(() =>
      currentUser.value && ALLOWED_ROLES.includes(currentUser.value.role)
    )

    // ── 流通 Store ────────────────────────────────────────
    const circulationStore = useCirculationStore()
    const { reportForm, submitting } = storeToRefs(circulationStore)

    // ── 时间戳更新（本地） ────────────────────────────────
    const updateTimestamp = () => {
      const now = new Date()
      currentTimestamp.value = now.toLocaleString('zh-CN', {
        year: 'numeric', month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit', second: '2-digit'
      })
      // 同步更新表单中的时间戳（ISO格式，用于提交）
      const localDateTime = new Date(now.getTime() - now.getTimezoneOffset() * 60000)
      reportForm.value.timestamp = localDateTime.toISOString().slice(0, 16)
    }

    // ── GPS 定位 ─────────────────────────────────────────
    const useCurrentLocation = () => {
      if (!navigator.geolocation) {
        ElMessage.error('您的浏览器不支持GPS定位')
        return
      }
      navigator.geolocation.getCurrentPosition(
        (position) => {
          reportForm.value.longitude = parseFloat(position.coords.longitude.toFixed(6))
          reportForm.value.latitude = parseFloat(position.coords.latitude.toFixed(6))
          ElMessage.success('GPS定位成功')
        },
        () => ElMessage.error('获取GPS位置失败，请确保已开启位置权限')
      )
    }

    // ── 重置表单 ─────────────────────────────────────────
    const resetForm = () => {
      circulationStore.resetReportForm()
      updateTimestamp()
    }

    // ── 表单验证（本地） ──────────────────────────────────
    const validateForm = () => {
      if (!reportForm.value.tracking_number.trim()) { ElMessage.error('请输入运单号'); return false }
      if (!reportForm.value.transport_status) { ElMessage.error('请选择运输状态'); return false }
      if (!reportForm.value.timestamp) { ElMessage.error('请选择时间戳'); return false }
      if (!reportForm.value.latitude || !reportForm.value.longitude) {
        ElMessage.error('请先使用GPS定位当前位置')
        return false
      }
      return true
    }

    // ── 提交流程 ─────────────────────────────────────────
    const submitProcess = async () => {
      if (!isAuthenticated.value) {
        ElMessage.warning('请先登录后再提交')
        router.push({ name: 'login', query: { redirect: '/circulation-report' } })
        return
      }
      if (!isAllowedRole.value) { ElMessage.error('当前角色无权上报流通数据'); return }
      if (!validateForm()) return

      try {
        await circulationStore.submitReport()
        ElMessage.success('状态更新成功')
        resetForm()
      } catch (error) {
        ElMessage.error(error.message || '提交失败，请稍后重试')
      }
    }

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

    // 初始化时间戳
    let timestampInterval = null
    onMounted(() => {
      updateTimestamp()
      window.addEventListener('storage', refreshUser)
      // 每秒更新一次时间戳
      timestampInterval = setInterval(updateTimestamp, 1000)
    })

    onBeforeUnmount(() => {
      window.removeEventListener('storage', refreshUser)
      if (timestampInterval) {
        clearInterval(timestampInterval)
      }
    })

    return {
      navigateTo,
      activeNav,
      currentTimestamp,
      reportForm,
      isAuthenticated,
      isAllowedRole,
      submitting,
      useCurrentLocation,
      resetForm,
      submitProcess,
      currentUser,
      isLogistics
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

.circulation-report-container {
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

/* 物流用户内容布局 */
.logistics-content {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 20px;
  /* 第一行为弹性高度，底部操作为自适应高度 */
  grid-template-rows: 1fr auto;
  height: 100%;
}

.logistics-content .left-content {
  grid-column: 1;
  grid-row: 1;
  display: flex;
  flex-direction: column;
  min-height: 0; /* 允许子元素溢出/滚动 */
}

.logistics-content .right-content {
  grid-column: 2;
  grid-row: 1;
  display: flex;
  flex-direction: column;
  gap: 20px;
  min-height: 0;
}

.logistics-content .action-buttons {
  grid-column: 1 / -1;
  grid-row: 2;
  display: flex;
  justify-content: flex-end;
  gap: 16px;
  padding: 20px;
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

.form-textarea {
  resize: vertical;
  min-height: 80px;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

/* GPS定位按钮 */
.gps-btn {
  background-color: #4caf50;
  color: white;
  border: none;
  padding: 12px 16px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  margin-bottom: 12px;
  transition: background-color 0.3s;
}

.gps-btn:hover:not(:disabled) {
  background-color: #45a049;
}

.gps-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  background-color: #9e9e9e;
}

.gps-hint {
  font-size: 12px;
  color: #666;
  margin-top: 8px;
}

.gps-status {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 12px;
  border-radius: 6px;
  margin-top: 12px;
  margin-bottom: 16px;
}

.gps-status.success {
  background-color: #f0f9ff;
  border: 1px solid #bae6fd;
}

.gps-status.warning {
  background-color: #fefce8;
  border: 1px solid #fde047;
}

.gps-status .status-icon {
  font-size: 18px;
  margin-top: 2px;
}

.gps-status .status-text {
  flex: 1;
}

.gps-status .status-title {
  font-weight: 600;
  font-size: 14px;
  color: #333;
  margin-bottom: 4px;
}

.gps-status.success .status-title {
  color: #0369a1;
}

.gps-status.warning .status-title {
  color: #a16207;
}

.timestamp-hint {
  font-size: 12px;
  color: #666;
  margin-top: 4px;
}

/* 使左侧的 data-reporting 与右侧的 location-info 能够对齐底部 */
.data-reporting {
  display: flex;
  flex-direction: column;
  /* 在网格的1fr行中拉伸填满高度 */
  flex: 1 1 auto;
  min-height: 0;
}

.location-info {
  display: flex;
  flex-direction: column;
  /* 右侧位置信息拉伸，与左侧 data-reporting 保持相同高度 */
  flex: 1 1 auto;
  min-height: 0;
}

/* 权限提示 */
.permission-notice {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  border-radius: 4px;
  margin-top: 16px;
}

.permission-notice.warning {
  background-color: #fff3cd;
  border: 1px solid #ffeaa7;
}

.permission-notice.info {
  background-color: #e3f2fd;
  border: 1px solid #bbdefb;
}

.notice-icon {
  font-size: 18px;
}

.notice-text {
  font-size: 14px;
  line-height: 1.4;
}

/* 操作按钮 */
.action-buttons {
  display: flex;
  justify-content: flex-end;
  gap: 16px;
  padding: 20px;
}

.reset-btn, .submit-btn {
  padding: 10px 24px;
  border-radius: 4px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.reset-btn {
  background-color: transparent;
  border: 1px solid #ccc;
  color: #666;
}

.reset-btn:hover:not(:disabled) {
  background-color: #f5f5f5;
}

.submit-btn {
  background-color: #1a73e8;
  border: 1px solid #1a73e8;
  color: white;
}

.submit-btn:hover:not(:disabled) {
  background-color: #0d62d9;
}

.reset-btn:disabled, .submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* 操作提示 */
.tips-content {
  padding: 10px 0;
}

.tips-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.tips-list li {
  padding: 6px 0;
  color: #666;
  font-size: 14px;
  line-height: 1.6;
  position: relative;
  padding-left: 20px;
}

.tips-list li::before {
  content: '•';
  position: absolute;
  left: 0;
  color: #1a73e8;
  font-weight: bold;
}

/* 响应式调整 */
@media (max-width: 1024px) {
  .logistics-content {
    grid-template-columns: 1fr;
    grid-template-rows: auto auto auto;
  }

  .logistics-content .left-content {
    grid-column: 1;
    grid-row: 1;
  }

  .logistics-content .right-content {
    grid-column: 1;
    grid-row: 2;
  }

  .logistics-content .action-buttons {
    grid-column: 1;
    grid-row: 3;
  }
}

@media (max-width: 768px) {
  .main-content {
    padding: 10px;
  }

  .form-row {
    grid-template-columns: 1fr;
  }

  .action-buttons {
    flex-direction: column;
  }
}
</style>
