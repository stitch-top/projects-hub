<template>
  <div class="fill-page" style="height:100%">
    <div class="page-card" style="flex:1 1 auto;display:flex;flex-direction:column;min-height:0">
      <h3 class="page-title">角色授权</h3>
      <div class="filter-bar">
        <el-radio-group v-model="currentRole" @change="loadGrants">
          <el-radio-button label="admin">平台管理员</el-radio-button>
          <el-radio-button label="editor">账单操作员</el-radio-button>
        </el-radio-group>
        <el-button type="primary" :loading="savingGrants" @click="saveGrants">保存当前角色授权</el-button>
        <span class="tip">勾选「可查看」后该角色的左侧菜单才会显示；未勾选的操作按钮不会出现在页面上。</span>
      </div>
      <div v-if="isAdminRole" class="grant-notice">
        平台管理员默认拥有全部权限，且不可取消；此处如需调整，保存后将自动恢复为全开。
      </div>
      <div v-else class="grant-notice grant-notice-info">
        操作权限（新增 / 编辑 / 删除）依赖「可查看」：取消「可查看」会清空该行的操作权限；勾选任一操作权限会自动补勾「可查看」。
      </div>
      <div class="grant-groups" ref="groupsRef">
        <div class="grant-group grant-readonly">
          <div class="grant-group-title">只读页面 <span>仅需勾选「可查看」，此类页面没有增删改功能</span></div>
          <div class="table-fill"><el-table :data="readonlyRows" size="small" border>
            <el-table-column prop="title" label="菜单" min-width="200" />
            <el-table-column label="可查看" width="110" align="center">
              <template #default="{ row }"><el-checkbox v-model="row.can_view" /></template>
            </el-table-column>
          </el-table></div>
        </div>
        <div class="grant-group grant-action">
          <div class="grant-group-title">可操作页面 <span>可分别勾选查看与新增、编辑、删除权限</span></div>
          <div class="table-fill"><el-table :data="actionRows" size="small" border>
            <el-table-column prop="title" label="菜单" min-width="160" />
            <el-table-column label="可查看" width="90" align="center">
              <template #default="{ row }"><el-checkbox v-model="row.can_view" @change="onViewChange(row)" /></template>
            </el-table-column>
            <el-table-column label="可新增" width="90" align="center">
              <template #default="{ row }"><el-checkbox v-model="row.can_create" :disabled="permDisabled(row, 'can_create')" @change="onOpChange(row)" /></template>
            </el-table-column>
            <el-table-column label="可编辑" width="90" align="center">
              <template #default="{ row }"><el-checkbox v-model="row.can_edit" @change="onOpChange(row)" /></template>
            </el-table-column>
            <el-table-column label="可删除" width="90" align="center">
              <template #default="{ row }"><el-checkbox v-model="row.can_delete" :disabled="permDisabled(row, 'can_delete')" @change="onOpChange(row)" /></template>
            </el-table-column>
          </el-table></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { api } from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const menus = ref([])
const currentRole = ref('admin')
const grantRows = ref([])
const savingGrants = ref(false)
const groupsRef = ref(null)

// 自适应行高：按可用高度与当前内容高度的差值，等比增减单元格 padding，
// 让所有权限行刚好铺满页面、不裁切、无右侧滚动条。算法幂等，可安全重复调用。
async function fitRows() {
  await nextTick()
  const root = groupsRef.value
  if (!root) return
  const rows = root.querySelectorAll('.grant-group .el-table__body tbody tr')
  const cells = root.querySelectorAll('.grant-group .el-table__body td.el-table__cell')
  const ths = root.querySelectorAll('.grant-group .el-table__header th.el-table__cell')
  if (!rows.length || !cells.length) return
  const avail = root.clientHeight
  const rr = root.getBoundingClientRect()
  const lastBottom = rows[rows.length - 1].getBoundingClientRect().bottom
  const contentH = lastBottom - rr.top
  const delta = avail - contentH - 2 // 底部留 2px 余量，避免触发滚动条
  const curPad = parseFloat(getComputedStyle(cells[0]).paddingTop) || 0
  const add = delta / (rows.length * 2) // 增高量分给每行的上下两侧
  const cellPad = Math.max(1, Math.min(20, curPad + add))
  cells.forEach(c => { c.style.padding = cellPad + 'px 0' })
  const curTh = parseFloat(getComputedStyle(ths[0]).paddingTop) || 0
  const thPad = Math.max(1, Math.min(20, curTh + add))
  ths.forEach(c => { c.style.padding = thPad + 'px 0' })
}

// 是否「可操作页面」由菜单设计页的 is_action_page 字段决定（数据驱动），不再前端硬编码
// 首页/查询/汇总/分析等只读展示页面只显示「可查看」列
const readonlyRows = computed(() => grantRows.value.filter(r => !r.is_action_page))
const actionRows = computed(() => grantRows.value.filter(r => r.is_action_page))

const isAdminRole = computed(() => currentRole.value === 'admin')

// 我的资料是本人自助维护页面，只有查看/编辑，没有新增/删除动作，禁用对应勾选框
const NO_CREATE_DELETE = new Set(['my-profile'])
function permDisabled(row, perm) {
  if (!NO_CREATE_DELETE.has(row.component)) return false
  return perm === 'can_create' || perm === 'can_delete'
}

// 操作权限依赖「可查看」：勾选任一操作权限时自动补勾可查看
function onOpChange(row) {
  if (row.can_create || row.can_edit || row.can_delete) row.can_view = true
}

// 取消「可查看」时，清空该行全部操作权限，避免出现"看不见却能改"的脏授权
function onViewChange(row) {
  if (!row.can_view) {
    row.can_create = false
    row.can_edit = false
    row.can_delete = false
  }
}

async function loadGrants() {
  const [list, grants] = await Promise.all([api.menus(), api.menuGrants()])
  menus.value = list
  const rowGrants = grants.filter(g => g.role === currentRole.value)
  grantRows.value = list.map(m => {
    const g = rowGrants.find(x => x.menu === m.id)
    return { id: m.id, title: m.title, component: m.component, is_action_page: !!m.is_action_page,
      can_view: g?.can_view || false,
      can_create: g?.can_create || false, can_edit: g?.can_edit || false,
      can_delete: g?.can_delete || false }
  })
  await fitRows()
}

async function saveGrants() {
  savingGrants.value = true
  try {
    const items = grantRows.value.map(r => ({ menu: r.id, can_view: r.can_view,
      can_create: permDisabled(r, 'can_create') ? false : r.can_create,
      can_edit: r.can_edit,
      can_delete: permDisabled(r, 'can_delete') ? false : r.can_delete }))
    const res = await api.saveMenuGrants(currentRole.value, items)
    // 管理员权限被强制全开 / 无查看权限的操作项被清空时，用后端提示并重新拉取真实授权
    if (res?.admin_locked || res?.cleared_ops) {
      ElMessage.warning(res?.detail || '部分授权已按规则自动调整')
      await loadGrants()
    } else {
      ElMessage.success('授权已保存，对应用户下次进入平台生效')
    }
    await store.loadMenus()
  } catch (e) { ElMessage.error('保存失败：' + JSON.stringify(e.response?.data || {})) }
  finally { savingGrants.value = false }
}

onMounted(() => {
  loadGrants()
  // 窗口尺寸变化时重新铺满，保证任意分辨率下都不裁切、无滚动条
  window.addEventListener('resize', fitRows)
})
onUnmounted(() => {
  window.removeEventListener('resize', fitRows)
})
</script>

<style scoped>
.grant-notice {
  margin: -4px 0 10px;
  padding: 8px 12px;
  border-radius: 4px;
  font-size: 13px;
  line-height: 1.5;
  color: #b88230;
  background: #fdf6ec;
  border: 1px solid #f5dab1;
}
.grant-notice-info {
  color: #4a87c9;
  background: #f0f7ff;
  border-color: #cfe1f5;
}
/* 行高由 fitRows() 按可用高度动态铺满，这里不写死 padding */
</style>
