<template>
  <RoleDashboardLayout
    v-model:active-key="activeMenu"
    :header-tags="['供应商用户']"
    menu-title="供应商控制台"
    eyebrow="供应商用户"
    title="供应协同仪表盘"
    subtitle="统一管理供应信息、销售订单、库存批次和物流协作。"
    :menu-items="menuItems"
    :quick-actions="quickActions"
    :profile="profile"
    @profile-action="editProfile"
  >
    <div v-if="activeMenu==='supply'">
      <SupplyInfoManagement />
    </div>

    <div v-else-if="activeMenu==='inventory'">
      <el-card class="panel">
        <div class="tabs">
          <div class="tab" :class="{active: activeTab==='list'}" @click="activeTab='list'">库存列表</div>
          <div class="tab" :class="{active: activeTab==='create'}" @click="activeTab='create'">新增库存</div>
        </div>

        <div v-if="activeTab==='list'" class="list-pane">
          <div class="toolbar">
            <el-input v-model="q" size="small" placeholder="搜索药品..." clearable class="search" />
            <el-select v-model="status" size="small" class="filter" placeholder="全部状态">
              <el-option label="全部" value="" />
              <el-option label="合格" value="ok" />
              <el-option label="待检" value="pending" />
            </el-select>
            <el-select v-model="category" size="small" class="filter" placeholder="全部药品">
              <el-option label="全部药品" value="" />
              <el-option label="阿莫西林胶囊" value="amox" />
              <el-option label="布洛芬片" value="ibu" />
              <el-option label="连花清瘟胶囊" value="lhqw" />
            </el-select>
          </div>

          <el-table :data="filteredData" size="small" class="table" border>
            <el-table-column prop="name" label="商品名称" min-width="180" />
            <el-table-column prop="batch" label="批号" width="120" />
            <el-table-column prop="mfg" label="生产日期" width="120" />
            <el-table-column prop="exp" label="有效期" width="120" />
            <el-table-column prop="stock" label="库存数量" width="100" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag type="success" v-if="row.status==='ok'">合格</el-tag>
                <el-tag type="warning" v-else>待检</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="140">
              <template #default>
                <el-link type="primary" :underline="false">编辑</el-link>
                <el-divider direction="vertical" />
                <el-link type="danger" :underline="false">删除</el-link>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <div v-else class="create-pane">
          <el-form :model="form" label-width="86px" size="small" class="form">
            <el-form-item label="商品名称">
              <el-input v-model="form.name" />
            </el-form-item>
            <el-form-item label="批号">
              <el-input v-model="form.batch" />
            </el-form-item>
            <el-form-item label="生产日期">
              <el-date-picker v-model="form.mfg" type="date" placeholder="选择日期" />
            </el-form-item>
            <el-form-item label="有效期">
              <el-date-picker v-model="form.exp" type="date" placeholder="选择日期" />
            </el-form-item>
            <el-form-item label="库存数量">
              <el-input-number v-model="form.stock" :min="0" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary">保存</el-button>
              <el-button @click="activeTab='list'">取消</el-button>
            </el-form-item>
          </el-form>
        </div>
      </el-card>
    </div>

    <div v-else-if="activeMenu==='orders'">
      <SupplierOrderManagement />
    </div>

    <div v-else>
      <el-card class="panel">
        <el-empty description="该功能模块正在开发中..." />
      </el-card>
    </div>
  </RoleDashboardLayout>
</template>

<script>
import RoleDashboardLayout from '../component/RoleDashboardLayout.vue'
import SupplyInfoManagement from '../component/SupplyInfoManagement.vue'
import SupplierOrderManagement from '../component/SupplierOrderManagement.vue'
import { getCurrentUser } from '@/utils/authSession'
import { getDashboardMenus } from '@/utils/navigationPermissions'

export default {
  name: 'SupplierUser',
  components: {
    RoleDashboardLayout,
    SupplyInfoManagement,
    SupplierOrderManagement
  },
  data() {
    return {
      activeMenu: getDashboardMenus('supplier')[0]?.key || 'orders',
      activeTab: 'list',
      q: '',
      status: '',
      category: '',
      form: { name: '', batch: '', mfg: '', exp: '', stock: 0 },
      quickActions: [
        { key: 'orders', label: '订单管理', caption: '处理采购方订单' },
        { key: 'supply', label: '发布供应', caption: '维护可供药品信息' },
        { key: 'inventory', label: '库存批次', caption: '新增或查看库存' },
        { label: 'B2B平台', caption: '查看市场供需', to: { name: 'b2b' } }
      ],
      rows: [
        { name: '阿莫西林胶囊', batch: '国药准字H20000001', mfg: '2023-05-01', exp: '2025-04-30', stock: '1,200盒', status: 'ok' },
        { name: '布洛芬片', batch: '国药准字H20000002', mfg: '2023-06-15', exp: '2025-06-14', stock: '850盒', status: 'ok' },
        { name: '连花清瘟胶囊', batch: '国药准字Z20000063', mfg: '2023-04-10', exp: '2025-04-09', stock: '320盒', status: 'pending' },
      ],
    }
  },
  computed: {
    menuItems() {
      return getDashboardMenus('supplier')
    },
    profile() {
      const currentUser = getCurrentUser() || {}
      return {
        name: currentUser.displayName || currentUser.username || '供应商用户',
        role: currentUser.company_name || currentUser.tenant_name || '供应商企业',
        avatar: currentUser.avatar,
        status: '在线',
        actionLabel: '编辑信息',
        rows: [
          { label: '用户ID', value: currentUser.id },
          { label: '联系电话', value: currentUser.phone },
          { label: '所属单位', value: currentUser.company_name || currentUser.tenant_name },
          { label: '注册时间', value: this.formatDate(currentUser.created_at) }
        ]
      }
    },
    filteredData() {
      return this.rows.filter(r =>
        (!this.q || r.name.includes(this.q)) &&
        (!this.status || r.status === this.status) &&
        (!this.category || (this.category==='amox' && r.name.includes('阿莫') || this.category==='ibu' && r.name.includes('布洛芬') || this.category==='lhqw' && r.name.includes('连花清瘟')))
      )
    },
  },
  methods: {
    editProfile() { this.$message && this.$message.info('编辑信息功能待实现') },
    formatDate(value) {
      if (!value) return ''
      return new Date(value).toLocaleDateString('zh-CN')
    },
  },
}
</script>

<style scoped>
.tabs { display: flex; gap: 12px; border-bottom: 1px solid #f0f0f0; margin-bottom: 12px; }
.tab { padding: 8px 12px; cursor: pointer; color: #606266; border-bottom: 2px solid transparent; }
.tab.active { color: #409eff; border-color: #409eff; font-weight: 600; }
.toolbar { display: flex; gap: 8px; margin-bottom: 10px; }
.search { width: 260px; }
.filter { width: 140px; }
.table { background: #fff; }

.create-pane .form { max-width: 520px; }
</style>
