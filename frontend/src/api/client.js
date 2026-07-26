import axios from 'axios'
import { ElMessage } from 'element-plus'
import { getToken, clearAuth } from '@/utils/authSession'

const apiClient = axios.create({
	baseURL: '',
	timeout: 10000,
	headers: {
		'Content-Type': 'application/json'
	}
})

apiClient.interceptors.request.use(
	(config) => {
		const legacyToken = localStorage.getItem('token')
		const token = getToken() || legacyToken
		if (token) {
			config.headers.Authorization = `Bearer ${token}`
		}
		return config
	},
	(error) => Promise.reject(error)
)

apiClient.interceptors.response.use(
	(response) => {
		response.data = normalizePayload(response.data, response.status)
		if (response.data.success === false) {
			const error = new Error(response.data.msg || response.data.message || '请求失败')
			error.response = response
			ElMessage.error(error.message)
			return Promise.reject(error)
		}
		return response
	},
	(error) => {
		const status = error.response?.status
		if (error.response) {
			error.response.data = normalizePayload(error.response.data, status)
		}
		if (error.response?.status === 401) {
			clearAuth()
			localStorage.removeItem('token')
			localStorage.removeItem('refreshToken')
			localStorage.removeItem('user')
			if (typeof window !== 'undefined') {
				window.location.href = '/login'
			}
		} else {
			const message = error.response?.data?.msg || error.response?.data?.message || error.message || '请求失败'
			ElMessage.error(message)
		}
		return Promise.reject(error)
	}
)

function normalizePayload(payload, status = 200) {
	const isObject = payload !== null && typeof payload === 'object'
	const hasStandardSuccess = isObject && typeof payload.success === 'boolean'
	const success = hasStandardSuccess ? payload.success : status >= 200 && status < 400
	const msg = isObject
		? (payload.msg || payload.message || payload.error || (success ? '操作成功' : '操作失败'))
		: (success ? '操作成功' : '操作失败')
	const data = isObject && Object.prototype.hasOwnProperty.call(payload, 'data')
		? payload.data
		: payload

	if (Array.isArray(data)) {
		const result = [...data]
		result.success = success
		result.msg = msg
		result.message = msg
		result.data = data
		return result
	}

	if (data !== null && typeof data === 'object') {
		return {
			...data,
			success,
			msg,
			message: msg,
			data
		}
	}

	return {
		success,
		msg,
		message: msg,
		data
	}
}

export default apiClient
