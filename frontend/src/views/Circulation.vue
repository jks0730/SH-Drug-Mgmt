<!--
  Circulation.vue — 流通监管入口（角色重定向）
  根据当前用户角色自动跳转至对应功能页面：
  - regulator → /circulation-trace（药品追溯查询）
  - logistics → /circulation-report（流通数据上报）
  - 其他角色 → /（首页）
  保持向后兼容：所有现有 router.push('/circulation') 调用无需修改。
-->
<template>
  <div class="circulation-redirect">
    <p class="redirect-hint">正在跳转…</p>
  </div>
</template>

<script>
import { useRouter } from 'vue-router'
import { onMounted } from 'vue'
import { getCurrentUser } from '@/utils/authSession'

export default {
  name: 'Circulation',
  setup() {
    const router = useRouter()

    onMounted(() => {
      const user = getCurrentUser()
      if (user?.role === 'regulator') {
        router.replace('/circulation-trace')
      } else if (user?.role === 'logistics') {
        router.replace('/circulation-report')
      } else {
        router.replace('/')
      }
    })

    return {}
  }
}
</script>

<style scoped>
.circulation-redirect {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background-color: #f5f7fa;
}

.redirect-hint {
  color: #999;
  font-size: 14px;
}
</style>
