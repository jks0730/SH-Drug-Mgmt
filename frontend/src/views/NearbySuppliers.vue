<template>
  <div class="nearby-suppliers-container">
    <PlatformHeader active-nav="nearby" />

    <!-- 主内容区域 -->
    <div class="main-content">
      <!-- 页面标题 -->
      <div class="page-header">
        <h2>就近供应商推荐</h2>
        <p class="subtitle">在地图上查看药店和供应商位置，搜索药品查找有库存的供应商</p>
      </div>

      <!-- 地图子组件 -->
      <SupplierMap
        :all-suppliers="allSuppliers"
        :my-location="myLocation"
        :search-result="searchResult"
        :pharmacy-icon="pharmacyIcon"
        :supplier-normal-icon="supplierNormalIcon"
        :supplier-matched-icon="supplierMatchedIcon"
      />

      <!-- 筛选器子组件 -->
      <SupplierFilters
        :my-location="myLocation"
        :loading="loading"
        :updating-location="updatingLocation"
        @search="handleSearch"
        @reset="handleReset"
        @update-location="updateMyLocation"
      />

      <!-- 结果列表子组件 -->
      <SupplierList
        v-if="searchResult"
        :search-result="searchResult"
        @reset="handleReset"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { nearbyApi } from '@/api/nearby'
import PlatformHeader from '@/component/PlatformHeader.vue'

import SupplierMap from '@/components/nearby/SupplierMap.vue'
import SupplierFilters from '@/components/nearby/SupplierFilters.vue'
import SupplierList from '@/components/nearby/SupplierList.vue'

// ==================== 共享状态 ====================
const allSuppliers = ref([])
const myLocation = ref(null)
const searchResult = ref(null)
const loading = ref(false)
const updatingLocation = ref(false)

// ==================== 地图图标（父组件定义，传递到 SupplierMap 和图例复用） ====================
const pharmacyIconSvg = '<svg width="40" height="40" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg"><circle cx="20" cy="20" r="15" fill="#ef4444"/><circle cx="20" cy="20" r="10" fill="#fff"/><circle cx="20" cy="20" r="5" fill="#ef4444"/></svg>'
const pharmacyIcon = `data:image/svg+xml;base64,${btoa(pharmacyIconSvg)}`

const supplierNormalSvg = '<svg width="36" height="36" viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg"><circle cx="18" cy="18" r="16" fill="#999999"/><circle cx="18" cy="18" r="10" fill="#fff"/><circle cx="18" cy="18" r="6" fill="#999999"/></svg>'
const supplierNormalIcon = `data:image/svg+xml;base64,${btoa(supplierNormalSvg)}`

const supplierMatchedSvg = '<svg width="36" height="36" viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg"><circle cx="18" cy="18" r="16" fill="#4096ff"/><circle cx="18" cy="18" r="10" fill="#fff"/><circle cx="18" cy="18" r="6" fill="#4096ff"/></svg>'
const supplierMatchedIcon = `data:image/svg+xml;base64,${btoa(supplierMatchedSvg)}`

// ==================== API 数据加载 ====================
const loadMyLocation = async () => {
  try {
    const response = await nearbyApi.getMyLocation()
    if (response.data.success) {
      myLocation.value = response.data.tenant
    }
  } catch (error) {
    ElMessage.warning('获取当前位置失败')
  }
}

const loadAllSuppliers = async () => {
  try {
    const response = await nearbyApi.getAllSuppliers()
    if (response.data.success) {
      allSuppliers.value = response.data.suppliers
      if (response.data.geocode_failed > 0) {
        ElMessage.warning(`已加载 ${allSuppliers.value.length} 个供应商，${response.data.geocode_failed} 个供应商位置获取失败`)
      }
    }
  } catch (error) {
    ElMessage.warning('获取供应商失败')
  }
}

// ==================== 搜索流程 ====================
const handleSearch = async (params) => {
  loading.value = true
  try {
    const response = await nearbyApi.getNearbySuppliers(params)
    if (response.data.success) {
      searchResult.value = response.data

      if (response.data.filtered === 0) {
        ElMessage.info(response.data.message || '未找到符合条件的供应商，请尝试扩大搜索范围')
      } else {
        let msg = `找到 ${response.data.filtered} 个有 ${response.data.drug_name} 库存的供应商`
        if (response.data.geocode_failed > 0) msg += `（${response.data.geocode_failed} 个供应商位置获取失败）`
        ElMessage.success(msg)
      }
    }
  } catch (error) {
    ElMessage.error('搜索失败: ' + (error.response?.data?.message || error.message))
  } finally {
    loading.value = false
  }
}

const handleReset = () => {
  searchResult.value = null
}

// ==================== 位置更新（浏览器地理定位 + API） ====================
const updateMyLocation = async () => {
  if (!navigator.geolocation) {
    ElMessage.error('您的浏览器不支持地理定位功能')
    return
  }

  try {
    updatingLocation.value = true
    ElMessage.info('正在获取您的位置，请允许浏览器访问位置信息...')

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        try {
          const coords = position.coords
          const response = await nearbyApi.updateMyLocation({
            longitude: coords.longitude,
            latitude: coords.latitude
          })

          if (response.data.success) {
            ElMessage.success('位置更新成功')
            await loadMyLocation()
          }
        } catch (error) {
          ElMessage.error('位置更新失败: ' + (error.response?.data?.message || error.message))
        } finally {
          updatingLocation.value = false
        }
      },
      (error) => {
        updatingLocation.value = false
        let errorMsg = '获取位置失败'
        switch (error.code) {
          case error.PERMISSION_DENIED:
            errorMsg = '您拒绝了位置访问请求，请在浏览器设置中允许位置访问'; break
          case error.POSITION_UNAVAILABLE:
            errorMsg = '位置信息不可用，请检查您的设备设置'; break
          case error.TIMEOUT:
            errorMsg = '获取位置超时，请重试'; break
        }
        ElMessage.error(errorMsg)
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
    )
  } catch (error) {
    updatingLocation.value = false
    ElMessage.error('位置更新失败: ' + (error.message || '未知错误'))
  }
}

// ==================== 生命周期 ====================
onMounted(async () => {
  await Promise.all([loadMyLocation(), loadAllSuppliers()])
})
</script>

<style scoped>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

.nearby-suppliers-container {
  min-height: 100vh;
  background-color: #f5f7fa;
  font-family: "Microsoft YaHei", Arial, sans-serif;
  display: flex;
  flex-direction: column;
}

/* 顶部导航栏 */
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

.user-name { white-space: nowrap; }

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
}

.auth-btn:hover { background-color: rgba(26, 115, 232, 0.08); }

.review-btn {
  background-color: #fff7e6;
  color: #b76c00;
  border: 1px solid #f3e5b8;
  padding: 8px 14px;
  border-radius: 4px;
  cursor: pointer;
  margin-right: 10px;
}

.review-btn:hover { background-color: #ffeccc; }

.admin-btn {
  background-color: #f0f5ff;
  color: #1a73e8;
  border: 1px solid #d6e4ff;
  padding: 8px 14px;
  border-radius: 4px;
  cursor: pointer;
  margin-right: 10px;
}

.admin-btn:hover { background-color: #e5edff; }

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

.login-btn:hover { background-color: #0d62d9; }

.dashboard-btn {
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

.dashboard-btn:hover {
  background-color: rgba(26, 115, 232, 0.08);
}

/* 主内容区域 */
.main-content {
  flex: 1;
  width: 100%;
  max-width: 100%;
  margin: 0;
  padding: 20px;
}

.page-header {
  margin-bottom: 20px;
  text-align: center;
}

.page-header h2 {
  font-size: 28px;
  color: #303133;
  margin-bottom: 10px;
}

.subtitle {
  color: #909399;
  font-size: 14px;
}
</style>
