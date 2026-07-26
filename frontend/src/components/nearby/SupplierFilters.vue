<template>
  <el-card class="search-card">
    <div class="search-section">
      <el-form :model="searchForm" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="药品名称" required>
              <el-autocomplete
                v-model="searchForm.drugName"
                :fetch-suggestions="queryDrugSuggestions"
                placeholder="请输入药品名称，如：阿莫西林"
                clearable
                :trigger-on-focus="false"
                @select="handleDrugSelect"
                style="width: 100%"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
                <template #default="{ item }">
                  <div class="drug-suggestion-item">
                    <span class="drug-name">{{ item.value }}</span>
                    <span class="drug-count">{{ item.supplier_count }} 个供应商</span>
                  </div>
                </template>
              </el-autocomplete>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="搜索方式">
              <el-radio-group v-model="searchType">
                <el-radio label="location">使用我的位置</el-radio>
                <el-radio label="address">输入地址</el-radio>
                <el-radio label="coords">输入坐标</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>

        <!-- 地址搜索 -->
        <el-row :gutter="20" v-if="searchType === 'address'">
          <el-col :span="8">
            <el-form-item label="地址">
              <el-input
                v-model="searchForm.address"
                placeholder="请输入详细地址，如：北京市朝阳区望京SOHO"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="4">
            <el-form-item label="城市">
              <el-input
                v-model="searchForm.city"
                placeholder="北京市"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>

        <!-- 坐标搜索 -->
        <el-row :gutter="20" v-if="searchType === 'coords'">
          <el-col :span="6">
            <el-form-item label="经度">
              <el-input-number
                v-model="searchForm.longitude"
                :precision="6"
                :step="0.000001"
                placeholder="116.470697"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="纬度">
              <el-input-number
                v-model="searchForm.latitude"
                :precision="6"
                :step="0.000001"
                placeholder="40.000565"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <!-- 搜索参数 -->
        <el-row :gutter="20">
          <el-col :span="6">
            <el-form-item label="搜索半径">
              <el-select v-model="searchForm.maxDistance" placeholder="选择搜索半径">
                <el-option label="不限制" :value="null" />
                <el-option label="10公里" :value="10000" />
                <el-option label="30公里" :value="30000" />
                <el-option label="50公里" :value="50000" />
                <el-option label="100公里" :value="100000" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="显示数量">
              <el-input-number
                v-model="searchForm.limit"
                :min="1"
                :max="50"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="距离计算">
              <el-switch
                v-model="searchForm.useApi"
                active-text="驾车距离"
                inactive-text="直线距离"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row>
          <el-col :span="24">
            <el-form-item>
              <el-button type="primary" @click="handleSearch" :loading="loading">
                <el-icon><Search /></el-icon> 搜索供应商
              </el-button>
              <el-button @click="handleReset">重置</el-button>
              <el-button
                v-if="searchType === 'location'"
                @click="$emit('update-location')"
                :loading="updatingLocation"
              >
                <el-icon><Location /></el-icon> 更新我的位置
              </el-button>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </div>

    <!-- 我的位置信息 -->
    <div v-if="myLocation && searchType === 'location'" class="my-location-info">
      <el-alert type="info" :closable="false">
        <template #title>
          <div class="location-info-content">
            <span><strong>我的位置：</strong>{{ myLocation.name }}</span>
            <span style="margin-left: 20px;">
              <strong>地址：</strong>{{ myLocation.address }}
            </span>
            <span v-if="myLocation.has_location" style="margin-left: 20px;">
              <strong>坐标：</strong>({{ myLocation.longitude }}, {{ myLocation.latitude }})
            </span>
          </div>
        </template>
      </el-alert>
    </div>
  </el-card>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Location } from '@element-plus/icons-vue'
import { nearbyApi } from '@/api/nearby'

const props = defineProps({
  myLocation: {
    type: Object,
    default: null
  },
  loading: {
    type: Boolean,
    default: false
  },
  updatingLocation: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['search', 'reset', 'update-location'])

// 内部搜索类型与表单状态
const searchType = ref('location')

const searchForm = reactive({
  drugName: '',
  address: '',
  city: '',
  longitude: null,
  latitude: null,
  maxDistance: 50000,
  limit: 10,
  useApi: false
})

/**
 * 构建 API 请求参数，校验后通过 search 事件提交给父组件
 */
const handleSearch = () => {
  // 验证药品名称
  if (!searchForm.drugName || searchForm.drugName.trim() === '') {
    ElMessage.warning('请输入药品名称')
    return
  }

  const params = {
    drug_name: searchForm.drugName.trim(),
    max_distance: searchForm.maxDistance,
    limit: searchForm.limit,
    use_api: searchForm.useApi
  }

  if (searchType.value === 'location') {
    if (!props.myLocation?.has_location) {
      ElMessage.warning('请先设置您的位置')
      return
    }
    params.longitude = props.myLocation.longitude
    params.latitude = props.myLocation.latitude
  } else if (searchType.value === 'address') {
    if (!searchForm.address) {
      ElMessage.warning('请输入地址')
      return
    }
    params.address = searchForm.address
    params.city = searchForm.city
  } else if (searchType.value === 'coords') {
    if (!searchForm.longitude || !searchForm.latitude) {
      ElMessage.warning('请输入经纬度')
      return
    }
    params.longitude = searchForm.longitude
    params.latitude = searchForm.latitude
  }

  emit('search', params)
}

const handleReset = () => {
  searchForm.drugName = ''
  searchForm.address = ''
  searchForm.city = ''
  searchForm.longitude = null
  searchForm.latitude = null
  searchForm.maxDistance = 50000
  searchForm.limit = 10
  searchForm.useApi = false
  emit('reset')
}

/**
 * 查询药品候选项（用于 el-autocomplete 下拉框）
 */
const queryDrugSuggestions = async (queryString, callback) => {
  if (!queryString || queryString.trim() === '') {
    callback([])
    return
  }

  try {
    const response = await nearbyApi.getDrugSuggestions(queryString.trim(), 10)
    if (response.data.success) {
      const suggestions = response.data.drugs.map(drug => ({
        value: drug.generic_name,
        supplier_count: drug.supplier_count,
        brand_name: drug.brand_name,
        specification: drug.specification
      }))
      callback(suggestions)
    } else {
      callback([])
    }
  } catch (error) {
    ElMessage.warning('获取药品候选项失败')
    callback([])
  }
}

const handleDrugSelect = (item) => {
  // 预留：可在选择药品后自动触发搜索
}
</script>

<style scoped>
.search-card {
  margin-bottom: 20px;
}

.search-section {
  margin-bottom: 20px;
}

.my-location-info {
  margin-top: 20px;
}

.location-info-content {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}

/* 药品候选项样式 */
.drug-suggestion-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.drug-name {
  flex: 1;
  color: #303133;
  font-size: 14px;
}

.drug-count {
  color: #909399;
  font-size: 12px;
  margin-left: 10px;
}
</style>
