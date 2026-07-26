<template>
  <RoleDashboardLayout
    v-model:active-key="activeMenu"
    :header-tags="['监管用户']"
    menu-title="监管工作台"
    eyebrow="监管用户"
    title="监管分析仪表盘"
    subtitle="统一查看监管概览、企业监控、合规报告与药品流通追溯入口。"
    :menu-items="menuItems"
    :quick-actions="quickActions"
    :profile="profile"
    @profile-action="editProfile"
  >
    <section class="cards-row">
      <el-card class="panel">
        <div class="panel-head">
          <span>智能监管中心</span>
          <el-button size="small" type="primary">新建任务</el-button>
        </div>
        <div class="kpis">
          <div class="kpi">
            <div class="kpi-title">待处理事件</div>
            <div class="kpi-value">1</div>
          </div>
          <div class="kpi">
            <div class="kpi-title">进行中核查</div>
            <div class="kpi-value">2</div>
          </div>
          <div class="kpi">
            <div class="kpi-title">资源使用率</div>
            <div class="kpi-value">7%</div>
          </div>
        </div>
        <div class="table-mini">
          <div class="table-row table-head">
            <span>任务</span><span>状态</span><span>责任人</span><span>时长</span><span>操作</span>
          </div>
          <div class="table-row">
            <span>冷链温度核查</span><span><em class="dot dot-warn"></em>待处理</span><span>—</span><span>—</span><a href="#">详情</a>
          </div>
          <div class="table-row">
            <span>企业资质审查</span><span><em class="dot dot-info"></em>进行中</span><span>王磊</span><span>2小时</span><a href="#">详情</a>
          </div>
          <div class="table-row">
            <span>台账抽查</span><span><em class="dot dot-success"></em>已完成</span><span>张敏</span><span>30分钟</span><a href="#">详情</a>
          </div>
        </div>
      </el-card>

      <el-card class="panel">
        <div class="panel-head">
          <span>基础数据管理</span>
          <div class="panel-actions">
            <el-button size="small" plain>导出报表</el-button>
            <el-button size="small" type="primary">同步数据</el-button>
          </div>
        </div>
        <div class="stats-tiles">
          <div class="tile"><div class="num">5,26</div><div class="label">药品总量</div></div>
          <div class="tile"><div class="num">24</div><div class="label">管理企业</div></div>
          <div class="tile"><div class="num">18</div><div class="label">监管用户</div></div>
          <div class="tile"><div class="num">3.51</div><div class="label">日均处理</div></div>
        </div>
      </el-card>
    </section>

    <section class="cards-row">
      <el-card class="panel full">
        <div class="panel-head">
          <span>药品流通监控</span>
          <el-input class="search" placeholder="输入药品名称/批次号" size="small" clearable />
          <el-button size="small" type="primary">查询</el-button>
        </div>
        <div class="grid2">
          <div class="list">
            <div class="list-item">
              <div>
                <div class="item-title">异常告警 #AL202510016</div>
                <div class="item-desc">配送温度异常，需核查冷链日志</div>
              </div>
              <div class="item-date">2025-10-26</div>
            </div>
            <div class="list-item">
              <div>
                <div class="item-title">抽检任务 #QC202500280</div>
                <div class="item-desc">重点批次：ZX-2025-10，抽检覆盖三仓</div>
              </div>
              <div class="item-date">2025-10-24</div>
            </div>
            <div class="list-item">
              <div>
                <div class="item-title">异常上报 #AR202509782</div>
                <div class="item-desc">仓内摄像头遮挡，AI可见性降低</div>
              </div>
              <div class="item-date">2025-10-23</div>
            </div>
            <div class="list-item">
              <div>
                <div class="item-title">日常巡检 #RC202501056</div>
                <div class="item-desc">重点检查：冷库门禁与温湿度传感器</div>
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
  </RoleDashboardLayout>
</template>

<script>
import * as echarts from 'echarts'
import RoleDashboardLayout from '../component/RoleDashboardLayout.vue'
import { getCurrentUser } from '@/utils/authSession'
import { getDashboardMenus } from '@/utils/navigationPermissions'

export default {
  name: 'RegulatorUser',
  components: { RoleDashboardLayout },
  data() {
    return {
      activeMenu: getDashboardMenus('regulator')[0]?.key || 'overview',
      chart: null,
      quickActions: [
        { label: '企业监控', caption: '查看企业风险与资质', to: { name: 'enterprise-monitor' } },
        { label: '合规报告', caption: '生成库存与流通报告', to: { name: 'compliance-report' } },
        { label: '药品追溯', caption: '查询批次流通链路', to: { name: 'circulation' } },
        { label: '监管分析', caption: '查看监管指标', to: { name: 'analysis' } }
      ],
      fallbackUser: {
        name: '监管用户',
        role: '市级药监所',
        id: 'N/A',
        phone: 'N/A',
        org: '药品监管机构',
        registeredAt: ''
      }
    }
  },
  computed: {
    menuItems() {
      return getDashboardMenus('regulator')
    },
    profile() {
      const currentUser = getCurrentUser() || {}
      return {
        name: currentUser.displayName || currentUser.username || this.fallbackUser.name,
        role: currentUser.company_name || currentUser.tenant_name || this.fallbackUser.role,
        avatar: currentUser.avatar,
        status: '在线',
        actionLabel: '编辑信息',
        rows: [
          { label: '用户ID', value: currentUser.id || this.fallbackUser.id },
          { label: '联系电话', value: currentUser.phone || this.fallbackUser.phone },
          { label: '所属单位', value: currentUser.company_name || currentUser.tenant_name || this.fallbackUser.org },
          { label: '注册时间', value: this.formatDate(currentUser.created_at) || this.fallbackUser.registeredAt }
        ]
      }
    }
  },
  mounted() {
    const el = this.$refs.donutRef
    if (!el) return
    this.chart = echarts.init(el)
    this.chart.setOption({
      tooltip: { trigger: 'item' },
      legend: { top: 'bottom' },
      series: [
        {
          name: '告警类型',
          type: 'pie',
          radius: ['45%', '70%'],
          itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
          label: { show: false },
          labelLine: { show: false },
          data: [
            { value: 335, name: '温度异常' },
            { value: 310, name: '资质预警' },
            { value: 234, name: '台账异常' },
            { value: 135, name: '流通异常' },
            { value: 154, name: '其他' }
          ]
        }
      ]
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
    editProfile() {
      this.$message && this.$message.info('编辑信息功能待实现')
    },
    formatDate(value) {
      if (!value) return ''
      return new Date(value).toLocaleDateString('zh-CN')
    }
  }
}
</script>

<style scoped>
.search {
  max-width: 220px;
}
</style>
