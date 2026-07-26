import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { createPinia } from 'pinia'

import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import apiClient from '@/api/client'

// 引入提醒通知服务
import { reminderNotificationService } from '@/utils/reminderNotification'

const app = createApp(App)

// 配置 apiClient - 生产环境使用空字符串（nginx代理），开发环境使用完整URL
apiClient.defaults.baseURL = import.meta.env.VITE_API_BASE_URL || (import.meta.env.MODE === 'production' ? '' : 'http://127.0.0.1:5000')

// 设置全局属性
app.config.globalProperties.$http = apiClient

// 使用插件
app.use(createPinia())
app.use(router)
app.use(ElementPlus)

// 启动提醒通知服务
reminderNotificationService.start()

// 最后挂载
app.mount('#app')
