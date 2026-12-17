<template>
  <div class="fill-page" style="height:100%">
    <div class="page-card" style="flex:1 1 auto;display:flex;flex-direction:column;min-height:0">
      <h3 class="page-title">账号授权</h3>
      <div class="filter-bar">
        <el-input v-model="keyword" placeholder="搜索账号" clearable style="width:180px" @keyup.enter="load" />
        <el-button type="primary" @click="load">查询</el-button>
        <el-button @click="resetFilter">重置</el-button>
        <el-button v-if="canCreate" type="success" @click="openCreate">新建账号</el-button>
      </div>
      <div v-if="canRemove" class="batch-bar">
        <span class="batch-tip">已选 {{ selected.length }} 个账号</span>
        <el-button type="danger" plain :disabled="!selected.length" :loading="deleting" @click="batchRemove">批量删除</el-button>
      </div>
      <div class="table-fill"><el-table ref="tableRef" :data="rows" row-key="id" size="small" border height="100%" v-loading="loading"
        @selection-change="v => selected = v">
        <el-table-column v-if="canRemove" type="selection" width="44" />
        <el-table-column prop="username" label="账号" min-width="130" show-overflow-tooltip />
        <el-table-column prop="role_display" label="角色" min-width="115" align="center">
          <template #default="{ row }"><el-tag :type="roleTag(row.role)" size="small">{{ row.role_display }}</el-tag></template>
        </el-table-column>
        <el-table-column label="状态" min-width="85" align="center">
          <template #default="{ row }"><el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'停用' }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="login_count" label="登录次数" min-width="100" align="center" />
        <el-table-column prop="last_login_at" label="最近登录" min-width="175">
          <template #default="{ row }">{{ row.last_login_at || '-' }}</template>
        </el-table-column>
        <el-table-column prop="last_login_ip" label="最近IP" min-width="135">
          <template #default="{ row }">{{ row.last_login_ip || '-' }}</template>
        </el-table-column>
        <el-table-column label="在线" min-width="80" align="center">
          <template #default="{ row }"><el-tag :type="row.is_online?'success':'info'" size="small">{{ row.is_online?'在线':'离线' }}</el-tag></template>
        </el-table-column>
        <el-table-column label="激活码" min-width="165">
          <template #default="{ row }">
            <template v-if="row.must_set_password">
              <el-tag type="warning" size="small" class="code-tag" @click="copyCode(row.activation_code)">{{ row.activation_code }}</el-tag>
            </template>
            <el-tag v-else type="success" size="small">已自行设密</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="330" fixed="right" class-name="op-cell">
          <template #default="{ row }">
            <el-button v-if="canUpdate" link type="primary" @click="openRole(row)" :disabled="row.is_superuser">授权</el-button>
            <el-button link type="info" @click="openSessions(row)">记录</el-button>
            <el-button v-if="canUpdate" link type="warning" @click="forceOffline(row)" :disabled="row.is_superuser || !row.is_online">下线</el-button>
            <el-button v-if="canUpdate" link type="primary" @click="resetCount(row)" :disabled="row.login_count <= 0">清零</el-button>
            <el-button v-if="canUpdate" link type="warning" @click="resend(row)" :disabled="!row.must_set_password || row.is_superuser">重发</el-button>
            <el-button v-if="canRemove" link type="danger" @click="remove(row)" :disabled="row.is_superuser || isSelf(row)" :title="isSelf(row)?'不能删除当前登录账号':''">删除</el-button>
          </template>
        </el-table-column>
      </el-table></div>
      <el-pagination style="margin-top:14px;justify-content:flex-end;flex-shrink:0" layout="total, prev, pager, next"
        :total="total" v-model:current-page="page" @current-change="load" />
    </div>

    <el-dialog v-model="createDialog" title="新建账号" width="440px">
      <el-alert type="info" :closable="false" show-icon style="margin-bottom:16px;text-align:left">
        无需设置密码。创建后系统会生成一次性激活码，请将激活码发给该用户，由其首次登录时自行设置密码。人员档案请到「人员管理」补充。
      </el-alert>
      <el-form ref="createRef" :model="createForm" :rules="createRules" label-width="80px">
        <el-form-item label="账号" prop="username"><el-input v-model="createForm.username" /></el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="createForm.role" style="width:100%">
            <el-option v-for="r in roleOptions" :key="r.value" :label="r.label" :value="r.value" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer><el-button @click="createDialog=false">取消</el-button><el-button type="primary" @click="doCreate">创建</el-button></template>
    </el-dialog>

    <el-dialog v-model="codeDialog" title="账号已创建" width="440px">
      <p class="tip">请将下方激活码发给该用户，用户凭「账号 + 激活码」首次登录并自行设置密码：</p>
      <el-input :model-value="createdCode" readonly size="large">
        <template #append><el-button @click="copyCode(createdCode)">复制</el-button></template>
      </el-input>
      <p class="tip">激活码仅在用户首次登录前有效，设置密码后立即失效。</p>
      <template #footer><el-button type="primary" @click="codeDialog=false">我已记录</el-button></template>
    </el-dialog>

    <el-dialog v-model="roleDialog" title="账号授权" width="640px">
      <p class="tip">账单操作员：可增删改自己新增的账单与本人统计<br>平台管理员：账号管理、授权、全局统计、全部账单</p>
      <el-form :model="roleForm" label-width="110px">
        <el-form-item label="角色">
          <el-select v-model="roleForm.role" style="width:100%">
            <el-option v-for="r in roleOptions" :key="r.value" :label="r.label" :value="r.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="roleForm.is_active" active-text="启用" inactive-text="停用" />
        </el-form-item>

        <el-divider content-position="left">登录策略（0 或留空表示不限制）</el-divider>
        <el-form-item label="累计登录上限">
          <el-input-number v-model="roleForm.max_login_count" :min="0" style="width:180px" />
          <span class="tip" style="margin-left:10px">达到后禁止登录，可在列表清零</span>
        </el-form-item>
        <el-form-item label="在线会话上限">
          <el-input-number v-model="roleForm.max_concurrent_sessions" :min="0" style="width:180px" />
          <span class="tip" style="margin-left:10px">超过后新登录被拒绝</span>
        </el-form-item>
        <el-form-item label="单点登录">
          <el-switch v-model="roleForm.single_session" active-text="新登录挤掉旧会话" />
        </el-form-item>
        <el-form-item label="允许登录时段">
          <el-time-picker v-model="roleForm.allowed_login_start" value-format="HH:mm:ss" placeholder="开始（不限）" style="width:160px" />
          <span style="margin:0 8px">至</span>
          <el-time-picker v-model="roleForm.allowed_login_end" value-format="HH:mm:ss" placeholder="结束（不限）" style="width:160px" />
        </el-form-item>
        <el-form-item label="IP白名单">
          <el-input v-model="roleForm.ip_whitelist" type="textarea" :rows="2" placeholder="例：127.0.0.1, 192.168.1.0/24；留空不限" />
        </el-form-item>
        <el-form-item label="IP黑名单">
          <el-input v-model="roleForm.ip_blacklist" type="textarea" :rows="2" placeholder="例：10.0.0.5, 172.16.0.0/12；留空不限" />
        </el-form-item>
      </el-form>
      <template #footer><el-button @click="roleDialog=false">取消</el-button><el-button type="primary" @click="doRole">保存</el-button></template>
    </el-dialog>

    <el-dialog v-model="sessionDialog" :title="`登录记录 - ${sessionUser || ''}`" width="1120px">
      <el-table :data="sessionRows" size="small" border height="380">
        <el-table-column prop="ip" label="登录IP" width="130" />
        <el-table-column prop="user_agent" label="客户端" min-width="300">
          <template #default="{ row }">
            <div style="white-space:normal;word-break:break-all;line-height:1.5">{{ row.user_agent || '-' }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="login_at" label="登录时间" width="170" />
        <el-table-column prop="last_seen_at" label="最后活跃" width="170" />
        <el-table-column label="退出时间" width="170">
          <template #default="{ row }">{{ row.logout_at || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }"><el-tag :type="row.is_online?'success':'info'" size="small">{{ row.is_online?'在线':'离线' }}</el-tag></template>
        </el-table-column>
      </el-table>
      <template #footer><el-button @click="sessionDialog=false">关闭</el-button></template>
    </el-dialog>

  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const route = useRoute()
const isSelf = (row) => !!store.profile && row.id === store.profile.id
// 按钮显隐严格按角色授权；菜单未加载时给管理员兜底全权限
const myPerm = computed(() => store.menuPerm(route.path))
const fallbackAdmin = computed(() => !store.myMenus.length && store.isAdmin)
const canCreate = computed(() => myPerm.value.can_create || fallbackAdmin.value)
const canUpdate = computed(() => myPerm.value.can_edit || fallbackAdmin.value)
const canRemove = computed(() => myPerm.value.can_delete || fallbackAdmin.value)
const rows = ref([]), total = ref(0), page = ref(1), keyword = ref(''), loading = ref(false)
const deleting = ref(false)
const selected = ref([])
const tableRef = ref(null)
function clearSelection() { tableRef.value?.clearSelection(); selected.value = [] }
const roleOptions = ref([])
function roleTag(role) { return role === 'admin' ? 'danger' : 'warning' }

async function load() {
  loading.value = true
  try {
    const res = await api.users({ page: page.value, search: keyword.value || undefined })
    rows.value = res.results; total.value = res.count
  } finally { loading.value = false }
}

function resetFilter() {
  keyword.value = ''; page.value = 1; clearSelection(); load()
}

const createDialog = ref(false)
const createRef = ref(null)
const createForm = reactive({ username: '', role: 'editor' })
const createRules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
}
function openCreate() {
  Object.assign(createForm, { username:'', role:'editor' })
  createDialog.value = true
  nextTick(() => createRef.value?.clearValidate())
}

const codeDialog = ref(false)
const createdCode = ref('')
async function doCreate() {
  const valid = await createRef.value.validate().catch(() => false)
  if (!valid) return
  try {
    const res = await api.createUser(createForm)
    createdCode.value = res.activation_code || ''
    createDialog.value = false
    codeDialog.value = true
    load()
  } catch (e) { ElMessage.error('创建失败：' + JSON.stringify(e.response?.data || {})) }
}

async function batchRemove() {
  if (!selected.value.length) return
  const targets = selected.value.filter(r => !r.is_superuser && !isSelf(r))
  const skipped = selected.value.length - targets.length
  if (!targets.length) {
    ElMessage.warning('所选均为超级管理员或当前登录账号，不能删除')
    return
  }
  let msg = `确定删除选中的 ${targets.length} 个账号？其人员档案、全部账单记录、分类、渠道和登录会话将一并删除，且不可恢复。`
  if (skipped) msg += `\n另有 ${skipped} 个超级管理员或当前登录账号将被跳过。`
  await ElMessageBox.confirm(msg, '批量删除', { type: 'warning' })
  deleting.value = true
  try {
    const res = await api.batchDeleteUsers(targets.map(r => r.id))
    ElMessage.success(res.detail || '已删除')
    clearSelection(); load()
  } catch (e) { ElMessage.error('批量删除失败：' + JSON.stringify(e.response?.data || {})) }
  finally { deleting.value = false }
}

async function copyCode(code) {
  if (!code) return
  try {
    await navigator.clipboard.writeText(code)
    ElMessage.success('激活码已复制')
  } catch (e) { ElMessage.warning('复制失败，请手动选中激活码复制') }
}

async function resend(row) {
  await ElMessageBox.confirm(`确定重新生成「${row.username}」的激活码？旧激活码将立即失效。`, '提示', { type: 'warning' })
  try {
    const res = await api.resendActivation(row.id)
    createdCode.value = res.activation_code || ''
    codeDialog.value = true
    load()
  } catch (e) { ElMessage.error('重发失败：' + JSON.stringify(e.response?.data || {})) }
}

const roleDialog = ref(false)
const roleForm = reactive({
  id: null, role: 'editor', is_active: true,
  max_login_count: 0, max_concurrent_sessions: 0, single_session: false,
  allowed_login_start: null, allowed_login_end: null,
  ip_whitelist: '', ip_blacklist: '',
})
function openRole(row) {
  Object.assign(roleForm, {
    id: row.id, role: row.role, is_active: row.is_active,
    max_login_count: row.max_login_count ?? 0,
    max_concurrent_sessions: row.max_concurrent_sessions ?? 0,
    single_session: !!row.single_session,
    allowed_login_start: row.allowed_login_start || null,
    allowed_login_end: row.allowed_login_end || null,
    ip_whitelist: row.ip_whitelist || '',
    ip_blacklist: row.ip_blacklist || '',
  })
  roleDialog.value = true
}
async function doRole() {
  try {
    await api.updateUserRole(roleForm.id, {
      role: roleForm.role, is_active: roleForm.is_active,
      max_login_count: roleForm.max_login_count,
      max_concurrent_sessions: roleForm.max_concurrent_sessions,
      single_session: roleForm.single_session,
      allowed_login_start: roleForm.allowed_login_start,
      allowed_login_end: roleForm.allowed_login_end,
      ip_whitelist: roleForm.ip_whitelist,
      ip_blacklist: roleForm.ip_blacklist,
    })
    ElMessage.success('授权已更新'); roleDialog.value = false; load()
  } catch (e) { ElMessage.error('更新失败：' + JSON.stringify(e.response?.data || {})) }
}

const sessionDialog = ref(false)
const sessionRows = ref([])
const sessionUser = ref('')
async function openSessions(row) {
  sessionUser.value = row.username
  try {
    const res = await api.userSessions(row.id)
    sessionRows.value = Array.isArray(res) ? res : (res.results || [])
    sessionDialog.value = true
  } catch (e) { ElMessage.error('加载登录记录失败：' + JSON.stringify(e.response?.data || {})) }
}

async function forceOffline(row) {
  await ElMessageBox.confirm(`确定强制下线「${row.username}」？该账号所有设备的登录状态都会立即失效。`, '提示', { type: 'warning' })
  try {
    await api.forceOfflineUser(row.id)
    ElMessage.success('已强制下线'); load()
  } catch (e) { ElMessage.error('操作失败：' + JSON.stringify(e.response?.data || {})) }
}

async function resetCount(row) {
  await ElMessageBox.confirm(`确定清零「${row.username}」的累计登录次数？`, '提示', { type: 'warning' })
  try {
    await api.resetLoginCount(row.id)
    ElMessage.success('已清零'); load()
  } catch (e) { ElMessage.error('操作失败：' + JSON.stringify(e.response?.data || {})) }
}

async function remove(row) {
  await ElMessageBox.confirm(`确定删除账号「${row.username}」？该账号下全部账单记录、分类、渠道和登录会话将一并删除，且不可恢复。`, '警告', { type: 'warning' })
  await api.deleteUser(row.id); ElMessage.success('已删除'); load()
}

onMounted(async () => { roleOptions.value = await api.roles(); load() })
</script>
