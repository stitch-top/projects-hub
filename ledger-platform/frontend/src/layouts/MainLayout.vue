<template>
  <el-container style="height: 100vh">
    <el-aside :width="collapsed ? '64px' : '220px'" class="aside">
      <div class="logo" @click="$router.push('/dashboard')">
        <span v-if="!collapsed">记账平台</span>
        <span v-else>账</span>
      </div>
      <el-menu
        :default-active="$route.path"
        :collapse="collapsed"
        :collapse-transition="false"
        background-color="#1d2b24"
        text-color="#c8d6ce"
        active-text-color="#4ade80"
        router
        unique-opened
      >
        <template v-for="menu in store.myMenus" :key="menu.id">
          <el-menu-item v-if="!menu.children?.length" :index="menu.path" @click="onMenu(menu)">
            <el-icon><component :is="menu.icon || 'Tickets'" /></el-icon>
            <template #title>{{ menu.title }}</template>
          </el-menu-item>
          <el-sub-menu v-else :index="'sub-' + menu.id" class="tree-submenu">
            <template #title>
              <el-icon><component :is="menu.icon || 'Folder'" /></el-icon>
              <span>{{ menu.title }}</span>
            </template>
            <el-menu-item v-for="child in menu.children" :key="child.id" :index="child.path"
                          class="tree-child" @click="onMenu(child)">
              <el-icon><component :is="child.icon || 'Tickets'" /></el-icon>
              <template #title>{{ child.title }}</template>
            </el-menu-item>
          </el-sub-menu>
        </template>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-left">
          <el-icon class="fold-btn" @click="collapsed = !collapsed"><Fold v-if="!collapsed" /><Expand v-else /></el-icon>
          <span>{{ $route.meta.title || '记账平台' }}</span>
        </div>
        <div class="header-right">
          <el-tooltip content="刷新当前页面" placement="bottom">
            <el-button class="icon-btn" text circle title="刷新当前页面" @click="store.refreshPage()">
              <el-icon><Refresh /></el-icon>
            </el-button>
          </el-tooltip>
          <el-dropdown trigger="click" @command="onUserCommand">
            <div class="user-entry">
              <el-avatar class="header-avatar" :size="34" fit="cover"
                :src="store.profile?.avatar_display || '/static/avatars/avatar-1.svg'">
                {{ surname }}
              </el-avatar>
              <span class="uname">{{ surname }}</span>
              <el-icon class="user-arrow"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">我的资料</el-dropdown-item>
                <el-dropdown-item command="password">修改密码</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="main">
        <div class="main-inner"><router-view :key="store.routeKey" /></div>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import { api } from '../api'

const store = useUserStore()
const router = useRouter()
const collapsed = ref(false)
let heartbeatTimer = null

// 常见复姓：优先按两字姓氏提取，其余按单字姓氏
const COMPOUND_SURNAMES = ['欧阳', '太史', '端木', '上官', '司马', '东方', '独孤', '南宫',
  '万俟', '闻人', '夏侯', '诸葛', '尉迟', '公羊', '赫连', '澹台', '公冶', '宗政', '濮阳',
  '淳于', '单于', '太叔', '申屠', '公孙', '仲孙', '轩辕', '令狐', '宇文', '司徒', '司空',
  '慕容', '长孙', '百里', '呼延', '东郭', '南门', '北宫', '羊舌', '微生', '梁丘', '左丘',
  '东门', '南荣', '公西', '漆雕', '乐正', '壤驷', '公良', '拓跋', '夹谷', '宰父', '谷梁',
  '段干', '百里', '即墨', '西门', '南郭', '北门', '闾丘', '钟离', '颛孙', '公孙']
const surname = computed(() => {
  const name = (store.profile?.real_name || store.profile?.username || '账').trim()
  if (name.length >= 2 && COMPOUND_SURNAMES.includes(name.slice(0, 2))) {
    return name.slice(0, 2)
  }
  return name.slice(0, 1)
})

function onUserCommand(command) {
  if (command === 'profile') {
    router.push('/my-profile')
  } else if (command === 'password') {
    router.push({ path: '/my-profile', query: { tab: 'password' } })
  } else if (command === 'logout') {
    logout()
  }
}

function flattenMenus(nodes) {
  return (nodes || []).flatMap(m => [m, ...flattenMenus(m.children)])
}

onMounted(async () => {
  if (!store.isLogin) return
  // 每 3 分钟上报一次活跃状态，后端 10 分钟无心跳判定离线
  heartbeatTimer = setInterval(() => api.heartbeat().catch(() => {}), 3 * 60 * 1000)
  await store.refreshProfile()
  await store.loadMenus()
  const current = flattenMenus(store.myMenus)
  const activePath = router.currentRoute.value.path
  // 「我的资料」是个人自助页，始终可从头像进入，即使未授予菜单查看权限也不自动跳转踢出
  const selfServicePaths = ['/my-profile']
  if (current.length && !selfServicePaths.includes(activePath)
      && !current.some(m => m.path === activePath)) {
    const first = current.find(m => m.component !== 'placeholder') || current[0]
    if (first) router.push(first.path)
  }
})

function onMenu(menu) {
  if (menu.is_external) {
    window.open(menu.path, '_blank')
  }
}

onUnmounted(() => {
  if (heartbeatTimer) clearInterval(heartbeatTimer)
})

function logout() {
  store.logout()
  router.push('/login')
}
</script>

<style scoped>
.aside { background: #1d2b24; transition: width .2s; overflow-x: hidden; }
.logo { height: 60px; line-height: 60px; text-align: center; color: #fff; font-size: 18px; font-weight: 700; letter-spacing: 1px; cursor: pointer; border-bottom: 1px solid #2f4038; }
.el-menu { border-right: none; }
.header { background: #fff; border-bottom: 1px solid #e4e7ed; display: flex; align-items: center; justify-content: space-between; flex-shrink: 0; }
.header-left { display: flex; align-items: center; gap: 14px; font-size: 16px; font-weight: 600; }
.fold-btn { font-size: 20px; cursor: pointer; }
.header-right { display: flex; align-items: center; gap: 10px; }
.icon-btn { color: #5a6b7d; font-size: 18px; }
.user-entry { display: flex; align-items: center; gap: 8px; cursor: pointer; outline: none; }
.header-avatar { border: 1px solid #d9e6df; background: #4f8cff; }
.uname { color: #5a6b7d; font-size: 14px; }
.user-arrow { color: #909399; font-size: 12px; }
.main { background: #f0f2f5; padding: var(--main-pad, 18px); overflow-y: auto; display: flex; flex-direction: column; }
.main-inner { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; }
</style>

<style>
/* ===== 两级菜单：只保留向右递进的缩进，不显示点连线 ===== */
.aside .tree-submenu > .el-menu--inline {
  margin-left: 18px !important;
  padding-left: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
}
.aside .tree-submenu > .el-menu--inline .tree-child {
  padding-left: 24px !important;
}
.aside .tree-child .el-icon { margin-right: 8px !important; color: #9db3a5; }
.aside .tree-child.is-active .el-icon { color: #4ade80; }
/* 收起侧栏后的浮层保持图标与缩进 */
.el-menu--popup .tree-child { padding-left: 20px !important; }
.el-menu--popup .tree-child .el-icon { margin-right: 8px !important; }

/* 横屏大屏（1920×1080 / 2560×1279）：放大侧栏与顶栏 */
@media (min-width: 1600px) and (min-height: 900px) {
  .aside .logo { height: 72px; line-height: 72px; font-size: 22px; }
  .aside .el-menu-item, .aside .el-sub-menu__title { height: 58px; line-height: 58px; font-size: 17px; }
  .aside .el-menu-item .el-icon, .aside .el-sub-menu__title .el-icon { font-size: 19px; }
  .header.el-header { height: 72px; }
  .header-left { font-size: 20px; }
  .uname, .header-right .el-button { font-size: 16px; }
}

/* 竖屏大屏（备用） */
@media (min-width: 900px) and (max-width: 1280px) and (min-height: 1500px) {
  .aside .logo { height: 78px; line-height: 78px; font-size: 24px; }
  .aside .el-menu-item, .aside .el-sub-menu__title { height: 62px; line-height: 62px; font-size: 17px; }
  .aside .el-menu-item .el-icon, .aside .el-sub-menu__title .el-icon { font-size: 19px; }
  .header.el-header { height: 78px; }
  .header-left { font-size: 21px; }
  .uname, .header-right .el-button { font-size: 16px; }
}
</style>
