<template>
  <div class="header">
    <div class="header-content">
      <div class="platform-info">
        <h1 class="platform-title">上海药品监管信息平台</h1>
        <div class="current-date">{{ currentDate }}</div>
      </div>

      <div class="nav-section">
        <div class="nav-menu">
          <div
            class="nav-item"
            :class="{ active: activeNav === 'home' }"
            @click="handleNavigate('home')"
          >首页</div>
          <div v-if="!isLogistics && !isRegulator"
            class="nav-item"
            :class="{ active: activeNav === 'inventory' }"
            @click="handleNavigate('inventory')"
          >库存管理</div>
          <div v-if="isPharmacy" class="nav-item" :class="{ active: activeNav === 'nearby' }" @click="handleNavigate('nearby')">就近推荐</div>
          <div v-if="!isLogistics"
            class="nav-item"
            :class="{ active: activeNav === 'b2b' }"
            @click="handleNavigate('b2b')"
          >B2B供求平台</div>
          <div
            v-if="isRegulator"
            class="nav-item"
            :class="{ active: activeNav === 'circulation' || activeNav === 'circulation-trace' }"
            @click="handleNavigate('circulation-trace')"
          >药品追溯查询</div>
          <div
            v-if="isLogistics"
            class="nav-item"
            :class="{ active: activeNav === 'circulation' || activeNav === 'circulation-report' }"
            @click="handleNavigate('circulation-report')"
          >流通数据上报</div>
          <div v-if="canViewAnalysis"
            class="nav-item"
            :class="{ active: activeNav === 'analysis' }"
            @click="handleNavigate('analysis')"
          >监管分析</div>
          <div
            v-if="isRegulator"
            class="nav-item"
            :class="{ active: activeNav === 'compliance' }"
            @click="handleNavigate('compliance')"
          >合规分析报告</div>
          <div v-if="isLogistics"
            class="nav-item"
            :class="{ active: activeNav === 'service' }"
            @click="handleNavigate('service')"
          >智能调度</div>
          <div v-if="isLogistics"
            class="nav-item"
            :class="{ active: activeNav === 'orders' }"
            @click="handleNavigate('logistics-orders')"
          >订单查看</div>
        </div>

        <div class="user-actions">
          <div v-if="currentUser" class="user-info">
            <span class="user-name">{{ userDisplayName }}</span>
            <span class="user-role">{{ userRoleLabel }}</span>
          </div>
          <button
            v-if="currentUser"
            class="change-btn"
            @click="goToChangePassword"
          >修改密码</button>
          <button v-if="!currentUser || currentUser.role==='unauth'" class="auth-btn" @click="goToEnterpriseAuth">企业认证</button>
          <button v-if="currentUser && currentUser.role==='admin'" class="review-btn" @click="goToEnterpriseReview">认证审核</button>
          <button v-if="currentUser && currentUser.role==='admin'" class="admin-btn" @click="goToSystemStatus">系统状态</button>
          <button v-if="currentUser && currentUser.role==='admin'" class="admin-btn" @click="goToAdminUsers">用户管理</button>
          <button v-if="!currentUser" class="login-btn" @click="goToLogin">登录</button>
          <button v-else class="login-btn" @click="goToUserHome">{{ roleDashboardLabel }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { getCurrentUser } from '@/utils/authSession'
import { roleToRoute, getRoleDashboardLabel } from '@/utils/roleRoute'
import { getRoleLabel } from '@/utils/roleLabel'

const props = defineProps({
  activeNav: { type: String, default: 'home' }
})

const emit = defineEmits(['navigate'])

const router = useRouter()
const currentUser = ref(getCurrentUser())

const isLogistics = computed(() => currentUser.value && currentUser.value.role === 'logistics')
const isSupplier = computed(() => currentUser.value && currentUser.value.role === 'supplier')
const isPharmacy = computed(() => currentUser.value && currentUser.value.role === 'pharmacy')
const isRegulator = computed(() => currentUser.value && currentUser.value.role === 'regulator')
const isAdmin = computed(() => currentUser.value && currentUser.value.role === 'admin')
const canViewAnalysis = computed(() => isRegulator.value || isAdmin.value)
const userDisplayName = computed(() => currentUser.value?.displayName || currentUser.value?.username || '')
const userRoleLabel = computed(() => getRoleLabel(currentUser.value?.role))
const roleDashboardLabel = computed(() => getRoleDashboardLabel(currentUser.value?.role))

const currentDate = computed(() => {
  const now = new Date()
  return `${now.getFullYear()}年${now.getMonth() + 1}月${now.getDate()}日`
})

const refreshUser = () => { currentUser.value = getCurrentUser() }

const handleNavigate = (page) => {
  emit('navigate', page)
}

const goToLogin = () => { router.push('/login') }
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
  if (['regulator', 'admin'].includes(currentUser.value.role)) return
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
const goToUserHome = () => {
  const u = currentUser.value
  if (!u) return router.push('/login')
  router.push(roleToRoute(u.role))
}

onMounted(() => {
  window.addEventListener('storage', refreshUser)
})
onBeforeUnmount(() => {
  window.removeEventListener('storage', refreshUser)
})
</script>

<style scoped>
.header {
  background-color: #fff;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  padding: 15px 0;
  width: 100%;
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
  transition: background-color 0.3s;
}

.auth-btn:hover {
  background-color: rgba(26, 115, 232, 0.08);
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
}
</style>
