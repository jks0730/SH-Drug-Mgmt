<template>
  <div class="role-dashboard-page">
    <UserHeader :tags="headerTags" />

    <div class="role-dashboard-layout" :class="{ 'no-profile': !profile }">
      <aside class="role-dashboard-sider">
        <div class="sider-title">{{ menuTitle }}</div>
        <button
          v-for="item in menuItems"
          :key="item.key"
          class="menu-item"
          :class="{ active: activeKey === item.key }"
          type="button"
          @click="selectMenu(item)"
        >
          <span class="menu-marker" />
          <span class="menu-label">{{ item.label }}</span>
          <span v-if="item.badge" class="menu-badge">{{ item.badge }}</span>
        </button>
      </aside>

      <main class="role-dashboard-main">
        <section class="dashboard-heading">
          <div>
            <p class="heading-eyebrow">{{ eyebrow }}</p>
            <h1>{{ title }}</h1>
            <p>{{ subtitle }}</p>
          </div>
          <slot name="heading-extra" />
        </section>

        <section v-if="quickActions.length" class="quick-actions">
          <button
            v-for="action in quickActions"
            :key="action.key || action.label"
            class="quick-action"
            type="button"
            @click="runQuickAction(action)"
          >
            <span class="quick-title">{{ action.label }}</span>
            <span v-if="action.caption" class="quick-caption">{{ action.caption }}</span>
          </button>
        </section>

        <slot />
      </main>

      <aside v-if="profile" class="role-dashboard-sidebar">
        <div class="profile-card">
          <div class="profile-head">
            <img v-if="profile.avatar" :src="profile.avatar" alt="avatar" class="avatar" />
            <div v-else class="avatar avatar-fallback">{{ profileInitial }}</div>
            <div class="profile-main">
              <div class="profile-name">{{ profile.name }}</div>
              <div class="profile-role">{{ profile.role }}</div>
            </div>
          </div>
          <div class="profile-rows">
            <div v-for="row in profile.rows" :key="row.label" class="profile-row">
              <span class="profile-key">{{ row.label }}</span>
              <span class="profile-value">{{ row.value || 'N/A' }}</span>
            </div>
            <div v-if="profile.status" class="profile-row">
              <span class="profile-key">状态</span>
              <span class="profile-value status"><i class="status-dot" />{{ profile.status }}</span>
            </div>
          </div>
          <button v-if="profile.actionLabel" type="button" class="profile-action" @click="$emit('profile-action')">
            {{ profile.actionLabel }}
          </button>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import UserHeader from './UserHeader.vue'

const props = defineProps({
  activeKey: { type: String, default: 'dashboard' },
  eyebrow: { type: String, default: '角色工作台' },
  headerTags: { type: Array, default: () => [] },
  menuTitle: { type: String, default: '管理目录' },
  menuItems: { type: Array, default: () => [] },
  profile: { type: Object, default: null },
  quickActions: { type: Array, default: () => [] },
  subtitle: { type: String, default: '' },
  title: { type: String, default: '工作台' }
})

const emit = defineEmits(['update:activeKey', 'select', 'quick-action', 'profile-action'])
const router = useRouter()

const profileInitial = computed(() => props.profile?.name?.slice(0, 1) || '用')

const selectMenu = (item) => {
  if (item.to) {
    router.push(item.to)
    emit('select', item)
    return
  }
  emit('update:activeKey', item.key)
  emit('select', item)
}

const runQuickAction = (action) => {
  if (action.to) {
    router.push(action.to)
    return
  }
  if (action.key) {
    emit('update:activeKey', action.key)
  }
  emit('quick-action', action)
}
</script>

<style scoped>
.role-dashboard-page {
  min-height: 100vh;
  background: #f5f7fa;
}

.role-dashboard-layout {
  width: min(1380px, calc(100% - 32px));
  margin: 16px auto 24px;
  display: grid;
  grid-template-columns: 208px minmax(0, 1fr) 300px;
  gap: 16px;
  align-items: start;
}

.role-dashboard-layout.no-profile {
  grid-template-columns: 208px minmax(0, 1fr);
}

.role-dashboard-sider,
.profile-card,
.dashboard-heading,
.quick-actions {
  background: #fff;
  border: 1px solid #e8edf5;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}

.role-dashboard-sider {
  position: sticky;
  top: 72px;
  padding: 12px;
}

.sider-title {
  padding: 10px 8px;
  color: #606266;
  font-weight: 700;
}

.menu-item {
  width: 100%;
  min-height: 42px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: #303133;
  cursor: pointer;
  display: grid;
  grid-template-columns: 8px 1fr auto;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  text-align: left;
}

.menu-item:hover {
  background: #f0f6ff;
}

.menu-item.active {
  background: #ecf5ff;
  color: #1d63ed;
  font-weight: 700;
}

.menu-marker {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: #c0c4cc;
}

.menu-item.active .menu-marker {
  background: #1d63ed;
}

.menu-label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.menu-badge {
  min-width: 22px;
  padding: 2px 7px;
  border-radius: 999px;
  background: #eef2ff;
  color: #1d63ed;
  font-size: 12px;
  text-align: center;
}

.role-dashboard-main {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dashboard-heading {
  min-height: 96px;
  padding: 18px 20px;
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
}

.heading-eyebrow {
  margin: 0 0 6px;
  color: #6b7280;
  font-size: 13px;
}

.dashboard-heading h1 {
  margin: 0;
  color: #1f2937;
  font-size: 22px;
  line-height: 1.3;
  font-weight: 750;
}

.dashboard-heading p:last-child {
  margin: 8px 0 0;
  color: #6b7280;
  font-size: 14px;
}

.quick-actions {
  padding: 12px;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.quick-action {
  min-height: 72px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #fbfcff;
  color: #1f2937;
  cursor: pointer;
  padding: 12px;
  text-align: left;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 5px;
}

.quick-action:hover {
  border-color: #93c5fd;
  background: #f3f8ff;
}

.quick-title {
  font-size: 14px;
  font-weight: 700;
}

.quick-caption {
  color: #6b7280;
  font-size: 12px;
  line-height: 1.35;
}

.role-dashboard-sidebar {
  position: sticky;
  top: 72px;
}

.profile-card {
  padding: 16px;
}

.profile-head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}

.avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  object-fit: cover;
  flex: 0 0 auto;
}

.avatar-fallback {
  background: #eaf2ff;
  color: #1d63ed;
  display: grid;
  place-items: center;
  font-weight: 700;
}

.profile-name {
  font-size: 18px;
  font-weight: 700;
  color: #1f2937;
}

.profile-role {
  margin-top: 2px;
  font-size: 12px;
  color: #1d63ed;
}

.profile-rows {
  padding-top: 10px;
}

.profile-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px dashed #eee;
}

.profile-row:last-child {
  border-bottom: none;
}

.profile-key {
  color: #909399;
  font-size: 13px;
}

.profile-value {
  color: #303133;
  font-size: 14px;
  text-align: right;
  min-width: 0;
  overflow-wrap: anywhere;
}

.status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #22c55e;
}

.profile-action {
  width: 100%;
  height: 36px;
  margin-top: 12px;
  border: 1px solid #d9e8ff;
  border-radius: 6px;
  background: #f3f8ff;
  color: #1d63ed;
  cursor: pointer;
}

:deep(.cards-row) {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

:deep(.cards-row .full) {
  grid-column: 1 / span 2;
}

:deep(.panel) {
  border-radius: 8px;
}

:deep(.panel .el-card__body) {
  padding: 14px;
}

:deep(.panel-head) {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}

:deep(.kpis),
:deep(.stats-tiles) {
  display: grid;
  gap: 12px;
  margin: 8px 0 12px;
}

:deep(.kpis) {
  grid-template-columns: repeat(3, 1fr);
}

:deep(.stats-tiles) {
  grid-template-columns: repeat(4, 1fr);
}

:deep(.kpi),
:deep(.tile) {
  background: #f7f9fc;
  border-radius: 8px;
  padding: 10px;
  text-align: center;
}

:deep(.kpi-title),
:deep(.tile .label) {
  color: #909399;
  font-size: 13px;
}

:deep(.kpi-value),
:deep(.tile .num) {
  font-size: 22px;
  font-weight: 750;
  color: #1f2d3d;
}

:deep(.table-mini) {
  margin-top: 4px;
  border: 1px solid #f0f0f0;
  border-radius: 8px;
  overflow: hidden;
}

:deep(.table-row) {
  display: grid;
  grid-template-columns: 2fr 1.2fr 1fr 1fr .8fr;
  gap: 8px;
  padding: 10px 12px;
  border-top: 1px solid #f5f5f5;
  align-items: center;
}

:deep(.table-head) {
  background: #fafafa;
  font-weight: 700;
}

:deep(.dot) {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
}

:deep(.dot-warn) { background: #e6a23c; }
:deep(.dot-info) { background: #409eff; }
:deep(.dot-success) { background: #67c23a; }

:deep(.grid2) {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

:deep(.list) {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

:deep(.list-item) {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  background: #fdfdff;
  border: 1px solid #f1f2f6;
  border-radius: 8px;
  padding: 12px;
}

:deep(.item-title) {
  font-weight: 700;
}

:deep(.item-desc),
:deep(.item-date) {
  color: #909399;
  font-size: 12px;
}

:deep(.item-desc) {
  margin-top: 4px;
}

:deep(.chart-box) {
  height: 260px;
  width: 100%;
}

@media (max-width: 1280px) {
  .role-dashboard-layout,
  .role-dashboard-layout.no-profile {
    grid-template-columns: 208px minmax(0, 1fr);
  }

  .role-dashboard-sidebar {
    grid-column: 1 / span 2;
    position: static;
  }

  :deep(.cards-row) {
    grid-template-columns: 1fr;
  }

  :deep(.cards-row .full) {
    grid-column: 1;
  }
}

@media (max-width: 900px) {
  .role-dashboard-layout,
  .role-dashboard-layout.no-profile {
    width: min(100% - 20px, 720px);
    grid-template-columns: 1fr;
  }

  .role-dashboard-sider,
  .role-dashboard-sidebar {
    position: static;
  }

  .role-dashboard-sidebar {
    grid-column: 1;
  }

  .quick-actions {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  :deep(.grid2),
  :deep(.kpis),
  :deep(.stats-tiles) {
    grid-template-columns: 1fr;
  }
}
</style>
