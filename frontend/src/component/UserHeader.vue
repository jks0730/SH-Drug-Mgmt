<template>
  <header class="topbar">
    <div class="left">
      <span class="logo">上海药品监管信息平台</span>
      <nav class="nav">
        <router-link
          v-for="item in headerMenus"
          :key="item.key"
          class="nav-item"
          :class="{ active: isActive(item.routeName) }"
          :to="{ name: item.routeName }"
        >
          {{ item.label }}
        </router-link>
      </nav>
    </div>
    <div class="right">
      <span v-for="(t, i) in tags" :key="i" class="tag">{{ t }}</span>
      <router-link v-if="!isLoggedIn" class="login-link" :to="{ name: 'login' }">登录</router-link>
      <template v-else>
        <el-dropdown trigger="click">
          <span class="user-entry">
            {{ userName }}<i class="el-icon--right el-icon-arrow-down" />
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item disabled>账号：{{ currentUser.username }}</el-dropdown-item>
              <el-dropdown-item @click="goChangePassword">修改密码</el-dropdown-item>
              <el-dropdown-item divided @click="doLogout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </template>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getCurrentUser, clearAuth } from '@/utils/authSession'
import { getHeaderMenus } from '@/utils/navigationPermissions'

const props = defineProps({
  tags: { type: Array, default: () => [] },
})

const router = useRouter()
const route = useRoute()
const currentUser = computed(() => getCurrentUser())
const isLoggedIn = computed(() => {
  try {
    const token = localStorage.getItem('access_token')
    const user = currentUser.value
    return !!token && !!user
  } catch { return false }
})
const userName = computed(() => (currentUser.value?.displayName || currentUser.value?.username || ''))

const userRole = computed(() => currentUser.value?.role)
const headerMenus = computed(() => getHeaderMenus(userRole.value))

const isActive = (name) => route.name === name

const doLogout = () => {
  clearAuth()
  router.push({ name: 'login' })
}

const goChangePassword = () => {
  router.push({ name: 'change-password' })
}
</script>

<style scoped>
.topbar {
  height: 56px;
  background: linear-gradient(90deg, #1976d2, #1e88e5);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px 0 20px;
}
.topbar .left { display: flex; align-items: center; gap: 16px; }
.logo { font-weight: 700; }
.nav { display: flex; gap: 14px; margin-left: 6px; }
.nav-item { color: #e3f2fd; text-decoration: none; font-size: 14px; }
.nav-item.active, .nav-item:hover { color: #fff; text-decoration: underline; }
.right { display: flex; align-items: center; gap: 8px; }
.tag { padding: 4px 10px; background: rgba(255,255,255,.2); border-radius: 14px; font-size: 12px; }
.user-entry { cursor: pointer; padding: 4px 10px; background: rgba(255,255,255,.2); border-radius: 14px; font-size: 12px; color: #fff; }
.login-link { color: #e3f2fd; text-decoration: none; font-size: 14px; }
.login-link:hover { color: #fff; text-decoration: underline; }
</style>
