<template>
  <div class="forgot-page">
    <div class="page-header">
      <h1>找回登录密码</h1>
      <p>通过账号绑定的邮箱或手机号获取验证码，验证码 10 分钟内有效。</p>
    </div>

    <el-card class="card">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="账号" prop="identifier">
          <el-input v-model="form.identifier" placeholder="请输入用户名/邮箱/手机号" />
        </el-form-item>

        <el-form-item label="验证方式" prop="channel">
          <el-radio-group v-model="form.channel">
            <el-radio-button label="email">邮箱</el-radio-button>
            <el-radio-button label="phone">手机号</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item :label="form.channel === 'email' ? '邮箱' : '手机号'" prop="contact">
          <el-input
            v-model="form.contact"
            :placeholder="form.channel === 'email' ? '请输入注册时绑定的邮箱' : '请输入注册时绑定的手机号'"
          />
        </el-form-item>

        <el-form-item label="验证码" prop="code">
          <div class="code-row">
            <el-input v-model="form.code" maxlength="6" placeholder="请输入6位验证码" />
            <el-button :disabled="countdown > 0" :loading="codeLoading" @click="handleSendCode">
              {{ countdown > 0 ? `${countdown}s 后重发` : '获取验证码' }}
            </el-button>
          </div>
          <p v-if="debugCode" class="debug-code">开发环境验证码：{{ debugCode }}</p>
        </el-form-item>

        <el-form-item label="新密码" prop="newPassword">
          <el-input
            v-model="form.newPassword"
            type="password"
            placeholder="至少8位，包含大小写字母和数字"
            show-password
          />
        </el-form-item>

        <el-form-item label="确认新密码" prop="confirmPassword">
          <el-input v-model="form.confirmPassword" type="password" placeholder="请再次输入新密码" show-password />
        </el-form-item>

        <div class="actions">
          <el-button type="primary" :loading="loading" @click="handleSubmit">确认重置</el-button>
          <el-button text type="info" @click="goLogin">返回登录</el-button>
        </div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import { resetPassword, sendResetCode } from '@/api/auth'

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)
const codeLoading = ref(false)
const countdown = ref(0)
const debugCode = ref('')

const form = reactive({
  identifier: '',
  channel: 'email',
  contact: '',
  code: '',
  newPassword: '',
  confirmPassword: ''
})

const emailPattern = /^[\w.-]+@[\w-]+(\.[\w-]+)+$/
const phonePattern = /^\d{6,20}$/

const contactValidator = (rule, value, callback) => {
  if (!value) return callback(new Error('请输入绑定信息'))
  if (form.channel === 'email' && !emailPattern.test(value)) {
    return callback(new Error('邮箱格式不正确'))
  }
  if (form.channel === 'phone' && !phonePattern.test(value)) {
    return callback(new Error('手机号仅支持6-20位数字'))
  }
  callback()
}

const passwordValidator = (rule, value, callback) => {
  const pattern = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}$/
  if (!pattern.test(value || '')) {
    callback(new Error('至少8位，包含大小写字母和数字'))
  } else {
    callback()
  }
}

const confirmValidator = (rule, value, callback) => {
  if (value !== form.newPassword) {
    callback(new Error('两次输入不一致'))
  } else {
    callback()
  }
}

const rules = {
  identifier: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  channel: [{ required: true, message: '请选择验证方式', trigger: 'change' }],
  contact: [{ required: true, validator: contactValidator, trigger: ['blur', 'change'] }],
  code: [
    { required: true, message: '请输入验证码', trigger: 'blur' },
    { min: 6, max: 6, message: '验证码为6位', trigger: 'blur' }
  ],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { validator: passwordValidator, trigger: ['blur', 'change'] }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: confirmValidator, trigger: ['blur', 'change'] }
  ]
}

const startCountdown = () => {
  countdown.value = 60
  const timer = window.setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) {
      window.clearInterval(timer)
    }
  }, 1000)
}

const handleSendCode = async () => {
  if (!formRef.value) return
  try {
    await formRef.value.validateField(['identifier', 'channel', 'contact'])
    codeLoading.value = true
    const data = await sendResetCode({
      identifier: form.identifier,
      channel: form.channel,
      contact: form.contact
    })
    debugCode.value = data.debug_code || ''
    ElMessage.success(data.msg || '验证码已发送')
    startCountdown()
  } catch (error) {
    if (error?.message) ElMessage.error(error.message)
  } finally {
    codeLoading.value = false
  }
}

const handleSubmit = async () => {
  if (!formRef.value) return
  try {
    const valid = await formRef.value.validate()
    if (!valid) return
    loading.value = true
    await resetPassword({
      identifier: form.identifier,
      channel: form.channel,
      contact: form.contact,
      code: form.code,
      newPassword: form.newPassword
    })
    ElMessage.success('密码重置成功，请使用新密码登录')
    router.push({ name: 'login' })
  } catch (error) {
    ElMessage.error(error.message || '密码重置失败')
  } finally {
    loading.value = false
  }
}

const goLogin = () => {
  router.push({ name: 'login' })
}
</script>

<style scoped>
.forgot-page {
  max-width: 600px;
  margin: 40px auto;
  padding: 0 16px 40px;
}

.page-header {
  text-align: center;
  margin-bottom: 24px;
}

.page-header h1 {
  margin: 0 0 8px;
  font-size: 24px;
  color: #1f2d3d;
}

.page-header p {
  margin: 0;
  color: #606266;
}

.card {
  margin-bottom: 24px;
}

.code-row {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 12px;
  width: 100%;
}

.debug-code {
  margin: 8px 0 0;
  color: #909399;
  font-size: 13px;
}

.actions {
  display: flex;
  gap: 12px;
}

@media (max-width: 560px) {
  .code-row {
    grid-template-columns: 1fr;
  }
}
</style>
