<template>
  <RoleDashboardLayout
    v-model:active-key="activeMenu"
    :header-tags="headerTags"
    menu-title="药店工作台"
    eyebrow="药店用户"
    title="药店运营仪表盘"
    subtitle="集中查看供应信息、库存状态、订单协同与就近供应商入口。"
    :menu-items="menuItems"
    :quick-actions="quickActions"
  >
    <div v-if="activeMenu === 'supply'">
      <SupplierList />
    </div>

    <div v-else-if="activeMenu === 'dashboard'">
      <section class="cards-row">
        <el-card class="panel">
          <div class="panel-head">
            <span>智能管理中心</span>
            <el-button size="small">新增任务</el-button>
          </div>
          <div class="kpis">
            <div class="kpi">
              <div class="kpi-title">待分配任务</div>
              <div class="kpi-value">1</div>
            </div>
            <div class="kpi">
              <div class="kpi-title">进行中任务</div>
              <div class="kpi-value">2</div>
            </div>
            <div class="kpi">
              <div class="kpi-title">资源使用率</div>
              <div class="kpi-value">7%</div>
            </div>
          </div>
          <div class="table-mini">
            <div class="table-row table-head">
              <span>调度任务</span><span>任务状态</span><span>负责人</span><span>预计用时</span><span>操作</span>
            </div>
            <div class="table-row">
              <span>到货上架</span><span><em class="dot dot-warn"></em>待分配</span><span>—</span><span>—</span><a href="#">详情</a>
            </div>
            <div class="table-row">
              <span>药品库存盘点</span><span><em class="dot dot-info"></em>进行中</span><span>王磊</span><span>2小时</span><a href="#">详情</a>
            </div>
            <div class="table-row">
              <span>用户信息核验</span><span><em class="dot dot-success"></em>已完成</span><span>张敏</span><span>30分钟</span><a href="#">详情</a>
            </div>
          </div>
        </el-card>

        <el-card class="panel">
          <div class="panel-head">
            <span>链路链管理</span>
            <div class="panel-actions">
              <el-button size="small" plain>导出数据</el-button>
              <el-button size="small" type="primary">同步链路</el-button>
            </div>
          </div>
          <div class="stats-tiles">
            <div class="tile"><div class="num">5,26</div><div class="label">药品总量</div></div>
            <div class="tile"><div class="num">24</div><div class="label">管理仓库</div></div>
            <div class="tile"><div class="num">18</div><div class="label">关联药厂</div></div>
            <div class="tile"><div class="num">3.51</div><div class="label">日均周转</div></div>
          </div>
        </el-card>
      </section>

      <section class="cards-row">
        <el-card class="panel full">
          <div class="panel-head">
            <span>商品监测管理</span>
            <el-input class="search" placeholder="输入药品名称/批次号" size="small" clearable />
            <el-button size="small" type="primary">查询</el-button>
          </div>
          <div class="grid2">
            <div class="list">
              <div class="list-item">
                <div>
                  <div class="item-title">药品批号 #YP202501016</div>
                  <div class="item-desc">异常事件：配送路径异常 - 来自第三仓库</div>
                </div>
                <div class="item-date">2025-10-26</div>
              </div>
              <div class="list-item">
                <div>
                  <div class="item-title">药品批号 #YP202500280</div>
                  <div class="item-desc">企业地址：上海静安药品分厂</div>
                </div>
                <div class="item-date">2025-10-24</div>
              </div>
              <div class="list-item">
                <div>
                  <div class="item-title">药品批号 #YP202509782</div>
                  <div class="item-desc">异常事件：冷链监控温度报警（原因：余热）</div>
                </div>
                <div class="item-date">2025-10-23</div>
              </div>
              <div class="list-item">
                <div>
                  <div class="item-title">药品批号 #YP202501056</div>
                  <div class="item-desc">库存预警：低库存提醒 阈值: 80</div>
                </div>
                <div class="item-date">2025-10-22</div>
              </div>
            </div>
            <div class="chart">
              <div ref="donutRef" class="chart-box"></div>
            </div>
          </div>
        </el-card>
      </section>
    </div>

    <div v-else>
      <el-card class="panel">
        <el-empty description="该功能模块正在开发中..." />
      </el-card>
    </div>
  </RoleDashboardLayout>
</template>

<script>
import * as echarts from 'echarts'
import RoleDashboardLayout from '../component/RoleDashboardLayout.vue'
import SupplierList from '../component/SupplierList.vue'
import { getDashboardMenus } from '@/utils/navigationPermissions'

export default {
  name: 'PharmacyUser',
  components: {
    RoleDashboardLayout,
    SupplierList
  },
  data() {
    return {
      chart: null,
      headerTags: ['药店用户'],
      activeMenu: getDashboardMenus('pharmacy')[0]?.key || 'dashboard',
      quickActions: [
        { key: 'supply', label: '查看供应', caption: '按药品快速筛选供应商' },
        { label: '库存管理', caption: '维护药店库存批次', to: { name: 'inventory' } },
        { label: 'B2B平台', caption: '进入供求交易页面', to: { name: 'b2b' } },
        { label: '就近推荐', caption: '查找附近可供企业', to: { name: 'nearby-suppliers' } }
      ]
    }
  },
  computed: {
    menuItems() {
      return getDashboardMenus('pharmacy')
    },
  },
  mounted() {
    this.$nextTick(() => {
      const el = this.$refs.donutRef
      if (!el) return
      this.chart = echarts.init(el)
      this.chart.setOption({
        tooltip: { trigger: 'item' },
        legend: { top: 'bottom' },
        series: [
          {
            name: '库存品类',
            type: 'pie',
            radius: ['45%', '70%'],
            avoidLabelOverlap: false,
            itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
            label: { show: false, position: 'center' },
            emphasis: { label: { show: true, fontSize: 16, fontWeight: 'bold' } },
            labelLine: { show: false },
            data: [
              { value: 1048, name: '处方药' },
              { value: 735, name: '非处方药' },
              { value: 580, name: '器械耗材' },
              { value: 484, name: '中成药' },
              { value: 300, name: '保健品' },
            ],
          },
        ],
      })
    })
    window.addEventListener('resize', this.resize)
  },
  beforeUnmount() {
    window.removeEventListener('resize', this.resize)
    if (this.chart) {
      this.chart.dispose()
      this.chart = null
    }
  },
  methods: {
    resize() {
      this.chart && this.chart.resize()
    },
  },
}
</script>

<style scoped>
.search { max-width: 220px; }
</style>
