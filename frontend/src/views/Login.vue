<template>
  <div class="login-wrapper">
    <header class="header-section">
      <h1>上海药品监管信息平台</h1>
    </header>

    <main class="login-main">
      <section class="login-card">
        <h2 class="login-title">登录账户</h2>

        <el-form ref="loginFormRef" :model="loginForm" :rules="loginRules" class="login-form" @keyup.enter="handleLogin">
          <el-form-item prop="username">
            <el-input
              v-model="loginForm.username"
              placeholder="请输入用户名、手机号或者邮箱"
              size="large"
              prefix-icon="User"
            />
          </el-form-item>

          <el-form-item prop="password">
            <el-input
              v-model="loginForm.password"
              type="password"
              placeholder="请输入密码"
              size="large"
              prefix-icon="Lock"
              show-password
            />
          </el-form-item>

          <div class="login-options">
            <el-checkbox v-model="rememberMe">记住登录状态</el-checkbox>
            <el-link type="primary" class="forgot-link" @click="goToForgotPassword">忘记密码？</el-link>
          </div>

          <el-button type="primary" size="large" class="login-btn" :loading="loading" @click="handleLogin">
            登录系统
          </el-button>
        </el-form>

        <div class="login-footer">
          <span>没有账户？</span>
          <el-link type="primary" @click="goToRegister">立即注册</el-link>
          <el-divider direction="vertical" />
          <el-link type="info" @click="goToGuestMode">游客模式浏览</el-link>
        </div>
      </section>
    </main>

    <footer class="footer-section">
      <p>© 2025 上海市药品监管管理局</p>
    </footer>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { setAuth } from '@/utils/authSession'
import { roleToRoute } from '@/utils/roleRoute'

const router = useRouter()
const authStore = useAuthStore()
const loginFormRef = ref(null)
const loading = ref(false)
const rememberMe = ref(false)

const loginForm = reactive({
  username: '',
  password: ''
})

const loginRules = {
  username: [{ required: true, message: '请输入用户名、手机号或邮箱', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, message: '密码长度不能少于8位', trigger: 'blur' }
  ]
}

const handleLogin = async () => {
  if (!loginFormRef.value) return
  try {
    const valid = await loginFormRef.value.validate()
    if (!valid) return

    loading.value = true
    const data = await authStore.login(loginForm.username, loginForm.password)
    setAuth(data.access_token, data.user)

    ElMessage.success('登录成功')
    const redirect = router.currentRoute.value.query.redirect
    router.push(typeof redirect === 'string' ? redirect : roleToRoute(data.user?.role))
  } catch (error) {
    ElMessage.error(error.response?.data?.msg || error.message || '用户名或密码错误')
  } finally {
    loading.value = false
  }
}

const goToRegister = () => {
  router.push('/register')
}

const goToGuestMode = () => {
  router.push('/')
}

const goToForgotPassword = () => {
  router.push({ name: 'forgot-password' })
}
</script>

<style scoped>
.login-wrapper {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fb;
}

.header-section,
.footer-section {
  background: #fff;
  color: #1f2d3d;
  text-align: center;
  box-shadow: 0 1px 8px rgba(31, 45, 61, 0.08);
}

.header-section {
  padding: 20px;
}

.header-section h1 {
  margin: 0;
  font-size: 28px;
  font-weight: 700;
}

.login-main {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
}

.login-card {
  width: 100%;
  max-width: 480px;
  padding: 36px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 10px 30px rgba(31, 45, 61, 0.12);
}

.login-title {
  margin: 0 0 28px;
  text-align: center;
  font-size: 22px;
  color: #1f2d3d;
}

.login-options {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}

.login-btn {
  width: 100%;
  height: 44px;
}

.login-footer {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 24px;
  color: #606266;
}

.footer-section {
  padding: 14px;
}

.footer-section p {
  margin: 0;
  font-size: 14px;
}

@media (max-width: 560px) {
  .login-card {
    padding: 28px 20px;
  }

  .login-options,
  .login-footer {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
