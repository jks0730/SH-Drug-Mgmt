<template>
  <el-card class="result-card" v-if="searchResult && searchResult.suppliers">
    <template #header>
      <div class="card-header">
        <span>搜索结果 - {{ searchResult.drug_name }}</span>
        <div>
          <el-tag type="success">找到 {{ searchResult.filtered }} 个供应商</el-tag>
          <el-tag v-if="searchResult.geocode_failed > 0" type="warning" style="margin-left: 10px;">
            {{ searchResult.geocode_failed }} 个供应商位置获取失败
          </el-tag>
        </div>
      </div>
    </template>

    <!-- 结果摘要 -->
    <div class="result-summary">
      <el-descriptions :column="4" border size="small">
        <el-descriptions-item label="药品名称">
          <el-tag type="primary">{{ searchResult.drug_name }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="搜索位置">
          {{ searchResult.pharmacy_location.longitude.toFixed(6) }},
          {{ searchResult.pharmacy_location.latitude.toFixed(6) }}
        </el-descriptions-item>
        <el-descriptions-item label="符合条件">
          {{ searchResult.filtered }}
        </el-descriptions-item>
        <el-descriptions-item label="搜索半径">
          {{ searchResult.params.max_distance ?
            (searchResult.params.max_distance / 1000) + 'km' : '不限制' }}
        </el-descriptions-item>
      </el-descriptions>
    </div>

    <!-- 供应商表格 -->
    <div class="suppliers-list" v-if="searchResult.suppliers.length > 0">
      <el-table
        :data="searchResult.suppliers"
        stripe
        style="width: 100%"
        :default-sort="{ prop: 'distance', order: 'ascending' }"
      >
        <el-table-column type="index" label="排名" width="60" />
        <el-table-column prop="name" label="供应商名称" min-width="180" />
        <el-table-column label="药品信息" min-width="200">
          <template #default="{ row }">
            <div v-if="row.inventory && row.inventory.drug_info">
              <div><strong>{{ row.inventory.drug_info.generic_name }}</strong></div>
              <div style="font-size: 12px; color: #666;">
                {{ row.inventory.drug_info.brand_name }} | {{ row.inventory.drug_info.specification }}
              </div>
              <div style="font-size: 12px; color: #999;">
                {{ row.inventory.drug_info.manufacturer }}
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="库存/价格" width="140" align="center">
          <template #default="{ row }">
            <div v-if="row.inventory">
              <el-tag type="success">库存: {{ row.inventory.quantity }}</el-tag>
              <div style="margin-top: 5px; color: #f56c6c; font-weight: bold;">
                ¥{{ row.inventory.unit_price }}
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="distance_text" label="距离" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getDistanceType(row.distance)">
              {{ row.distance_text }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="address" label="地址" min-width="220" />
        <el-table-column prop="contact_person" label="联系人" width="100" />
        <el-table-column prop="contact_phone" label="联系电话" width="130" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="viewSupplierDetail(row)">
              查看详情
            </el-button>
            <el-button size="small" type="success" @click="contactSupplier(row)">
              联系
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 空状态 -->
    <el-empty
      v-if="searchResult.suppliers.length === 0"
      :description="searchResult.message || '未找到符合条件的供应商'"
    >
      <el-button type="primary" @click="$emit('reset')">重新搜索</el-button>
    </el-empty>

    <!-- 供应商详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="供应商详情"
      width="700px"
    >
      <div v-if="currentSupplier">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="供应商名称" :span="2">
            {{ currentSupplier.name }}
          </el-descriptions-item>
          <el-descriptions-item label="类型">
            <el-tag>{{ currentSupplier.type }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="距离">
            <el-tag type="success">{{ currentSupplier.distance_text }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="地址" :span="2">
            {{ currentSupplier.address }}
          </el-descriptions-item>
          <el-descriptions-item label="统一社会信用代码" :span="2">
            {{ currentSupplier.unified_social_credit_code }}
          </el-descriptions-item>
          <el-descriptions-item label="法定代表人">
            {{ currentSupplier.legal_representative }}
          </el-descriptions-item>
          <el-descriptions-item label="联系人">
            {{ currentSupplier.contact_person }}
          </el-descriptions-item>
          <el-descriptions-item label="联系电话">
            {{ currentSupplier.contact_phone }}
          </el-descriptions-item>
          <el-descriptions-item label="联系邮箱">
            {{ currentSupplier.contact_email }}
          </el-descriptions-item>
          <el-descriptions-item label="经营范围" :span="2">
            {{ currentSupplier.business_scope }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 库存信息 -->
        <el-divider>库存信息</el-divider>
        <div v-if="currentSupplier.inventory" class="inventory-info">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="药品通用名">
              {{ currentSupplier.inventory.drug_info?.generic_name }}
            </el-descriptions-item>
            <el-descriptions-item label="商品名">
              {{ currentSupplier.inventory.drug_info?.brand_name }}
            </el-descriptions-item>
            <el-descriptions-item label="规格">
              {{ currentSupplier.inventory.drug_info?.specification }}
            </el-descriptions-item>
            <el-descriptions-item label="生产厂家">
              {{ currentSupplier.inventory.drug_info?.manufacturer }}
            </el-descriptions-item>
            <el-descriptions-item label="库存数量">
              <el-tag type="success" size="large">{{ currentSupplier.inventory.quantity }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="单价">
              <span style="color: #f56c6c; font-size: 18px; font-weight: bold;">
                ¥{{ currentSupplier.inventory.unit_price }}
              </span>
            </el-descriptions-item>
            <el-descriptions-item label="最小订购量">
              {{ currentSupplier.inventory.min_order_quantity }}
            </el-descriptions-item>
            <el-descriptions-item label="有效期至">
              {{ currentSupplier.inventory.valid_until }}
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </div>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessageBox } from 'element-plus'

defineProps({
  searchResult: {
    type: Object,
    default: null
  }
})

defineEmits(['reset'])

// 供应商详情对话框（内部状态）
const detailDialogVisible = ref(false)
const currentSupplier = ref(null)

/** 根据距离获取标签类型 */
const getDistanceType = (distance) => {
  if (distance < 5000) return 'success'
  if (distance < 20000) return 'warning'
  return 'info'
}

/** 查看供应商详情 */
const viewSupplierDetail = (supplier) => {
  currentSupplier.value = supplier
  detailDialogVisible.value = true
}

/** 联系供应商 */
const contactSupplier = (supplier) => {
  ElMessageBox.alert(
    `联系人：${supplier.contact_person}\n电话：${supplier.contact_phone}\n邮箱：${supplier.contact_email}`,
    '联系方式',
    {
      confirmButtonText: '确定',
      type: 'info'
    }
  )
}
</script>

<style scoped>
.result-card {
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.result-summary {
  margin-bottom: 20px;
}

.suppliers-list {
  margin-top: 20px;
}

:deep(.el-table) {
  font-size: 14px;
}

:deep(.el-table th) {
  background-color: #f5f7fa;
}

.inventory-info {
  margin-top: 15px;
}
</style>
