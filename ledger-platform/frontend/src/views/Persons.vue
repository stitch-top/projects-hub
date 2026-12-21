<template>
  <div class="fill-page" style="height:100%">
    <div class="page-card" style="flex:1 1 auto;display:flex;flex-direction:column;min-height:0">
      <h3 class="page-title">人员管理</h3>
      <p class="tip">人员与账号是同一条记录。这里维护个人基础信息；新增人员会同时创建账号并生成激活码，删除会同步清除账号及其全部账单。</p>
      <div class="filter-bar">
        <el-input v-model="keyword" placeholder="姓名 / 账号 / 毕业院校 / 电子邮箱 / 电话" clearable style="width:360px" @keyup.enter="load" />
        <el-button type="primary" @click="load">查询</el-button>
        <el-button @click="resetFilter">重置</el-button>
        <el-button v-if="canCreate" type="success" @click="openCreate">新增人员</el-button>
        <el-tag type="warning">共 {{ rows.length }} 人</el-tag>
      </div>
      <div v-if="canRemove" class="batch-bar">
        <span class="batch-tip">已选 {{ selected.length }} 人</span>
        <el-button type="danger" plain :disabled="!selected.length" :loading="deleting" @click="batchRemove">批量删除</el-button>
      </div>
      <div class="flat-groups" ref="flatRef"><el-table ref="tableRef" :data="rows" row-key="id" size="small" border v-loading="loading"
        @selection-change="v => selected = v">
        <el-table-column v-if="canRemove" type="selection" width="44" />
        <el-table-column prop="real_name" label="姓名" min-width="80" show-overflow-tooltip>
          <template #default="{ row }">{{ row.real_name || '-' }}</template>
        </el-table-column>
        <el-table-column prop="username" label="账号" min-width="90" show-overflow-tooltip />
        <el-table-column label="性别" min-width="55" align="center">
          <template #default="{ row }">{{ row.gender_display || '-' }}</template>
        </el-table-column>
        <el-table-column label="出生日期" min-width="95" align="center">
          <template #default="{ row }">{{ row.birth_date || '-' }}</template>
        </el-table-column>
        <el-table-column label="民族" min-width="50" align="center">
          <template #default="{ row }">{{ row.ethnicity || '-' }}</template>
        </el-table-column>
        <el-table-column label="毕业院校" min-width="105" show-overflow-tooltip>
          <template #default="{ row }">{{ row.school || '-' }}</template>
        </el-table-column>
        <el-table-column label="主修专业" min-width="105" show-overflow-tooltip>
          <template #default="{ row }">{{ row.major || '-' }}</template>
        </el-table-column>
        <el-table-column label="教育程度" min-width="75" align="center">
          <template #default="{ row }">{{ row.education_display || '-' }}</template>
        </el-table-column>
        <el-table-column label="电子邮箱" min-width="130" show-overflow-tooltip>
          <template #default="{ row }">{{ row.email || '-' }}</template>
        </el-table-column>
        <el-table-column label="电话" min-width="105">
          <template #default="{ row }">{{ row.phone || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" min-width="70" align="center">
          <template #default="{ row }"><el-tag :type="row.is_active?'success':'danger'" size="small">{{ row.is_active?'启用':'停用' }}</el-tag></template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right" align="center" class-name="op-cell">
          <template #default="{ row }">
            <el-button v-if="canUpdate" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button v-if="canRemove" link type="danger" :disabled="row.is_superuser || isSelf(row)" :title="isSelf(row)?'不能删除当前登录账号':''" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table></div>
    </div>

    <!-- 新增人员 -->
    <el-dialog v-model="createDialog" title="新增人员" width="720px" class="person-dialog">
      <el-alert type="info" :closable="false" show-icon style="margin-bottom:12px;text-align:left">
        新增人员会同时创建账号并生成一次性激活码。创建后可在「账号授权」中调整状态和登录策略。
      </el-alert>
      <el-form ref="createRef" :model="createForm" :rules="createRules" label-width="78px">
        <el-row :gutter="14">
          <el-col :span="12"><el-form-item label="账号" prop="username"><el-input v-model="createForm.username" placeholder="登录账号，英文唯一" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="姓名"><el-input v-model="createForm.real_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="性别">
            <el-select v-model="createForm.gender" clearable style="width:100%">
              <el-option v-for="g in genderOptions" :key="g.value" :label="g.label" :value="g.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item label="电话"><el-input v-model="createForm.phone" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="角色">
            <el-select v-model="createForm.role" style="width:100%">
              <el-option v-for="r in roleOptions" :key="r.value" :label="r.label" :value="r.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item label="民族"><el-input v-model="createForm.ethnicity" /></el-form-item></el-col>
          <el-col :span="24"><el-form-item label="籍贯"><el-input v-model="createForm.native_place" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="电子邮箱"><el-input v-model="createForm.email" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="出生日期">
            <el-date-picker v-model="createForm.birth_date" type="date" value-format="YYYY-MM-DD" style="width:100%" />
          </el-form-item></el-col>
          <el-col :span="24"><el-form-item label="毕业院校"><el-input v-model="createForm.school" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="教育程度">
            <el-select v-model="createForm.education_level" clearable style="width:100%">
              <el-option v-for="e in educationOptions" :key="e.value" :label="e.label" :value="e.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item label="主修专业"><el-input v-model="createForm.major" /></el-form-item></el-col>
          <el-col :span="24"><el-form-item label="备注信息"><el-input v-model="createForm.remark" type="textarea" :rows="2" /></el-form-item></el-col>
        </el-row>
      </el-form>
      <template #footer><el-button @click="createDialog=false">取消</el-button><el-button type="primary" :loading="saving" @click="doCreate">创建</el-button></template>
    </el-dialog>

    <!-- 编辑人员 -->
    <el-dialog v-model="editDialog" title="编辑人员档案" width="720px" class="person-dialog">
      <el-form :model="editForm" label-width="78px">
        <el-row :gutter="14">
          <el-col :span="12"><el-form-item label="账号"><el-input :model-value="editForm.username" disabled /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="姓名"><el-input v-model="editForm.real_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="性别">
            <el-select v-model="editForm.gender" clearable style="width:100%">
              <el-option v-for="g in genderOptions" :key="g.value" :label="g.label" :value="g.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item label="电话"><el-input v-model="editForm.phone" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="角色">
            <el-select v-model="editForm.role" style="width:100%" :disabled="editForm.is_superuser">
              <el-option v-for="r in roleOptions" :key="r.value" :label="r.label" :value="r.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item label="民族"><el-input v-model="editForm.ethnicity" /></el-form-item></el-col>
          <el-col :span="24"><el-form-item label="籍贯"><el-input v-model="editForm.native_place" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="电子邮箱"><el-input v-model="editForm.email" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="出生日期">
            <el-date-picker v-model="editForm.birth_date" type="date" value-format="YYYY-MM-DD" style="width:100%" />
          </el-form-item></el-col>
          <el-col :span="24"><el-form-item label="毕业院校"><el-input v-model="editForm.school" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="教育程度">
            <el-select v-model="editForm.education_level" clearable style="width:100%">
              <el-option v-for="e in educationOptions" :key="e.value" :label="e.label" :value="e.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item label="主修专业"><el-input v-model="editForm.major" /></el-form-item></el-col>
          <el-col :span="24"><el-form-item label="备注信息"><el-input v-model="editForm.remark" type="textarea" :rows="2" /></el-form-item></el-col>
        </el-row>
      </el-form>
      <template #footer><el-button @click="editDialog=false">取消</el-button><el-button type="primary" :loading="saving" @click="saveEdit">保存</el-button></template>
    </el-dialog>

    <el-dialog v-model="codeDialog" title="人员已创建" width="440px">
      <p class="tip">请将下方激活码发给该用户，用户凭「账号 + 激活码」首次登录并自行设置密码：</p>
      <el-input :model-value="createdCode" readonly size="large">
        <template #append><el-button @click="copyCode(createdCode)">复制</el-button></template>
      </el-input>
      <template #footer><el-button type="primary" @click="codeDialog=false">我已记录</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../api'
import { useUserStore } from '../stores/user'
import { fitRows, watchFitRows } from '../utils/fitRows'

const store = useUserStore()
const route = useRoute()
const isSelf = (row) => !!store.profile && row.id === store.profile.id
// 按钮显隐严格按角色授权；菜单未加载时给管理员兜底全权限，避免按钮短暂消失
const myPerm = computed(() => store.menuPerm(route.path))
const fallbackAdmin = computed(() => !store.myMenus.length && store.isAdmin)
const canCreate = computed(() => myPerm.value.can_create || fallbackAdmin.value)
const canUpdate = computed(() => myPerm.value.can_edit || fallbackAdmin.value)
const canRemove = computed(() => myPerm.value.can_delete || fallbackAdmin.value)
const rows = ref([])
const keyword = ref('')
const loading = ref(false)
const saving = ref(false)
const deleting = ref(false)
const selected = ref([])
const tableRef = ref(null)
const flatRef = ref(null)
function clearSelection() { tableRef.value?.clearSelection(); selected.value = [] }
const roleOptions = ref([])
const genderOptions = [
  { value: 'male', label: '男' },
  { value: 'female', label: '女' },
  { value: 'other', label: '其他' },
]
const educationOptions = [
  { value: 'doctor', label: '博士' },
  { value: 'master', label: '硕士' },
  { value: 'bachelor', label: '本科' },
  { value: 'college', label: '大专' },
  { value: 'highschool', label: '高中' },
  { value: 'other', label: '其他' },
]

function emptyForm() {
  return {
    id: null, username: '', role: 'editor', is_superuser: false, real_name: '', gender: '',
    birth_date: null, ethnicity: '', native_place: '', school: '', major: '',
    education_level: '', email: '', phone: '', remark: '',
  }
}
const createForm = reactive(emptyForm())
const editForm = reactive(emptyForm())
const createDialog = ref(false)
const editDialog = ref(false)
const createRef = ref(null)
const createRules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
}
const codeDialog = ref(false)
const createdCode = ref('')

async function load() {
  loading.value = true
  try {
    rows.value = await api.persons({ search: keyword.value || undefined })
  } finally { loading.value = false }
  await fitRows(flatRef)
}

function resetFilter() {
  keyword.value = ''; clearSelection(); load()
}

function openCreate() {
  Object.assign(createForm, emptyForm())
  createDialog.value = true
  nextTick(() => createRef.value?.clearValidate())
}

function openEdit(row) {
  Object.assign(editForm, {
    ...emptyForm(),
    id: row.id, username: row.username, role: row.role || 'editor',
    is_superuser: !!row.is_superuser, real_name: row.real_name || '',
    gender: row.gender || '', birth_date: row.birth_date || null,
    ethnicity: row.ethnicity || '', native_place: row.native_place || '',
    school: row.school || '', major: row.major || '',
    education_level: row.education_level || '', email: row.email || '',
    phone: row.phone || '', remark: row.remark || '',
  })
  editDialog.value = true
}

function personPayload(form) {
  return {
    role: form.role,
    real_name: form.real_name, gender: form.gender, birth_date: form.birth_date,
    ethnicity: form.ethnicity, native_place: form.native_place,
    school: form.school, major: form.major, education_level: form.education_level,
    email: form.email, phone: form.phone, remark: form.remark,
  }
}

async function doCreate() {
  const valid = await createRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    const res = await api.createPerson({ ...personPayload(createForm), username: createForm.username, role: createForm.role })
    createdCode.value = res.activation_code || ''
    createDialog.value = false
    codeDialog.value = true
    load()
  } catch (e) {
    ElMessage.error('创建失败：' + JSON.stringify(e.response?.data || {}))
  } finally { saving.value = false }
}

async function saveEdit() {
  saving.value = true
  try {
    await api.updatePerson(editForm.id, personPayload(editForm))
    ElMessage.success('人员档案已保存')
    editDialog.value = false
    load()
  } catch (e) {
    ElMessage.error('保存失败：' + JSON.stringify(e.response?.data || {}))
  } finally { saving.value = false }
}

async function remove(row) {
  await ElMessageBox.confirm(
    `确定删除账号「${row.username}」？对应人员档案、该账号下全部账单记录、分类、渠道和登录会话将一并删除，且不可恢复。`,
    '警告', { type: 'warning' },
  )
  try {
    await api.deletePerson(row.id)
    ElMessage.success('已删除')
    load()
  } catch (e) { ElMessage.error('删除失败：' + JSON.stringify(e.response?.data || {})) }
}

async function batchRemove() {
  if (!selected.value.length) return
  // 超级管理员与当前登录账号不可删除，选中时自动排除并提示
  const targets = selected.value.filter(r => !r.is_superuser && !isSelf(r))
  const skipped = selected.value.length - targets.length
  if (!targets.length) {
    ElMessage.warning('所选均为超级管理员或当前登录账号，不能删除')
    return
  }
  let msg = `确定删除选中的 ${targets.length} 人？对应人员档案、账号及其全部账单记录将一并删除，且不可恢复。`
  if (skipped) msg += `\n另有 ${skipped} 个超级管理员或当前登录账号将被跳过。`
  await ElMessageBox.confirm(msg, '批量删除', { type: 'warning' })
  deleting.value = true
  try {
    const res = await api.batchDeletePersons(targets.map(r => r.id))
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

let unbindFit = null
onMounted(async () => {
  roleOptions.value = await api.roles()
  await load()
  unbindFit = watchFitRows(() => fitRows(flatRef))
})
onUnmounted(() => unbindFit && unbindFit())
</script>
