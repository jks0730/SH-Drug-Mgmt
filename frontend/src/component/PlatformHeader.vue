<template>
  <div class="header">
    <div class="header-content">
      <div class="platform-info">
        <h1 class="platform-title">上海药品监管信息平台</h1>
        <div class="current-date">{{ currentDate }}</div>
      </div>

      <div class="nav-section">
        <div v-if="!isAdmin" class="nav-menu">
          <div
            v-for="item in headerMenus"
            :key="item.key"
            class="nav-item"
            :class="{ active: activeNav === item.key }"
            @click="goToMenu(item)"
          >
            {{ item.label }}
          </div>
        </div>
        <div v-else class="nav-menu disabled-nav">
          <span class="nav-disabled-text">管理员账号无法访问业务功能</span>
        </div>

        <div class="user-actions">
          <div v-if="currentUser" class="user-info">
            <span class="user-name">{{ userDisplayName }}</span>
            <span class="user-role">{{ userRoleLabel }}</span>
          </div>
          <button v-if="currentUser" class="admin-btn" @click="goToChangePassword">修改密码</button>
          <button v-if="!currentUser || currentUser.role === 'unauth'" class="auth-btn" @click="goToEnterpriseAuth">企业认证</button>
          <button v-if="currentUser && currentUser.role === 'admin'" class="review-btn" @click="goToEnterpriseReview">认证审核</button>
          <button v-if="currentUser && currentUser.role === 'admin'" class="admin-btn" @click="goToSystemStatus">系统状态</button>
          <button v-if="currentUser && currentUser.role === 'admin'" class="admin-btn" @click="goToAdminUsers">用户管理</button>
          <button v-if="currentUser && currentUser.role === 'admin'" class="admin-btn" @click="goToAuditLogs">审计日志</button>
          <button v-if="!currentUser" class="login-btn" @click="goToLogin">登录</button>
          <template v-else>
            <button v-if="showRoleDashboard" class="dashboard-btn" @click="goToUserHome">{{ roleDashboardLabel }}</button>
            <button class="login-btn" @click="handleLogout">退出登录</button>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { clearAuth, getCurrentUser } from '@/utils/authSession'
import { getHeaderMenus } from '@/utils/navigationPermissions'
import { getRoleLabel } from '@/utils/roleLabel'
import { getRoleDashboardLabel, hasRoleDashboard, roleToRoute } from '@/utils/roleRoute'

const props = defineProps({
  activeNav: { type: String, default: 'home' },
})

const router = useRouter()
const currentUser = ref(getCurrentUser())

const isAdmin = computed(() => currentUser.value?.role === 'admin')
const headerMenus = computed(() => getHeaderMenus(currentUser.value?.role))
const userDisplayName = computed(() => currentUser.value?.displayName || currentUser.value?.username || '')
const userRoleLabel = computed(() => getRoleLabel(currentUser.value?.role))
const showRoleDashboard = computed(() => hasRoleDashboard(currentUser.value?.role))
const roleDashboardLabel = computed(() => getRoleDashboardLabel(currentUser.value?.role))

const currentDate = computed(() => {
  const now = new Date()
  return `${now.getFullYear()}年${now.getMonth() + 1}月${now.getDate()}日`
})

const refreshUser = () => {
  currentUser.value = getCurrentUser()
}

const goToMenu = (item) => {
  if (!item?.routeName) return
  router.push({ name: item.routeName })
}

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
  router.push({ name: 'admin-users' })
}

const goToAuditLogs = () => {
  if (!currentUser.value) return router.push('/login')
  if (currentUser.value.role !== 'admin') return
  router.push({ name: 'admin-audit-logs' })
}

const goToUserHome = () => {
  const user = currentUser.value
  if (!user) {
    router.push('/login')
    return
  }
  router.push(roleToRoute(user.role))
}

const handleLogout = () => {
  clearAuth()
  currentUser.value = null
  router.push('/login')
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
  gap: 16px;
}

.nav-menu {
  display: flex;
  flex-wrap: wrap;
  gap: 24px;
}

.nav-menu.disabled-nav {
  flex: 1;
  align-items: center;
  color: #999;
  font-size: 14px;
}

.nav-disabled-text {
  color: #999;
}

.nav-item {
  font-size: 16px;
  color: #333;
  cursor: pointer;
  padding: 5px 0;
  transition: color 0.3s;
  white-space: nowrap;
}

.nav-item:hover,
.nav-item.active {
  color: #1a73e8;
}

.nav-item.active {
  border-bottom: 2px solid #1a73e8;
}

.user-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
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
}

.admin-btn:hover {
  background-color: #e5edff;
}

.login-btn {
  background-color: #1a73e8;
  color: #fff;
  border: none;
  padding: 8px 20px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
}

.login-btn:hover {
  background-color: #0d62d9;
}

.dashboard-btn {
  background-color: #fff;
  color: #1a73e8;
  border: 1px solid #1a73e8;
  padding: 8px 16px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
}

.dashboard-btn:hover {
  background-color: rgba(26, 115, 232, 0.08);
}
</style>
