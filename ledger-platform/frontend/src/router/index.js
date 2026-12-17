import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'
import MainLayout from '../layouts/MainLayout.vue'

const routes = [
  { path: '/login', name: 'login', component: () => import('../views/Login.vue'), meta: { public: true } },
  { path: '/set-password', name: 'set-password', component: () => import('../views/SetPassword.vue'), meta: { public: true } },
  {
    path: '/',
    component: MainLayout,
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'dashboard', component: () => import('../views/Dashboard.vue'), meta: { title: '首页概览' } },
      { path: 'bills', name: 'bills', component: () => import('../views/Bills.vue'), meta: { title: '账单管理' } },
      { path: 'categories', name: 'categories', component: () => import('../views/Categories.vue'), meta: { title: '账单分类' } },
      { path: 'stats-query', name: 'stats-query', component: () => import('../views/StatsQuery.vue'), meta: { title: '查询统计' } },
      { path: 'stats-weekly', name: 'stats-weekly', component: () => import('../views/WeeklyStats.vue'), meta: { title: '每周汇总' } },
      { path: 'stats-monthly', name: 'stats-monthly', component: () => import('../views/MonthlyStats.vue'), meta: { title: '每月汇总' } },
      { path: 'stats-yearly', name: 'stats-yearly', component: () => import('../views/YearlyStats.vue'), meta: { title: '每年汇总' } },
      { path: 'analysis', name: 'analysis', component: () => import('../views/Analysis.vue'), meta: { title: '消费分析' } },
      { path: 'accounts', name: 'accounts', component: () => import('../views/Accounts.vue'), meta: { title: '账号授权', adminOnly: true } },
      { path: 'persons', name: 'persons', component: () => import('../views/Persons.vue'), meta: { title: '人员管理', adminOnly: true } },
      { path: 'menus', name: 'menus', component: () => import('../views/Menus.vue'), meta: { title: '菜单设计', adminOnly: true } },
      { path: 'role-grants', name: 'role-grants', component: () => import('../views/RoleGrants.vue'), meta: { title: '角色授权', adminOnly: true } },
      { path: 'my-profile', name: 'my-profile', component: () => import('../views/MyProfile.vue'), meta: { title: '我的资料' } },
      { path: 'custom/:code', name: 'custom', component: () => import('../views/CustomPage.vue'), meta: { title: '自定义页面' } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const store = useUserStore()
  if (!store.isLogin && !to.meta.public) {
    next('/login')
    return
  }
  // 设密码页必须有登录态
  if (to.path === '/set-password' && !store.isLogin) {
    next('/login')
    return
  }
  // 未设置初始密码的账号，只能停留在设密码页
  if (store.isLogin && store.mustSetPassword && to.path !== '/set-password') {
    next('/set-password')
    return
  }
  // 已设置密码的账号不允许再访问设密码页
  if (store.isLogin && !store.mustSetPassword && to.path === '/set-password') {
    next('/dashboard')
    return
  }
  if (store.isLogin && !store.mustSetPassword && to.path === '/login') {
    next('/dashboard')
    return
  }
  if (to.meta.adminOnly && !store.isAdmin) {
    next('/dashboard')
    return
  }
  next()
})

export default router
