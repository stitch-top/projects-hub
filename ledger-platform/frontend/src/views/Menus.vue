<template>
  <div class="fill-page" style="height:100%">
    <div class="page-card" style="flex:1 1 auto;display:flex;flex-direction:column;min-height:0">
      <h3 class="page-title">菜单设计</h3>
      <p class="tip">在这里新增菜单、设置排序与图标。菜单保存后，管理员在「角色授权」页勾选可见与操作权限，对应用户下次进入平台即可看到新菜单。</p>
      <div class="filter-bar">
        <el-button type="primary" @click="openCreate">新增菜单</el-button>
        <el-button @click="loadAll">刷新</el-button>
        <el-tag type="warning">共 {{ menus.length }} 个菜单</el-tag>
      </div>
      <div class="table-fill"><el-table :data="menus" size="small" border height="100%" row-key="id" default-expand-all>
        <el-table-column prop="title" label="菜单名称" min-width="90" show-overflow-tooltip />
        <el-table-column prop="code" label="编码" min-width="110" show-overflow-tooltip />
        <el-table-column prop="path" label="路由路径" min-width="130" show-overflow-tooltip />
        <el-table-column prop="component" label="对应页面" min-width="100" show-overflow-tooltip />
        <el-table-column prop="icon" label="图标" min-width="90" show-overflow-tooltip />
        <el-table-column prop="sort_order" label="排序" width="56" align="center" />
        <el-table-column prop="is_active" label="状态" width="66" align="center">
          <template #default="{ row }"><el-tag :type="row.is_active?'success':'info'" size="small">{{ row.is_active?'启用':'停用' }}</el-tag></template>
        </el-table-column>
        <el-table-column label="页面类型" width="82" align="center">
          <template #default="{ row }"><el-tag :type="row.is_action_page?'warning':'info'" size="small">{{ row.is_action_page?'可操作':'只读' }}</el-tag></template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right" align="center" class-name="op-cell">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" :disabled="row.code==='menus'" :title="row.code==='menus'?'管理入口，不可删除':''" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table></div>
    </div>

    <el-dialog v-model="dialog" :title="editing ? '编辑菜单' : '新增菜单'" width="560px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="菜单名称" prop="title"><el-input v-model="form.title" placeholder="如：月度对账" /></el-form-item>
        <el-form-item label="菜单编码" prop="code"><el-input v-model="form.code" :disabled="isProtected" placeholder="如：monthly-check（英文唯一）" /></el-form-item>
        <el-form-item label="路由路径" prop="path"><el-input v-model="form.path" placeholder="如 /custom/monthly-check，或选择已有页面自动带出" /></el-form-item>
        <el-form-item label="对应页面">
          <el-select v-model="form.component" style="width:100%" @change="onComponentChange">
            <el-option v-for="c in componentOptions" :key="c.value" :label="c.label" :value="c.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="图标名"><el-input v-model="form.icon" placeholder="Element Plus 图标名，如 Tickets、TrendCharts，可留空" /></el-form-item>
        <el-form-item label="上级菜单">
          <el-select v-model="form.parent" clearable style="width:100%">
            <el-option v-for="m in menus" :key="m.id" :label="m.title" :value="m.id" :disabled="editing && m.id===form.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="排序"><el-input-number v-model="form.sort_order" :min="0" /></el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="form.is_active" :disabled="isProtected" />
          <span v-if="isProtected" style="color:#e6a23c;font-size:12px;margin-left:10px">管理入口不可停用</span>
        </el-form-item>
        <el-form-item label="可操作页面">
          <el-switch v-model="form.is_action_page" />
          <span style="color:#909399;font-size:12px;margin-left:10px">开启后，角色授权页显示新增/编辑/删除权限列；只读展示页面关闭</span>
        </el-form-item>
        <el-form-item label="外部链接"><el-switch v-model="form.is_external" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="form.remark" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialog=false">取消</el-button><el-button type="primary" :loading="saving" @click="save">保存</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const menus = ref([])
const componentOptions = [
  { value: 'placeholder', label: '自定义占位页面' },
  { value: 'dashboard', label: '首页概览 /dashboard' },
  { value: 'bills', label: '账单管理 /bills' },
  { value: 'categories', label: '账单分类 /categories' },
  { value: 'stats-query', label: '查询统计 /stats-query' },
  { value: 'stats-weekly', label: '每周汇总 /stats-weekly' },
  { value: 'stats-monthly', label: '每月汇总 /stats-monthly' },
  { value: 'stats-yearly', label: '每年汇总 /stats-yearly' },
  { value: 'analysis', label: '消费分析 /analysis' },
  { value: 'accounts', label: '账号授权 /accounts' },
  { value: 'persons', label: '人员管理 /persons' },
  { value: 'menus', label: '菜单设计 /menus' },
  { value: 'role-grants', label: '角色授权 /role-grants' },
  { value: 'my-profile', label: '我的资料 /my-profile' },
]

async function loadAll() {
  menus.value = await api.menus()
}

const dialog = ref(false), editing = ref(false), saving = ref(false)
const formRef = ref(null)
// 菜单设计是管理入口，禁止停用/改名/删除，防止把自己锁在门外
const isProtected = computed(() => editing.value && form.code === 'menus')
const form = reactive({ id: null, title: '', code: '', path: '', component: 'placeholder',
  icon: '', parent: null, sort_order: 0, is_active: true, is_external: false,
  is_action_page: false, remark: '' })
const rules = {
  title: [{ required: true, message: '请输入菜单名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入菜单编码', trigger: 'blur' }],
  path: [{ required: true, message: '请输入路由路径', trigger: 'blur' }],
}
function openCreate() {
  editing.value = false
  Object.assign(form, { id: null, title: '', code: '', path: '', component: 'placeholder',
    icon: '', parent: null, sort_order: 0, is_active: true, is_external: false,
    is_action_page: false, remark: '' })
  dialog.value = true
  nextTick(() => formRef.value?.clearValidate())
}
function openEdit(row) {
  editing.value = true
  Object.assign(form, row)
  dialog.value = true
  nextTick(() => formRef.value?.clearValidate())
}
function onComponentChange(v) {
  const opt = componentOptions.find(c => c.value === v)
  if (v !== 'placeholder' && opt) {
    form.path = opt.label.split(' ').pop()
    form.is_external = false
  } else if (v === 'placeholder' && !form.path) {
    form.path = '/custom/new-menu'
  }
}
async function save() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  const payload = { title: form.title, code: form.code, path: form.path,
    component: form.component, icon: form.icon, parent: form.parent || null,
    sort_order: form.sort_order, is_active: form.is_active,
    is_external: form.is_external, is_action_page: form.is_action_page, remark: form.remark }
  try {
    if (editing.value) await api.updateMenu(form.id, payload)
    else await api.createMenu(payload)
    ElMessage.success('菜单已保存'); dialog.value = false; loadAll()
    await store.loadMenus()
  } catch (e) { ElMessage.error('保存失败：' + JSON.stringify(e.response?.data || {})) }
  finally { saving.value = false }
}
async function remove(row) {
  await ElMessageBox.confirm(`确定删除菜单「${row.title}」？其下级菜单也会删除。`, '提示', { type: 'warning' })
  await api.deleteMenu(row.id); ElMessage.success('已删除'); loadAll(); await store.loadMenus()
}

onMounted(loadAll)
</script>

<style scoped>
/* 操作列两个链接按钮排成一行，不被省略号截断 */
:deep(.el-table .op-cell .cell) { white-space: nowrap; padding-left: 6px; padding-right: 6px; }
:deep(.el-table .op-cell .cell .el-button) { margin-left: 2px; }
:deep(.el-table .op-cell .cell .el-button:first-child) { margin-left: 0; }
</style>
