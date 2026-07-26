const ROLE_DASHBOARD_PATHS = {
  pharmacy: '/pharmacy',
  supplier: '/supplier',
  logistics: '/logistics',
  regulator: '/regulator',
  unauth: '/unauth',
  admin: '/admin/users',
}

const ROLE_DASHBOARD_ROUTE_NAMES = {
  pharmacy: 'pharmacy',
  supplier: 'supplier',
  logistics: 'logistics',
  regulator: 'regulator',
  unauth: 'unauth',
  admin: 'admin-users',
}

const ROLE_DASHBOARD_LABELS = {
  pharmacy: '药店工作台',
  supplier: '供应商工作台',
  logistics: '物流工作台',
  regulator: '监管工作台',
  unauth: '认证工作台',
  admin: '用户管理',
}

/** 根据角色返回对应工作台或首页路径 */
export function roleToRoute(role) {
  if (!role) return '/'
  return ROLE_DASHBOARD_PATHS[role] ?? '/'
}

/** 角色是否拥有独立工作台入口 */
export function hasRoleDashboard(role) {
  return Boolean(role && ROLE_DASHBOARD_PATHS[role])
}

/** 工作台导航显示文案 */
export function getRoleDashboardLabel(role) {
  return ROLE_DASHBOARD_LABELS[role] || '我的工作台'
}

/** 工作台对应的路由 name，供 router-link 使用 */
export function getRoleDashboardRouteName(role) {
  return ROLE_DASHBOARD_ROUTE_NAMES[role] || null
}

export default {
  roleToRoute,
  hasRoleDashboard,
  getRoleDashboardLabel,
  getRoleDashboardRouteName,
}
