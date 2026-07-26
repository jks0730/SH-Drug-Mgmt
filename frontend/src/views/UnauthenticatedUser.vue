<template>
  <RoleDashboardLayout
    v-model:active-key="activeMenu"
    :header-tags="['未认证用户']"
    menu-title="认证向导"
    eyebrow="未认证用户"
    title="企业认证工作台"
    subtitle="完成企业认证后，即可开通库存、订单、供求协同等对应角色功能。"
    :menu-items="menuItems"
    :quick-actions="quickActions"
    :profile="profile"
  >
    <el-card class="notice-card">
      <div class="warn-icon">!</div>
      <h2 class="title">当前账号尚未完成企业认证</h2>
      <p class="subtitle">请先提交企业基础信息与资质材料，审核通过后系统会自动开通对应角色工作台。</p>
      <div class="notice-actions">
        <el-button type="primary" size="large" @click="goToEnterpriseAuth">立即前往认证</el-button>
        <el-button size="large" @click="goToChangePassword">修改密码</el-button>
      </div>
      <p class="support">如需帮助，请联系平台管理员或拨打 400-000-0000。</p>
    </el-card>
  </RoleDashboardLayout>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import RoleDashboardLayout from '../component/RoleDashboardLayout.vue'
import { getCurrentUser } from '@/utils/authSession'
import { getDashboardMenus } from '@/utils/navigationPermissions'
import { getRoleLabel } from '@/utils/roleLabel'

const router = useRouter()
const activeMenu = ref(getDashboardMenus('unauth')[0]?.key || 'certification')
const currentUser = computed(() => getCurrentUser() || {})

const menuItems = getDashboardMenus('unauth')

const quickActions = [
  { label: '企业认证', caption: '提交企业资料与角色申请', to: { name: 'enterprise-auth' } },
  { label: '修改密码', caption: '维护当前账号安全', to: { name: 'change-password' } },
  { label: '返回首页', caption: '查看平台公开信息', to: { name: 'home' } },
  { key: 'certification', label: '认证说明', caption: '查看当前账号状态' }
]

const profile = computed(() => ({
  name: currentUser.value.displayName || currentUser.value.username || '未认证用户',
  role: getRoleLabel(currentUser.value.role) || '未认证用户',
  avatar: currentUser.value.avatar,
  status: '待认证',
  rows: [
    { label: '用户ID', value: currentUser.value.id },
    { label: '联系电话', value: currentUser.value.phone },
    { label: '邮箱', value: currentUser.value.email },
    { label: '注册时间', value: formatDate(currentUser.value.created_at) }
  ]
}))

const goToEnterpriseAuth = () => {
  if (!currentUser.value?.id) {
    router.push({ name: 'login', query: { redirect: '/enterprise-auth' } })
    return
  }
  router.push({ name: 'enterprise-auth' })
}

const goToChangePassword = () => {
  if (!currentUser.value?.id) {
    router.push({ name: 'login', query: { redirect: '/change-password' } })
    return
  }
  router.push({ name: 'change-password' })
}

function formatDate(value) {
  if (!value) return ''
  return new Date(value).toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.notice-card {
  border-radius: 8px;
  text-align: center;
}

.notice-card :deep(.el-card__body) {
  padding: 56px 40px;
}

.warn-icon {
  width: 76px;
  height: 76px;
  margin: 0 auto 22px;
  border-radius: 50%;
  background: rgba(251, 140, 0, 0.12);
  color: #fb8c00;
  font-size: 42px;
  font-weight: 750;
  line-height: 76px;
}

.title {
  margin: 0 0 12px;
  color: #1f2937;
  font-size: 26px;
}

.subtitle {
  margin: 0 auto 28px;
  max-width: 560px;
  color: #6b7280;
  font-size: 15px;
  line-height: 1.7;
}

.notice-actions {
  display: flex;
  justify-content: center;
  gap: 12px;
  flex-wrap: wrap;
}

.support {
  margin: 18px 0 0;
  color: #9ca3af;
  font-size: 14px;
}
</style>
