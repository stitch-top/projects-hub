import axios from 'axios'
import router from '../router'

const http = axios.create({
  baseURL: '/api',
  timeout: 20000,
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

http.interceptors.response.use(
  (resp) => resp.config?.responseType === 'blob' ? resp : resp.data,
  async (error) => {
    const status = error.response?.status
    if (status === 401) {
      const refresh = localStorage.getItem('refresh_token')
      if (refresh && !error.config._retry) {
        error.config._retry = true
        try {
          const { data } = await axios.post('/api/auth/refresh/', { refresh })
          localStorage.setItem('access_token', data.access)
          // 同步更新 Pinia 中的响应式 token，避免刷新后 isLogin 误判
          import('../main.js').then(({ pinia }) => {
            const store = pinia._s.get('user')
            if (store) store.token = data.access
          }).catch(() => {})
          error.config.headers.Authorization = `Bearer ${data.access}`
          return http(error.config)
        } catch (e) {
          clearAndRedirect()
        }
      } else {
        clearAndRedirect()
      }
    }
    return Promise.reject(error)
  },
)

function clearAndRedirect() {
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  if (router.currentRoute.value.path !== '/login') router.push('/login')
}

/** 把导出的 xlsx blob 保存为本地文件，文件名取响应的 Content-Disposition。 */
export function downloadExcel(blob, fallback = '导出.xlsx') {
  let name = fallback
  const cd = blob.headers?.['content-disposition'] || ''
  const m = cd.match(/filename\*=UTF-8''([^;]+)/i)
  if (m) { try { name = decodeURIComponent(m[1]) } catch (e) {} }
  const url = URL.createObjectURL(blob.data ?? blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export const api = {
  login: (username, password) => http.post('/auth/login/', { username, password }),
  logout: () => http.post('/auth/logout/'),
  heartbeat: () => http.post('/accounts/heartbeat/'),
  register: (data) => http.post('/accounts/register/', data),
  me: () => http.get('/accounts/me/'),
  profile: () => http.get('/accounts/profile/'),
  updateProfile: (data) => http.put('/accounts/profile/', data),
  changePassword: (data) => http.post('/accounts/change-password/', data),

  setPassword: (data) => http.post('/accounts/set-password/', data),
  users: (params) => http.get('/accounts/users/', { params }),
  persons: (params) => http.get('/accounts/persons/', { params }),
  createPerson: (data) => http.post('/accounts/persons/', data),
  updatePerson: (id, data) => http.put(`/accounts/persons/${id}/`, data),
  deletePerson: (id) => http.delete(`/accounts/persons/${id}/`),
  batchDeletePersons: (ids) => http.post('/accounts/persons/batch-delete/', { ids }),
  createUser: (data) => http.post('/accounts/users/', data),
  updateUserRole: (id, data) => http.post(`/accounts/users/${id}/role/`, data),
  userSessions: (id) => http.get(`/accounts/users/${id}/sessions/`),
  forceOfflineUser: (id) => http.post(`/accounts/users/${id}/force-offline/`),
  resetLoginCount: (id) => http.post(`/accounts/users/${id}/reset-login-count/`),
  resendActivation: (id) => http.post(`/accounts/users/${id}/resend-activation/`),
  deleteUser: (id) => http.delete(`/accounts/users/${id}/`),
  batchDeleteUsers: (ids) => http.post('/accounts/users/batch-delete/', { ids }),
  roles: () => http.get('/accounts/users/roles/'),

  bills: (params) => http.get('/bills/bills/', { params }),
  createBill: (data) => http.post('/bills/bills/', data),
  updateBill: (id, data) => http.put(`/bills/bills/${id}/`, data),
  deleteBill: (id) => http.delete(`/bills/bills/${id}/`),
  batchDeleteBills: (ids) => http.post('/bills/bills/batch-delete/', { ids }),
  batchArchiveBills: (ids, archived) => http.post('/bills/bills/batch-archive/', { ids, archived }),
  archiveYears: () => http.get('/bills/bills/archive-years/'),
  exportBills: (params) => http.get('/bills/bills/export/', { params, responseType: 'blob' }),

  categories: (params) => http.get('/bills/categories/', { params }),
  createCategory: (data) => http.post('/bills/categories/', data),
  updateCategory: (id, data) => http.put(`/bills/categories/${id}/`, data),
  setCategoryActive: (id, active) => http.post(`/bills/categories/${id}/set-active/`, { active }),
  batchSetCategoriesActive: (ids, active) => http.post('/bills/categories/batch-set-active/', { ids, active }),

  channels: (params) => http.get('/bills/channels/', { params }),
  createChannel: (data) => http.post('/bills/channels/', data),
  updateChannel: (id, data) => http.put(`/bills/channels/${id}/`, data),
  setChannelActive: (id, active) => http.post(`/bills/channels/${id}/set-active/`, { active }),
  batchSetChannelsActive: (ids, active) => http.post('/bills/channels/batch-set-active/', { ids, active }),

  dashboard: (params) => http.get('/stats/dashboard/', { params }),
  weekly: (params) => http.get('/stats/weekly/', { params }),
  monthly: (params) => http.get('/stats/monthly/', { params }),
  yearly: (params) => http.get('/stats/yearly/', { params }),
  querySummary: (params) => http.get('/stats/query/', { params }),
  exportStats: (params) => http.get('/stats/export/', { params, responseType: 'blob' }),
  insights: (params) => http.get('/analysis/insights/', { params }),

  myMenus: () => http.get('/menus/my/'),
  menus: () => http.get('/menus/items/'),
  createMenu: (data) => http.post('/menus/items/', data),
  updateMenu: (id, data) => http.put(`/menus/items/${id}/`, data),
  deleteMenu: (id) => http.delete(`/menus/items/${id}/`),
  menuGrants: () => http.get('/menus/items/grants/'),
  saveMenuGrants: (role, items) => http.post('/menus/items/grants/', { role, items }),
}

export default http
