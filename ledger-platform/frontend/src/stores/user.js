import { defineStore } from 'pinia'
import { api } from '../api'

function flattenMenus(nodes) {
  const out = []
  for (const n of nodes || []) {
    out.push(n)
    out.push(...flattenMenus(n.children))
  }
  return out
}

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('access_token') || '',
    profile: JSON.parse(localStorage.getItem('user_profile') || 'null'),
    myMenus: [],
    routeKey: 0,
  }),
  getters: {
    isLogin: (s) => !!s.token,
    isAdmin: (s) => !!s.profile && (s.profile.is_superuser || s.profile.role === 'admin'),
    canEdit: (s) => !!s.profile && (s.profile.is_superuser || ['admin', 'editor'].includes(s.profile.role)),
    roleLabel: (s) => s.profile?.role_display || '',
    mustSetPassword: (s) => !!s.profile && !!s.profile.must_set_password,
  },
  actions: {
    setLogin(data) {
      this.token = data.access
      localStorage.setItem('access_token', data.access)
      localStorage.setItem('refresh_token', data.refresh)
      this.profile = data.user
      localStorage.setItem('user_profile', JSON.stringify(data.user))
    },
    async refreshProfile() {
      try {
        this.profile = await api.me()
        localStorage.setItem('user_profile', JSON.stringify(this.profile))
      } catch (e) { /* 拦截器已处理 */ }
    },
    async loadMenus() {
      try {
        const data = await api.myMenus()
        this.myMenus = data.menus || data
      } catch (e) { /* 拦截器已处理 */ }
    },
    menuPerm(path) {
      const flat = flattenMenus(this.myMenus)
      const menu = flat.find(m => m.path === path || (m.component === 'placeholder' && path.startsWith(m.path)))
      return menu?.perms || { can_view: false, can_create: false, can_edit: false, can_delete: false }
    },
    async logout() {
      try { await api.logout() } catch (e) { /* 登录态已失效时直接清理本地 */ }
      this.clearLocal()
    },
    clearLocal() {
      this.token = ''
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('user_profile')
      this.profile = null
      this.myMenus = []
    },
    refreshPage() {
      this.routeKey += 1
    },
  },
})
