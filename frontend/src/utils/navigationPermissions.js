const ROLE_ORDER = ['unauth', 'pharmacy', 'supplier', 'logistics', 'regulator', 'admin']

const ROLE_LABELS = {
  unauth: '未认证用户',
  pharmacy: '药店用户',
  supplier: '供应商用户',
  logistics: '物流用户',
  regulator: '监管用户',
  admin: '系统管理员',
}

const MENU_ITEMS = [
  { key: 'home', label: '首页', routeName: 'home', roles: ROLE_ORDER },
  { key: 'inventory', label: '库存管理', routeName: 'inventory', roles: ['pharmacy', 'supplier', 'admin', 'unauth'] },
  { key: 'nearby', label: '就近推荐', routeName: 'nearby-suppliers', roles: ['pharmacy', 'admin'] },
  { key: 'b2b', label: 'B2B供求平台', routeName: 'b2b', roles: ['pharmacy', 'supplier', 'admin', 'unauth'] },
  { key: 'circulation', label: '流通监管', routeName: 'circulation', roles: ['logistics', 'regulator', 'admin'] },
  { key: 'analysis', label: '监管分析', routeName: 'analysis', roles: ['regulator', 'admin'] },
  { key: 'service', label: '智能调度', routeName: 'service', roles: ['logistics', 'admin'] },
  { key: 'logistics-orders', label: '订单查看', routeName: 'logistics-orders', roles: ['logistics', 'admin'] },
  { key: 'compliance', label: '合规分析报告', routeName: 'compliance-report', roles: ['regulator', 'admin'] },
]

const DASHBOARD_MENU_ITEMS = {
  pharmacy: [
    { key: 'dashboard', label: '首页概览', roles: ['pharmacy'] },
    { key: 'supply', label: '查看供应信息', roles: ['pharmacy'] },
    { key: 'inventory', label: '库存管理', roles: ['pharmacy'], to: { name: 'inventory' } },
    { key: 'orders', label: '订单管理', roles: ['pharmacy'] },
    { key: 'nearby', label: '就近供应商', roles: ['pharmacy'], to: { name: 'nearby-suppliers' } },
  ],
  supplier: [
    { key: 'orders', label: '订单管理', roles: ['supplier'] },
    { key: 'supply', label: '供应信息管理', roles: ['supplier'] },
    { key: 'inventory', label: '药品库存管理', roles: ['supplier'] },
    { key: 'logistics', label: '物流管理', roles: ['supplier'] },
    { key: 'analysis', label: '业绩分析', roles: ['supplier'] },
  ],
  logistics: [
    { key: 'orders', label: '订单管理', roles: ['logistics'] },
    { key: 'tracking', label: '在途监控', roles: ['logistics'] },
    { key: 'equipment', label: '冷链设备', roles: ['logistics'] },
    { key: 'route', label: '路线规划', roles: ['logistics'], to: { name: 'service' } },
  ],
  regulator: [
    { key: 'overview', label: '监管概览', roles: ['regulator'] },
    { key: 'monitor', label: '企业监控中心', roles: ['regulator'], to: { name: 'enterprise-monitor' } },
    { key: 'compliance', label: '合规分析报告', roles: ['regulator'], to: { name: 'compliance-report' } },
    { key: 'warnings', label: '异常预警', roles: ['regulator'] },
    { key: 'enterprise', label: '企业监管', roles: ['regulator'] },
    { key: 'circulation', label: '药品流通追溯', roles: ['regulator'], to: { name: 'circulation' } },
  ],
  unauth: [
    { key: 'certification', label: '认证引导', roles: ['unauth'] },
    { key: 'enterprise-auth', label: '提交企业认证', roles: ['unauth'], to: { name: 'enterprise-auth' } },
    { key: 'change-password', label: '修改密码', roles: ['unauth'], to: { name: 'change-password' } },
    { key: 'home', label: '返回首页', roles: ['unauth'], to: { name: 'home' } },
  ],
}

const canAccessMenu = (role, item) => {
  const normalizedRole = role || 'unauth'
  return item.roles.includes(normalizedRole)
}

const ROLE_DASHBOARD_NAV = {
  pharmacy: { key: 'role-dashboard', label: '药店工作台', routeName: 'pharmacy' },
  supplier: { key: 'role-dashboard', label: '供应商工作台', routeName: 'supplier' },
  logistics: { key: 'role-dashboard', label: '物流工作台', routeName: 'logistics' },
  regulator: { key: 'role-dashboard', label: '监管工作台', routeName: 'regulator' },
  unauth: { key: 'role-dashboard', label: '认证工作台', routeName: 'unauth' },
  admin: { key: 'role-dashboard', label: '用户管理', routeName: 'admin-users' },
}

const getHeaderMenus = (role) => {
  const normalizedRole = role || 'unauth'
  const menus = MENU_ITEMS.filter((item) => canAccessMenu(normalizedRole, item))
  const dashboard = ROLE_DASHBOARD_NAV[normalizedRole]
  if (!dashboard) return menus

  const homeIndex = menus.findIndex((item) => item.key === 'home')
  if (homeIndex >= 0) {
    return [
      ...menus.slice(0, homeIndex + 1),
      dashboard,
      ...menus.slice(homeIndex + 1),
    ]
  }
  return [dashboard, ...menus]
}

const getDashboardMenus = (role) => DASHBOARD_MENU_ITEMS[role || 'unauth'] || []

const getRoleLabel = (role) => ROLE_LABELS[role || 'unauth'] || '未认证用户'

export {
  DASHBOARD_MENU_ITEMS,
  MENU_ITEMS,
  ROLE_LABELS,
  canAccessMenu,
  getDashboardMenus,
  getHeaderMenus,
  getRoleLabel,
}
