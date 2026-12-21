<template>
  <div class="fill-page" style="height:100%">
    <div class="page-card" style="flex:1 1 auto;display:flex;flex-direction:column;min-height:0">
      <h3 class="page-title">账单管理</h3>
      <div class="filter-bar">
        <el-select v-model="filters.type" placeholder="收支类型" clearable style="width:120px">
          <el-option label="支出" value="expense" /><el-option label="收入" value="income" />
        </el-select>
        <el-select v-model="filters.category_id" placeholder="分类" clearable filterable style="width:160px">
          <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
        <el-select v-model="filters.channel_id" placeholder="渠道" clearable filterable style="width:160px">
          <el-option v-for="c in channels" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
        <el-date-picker v-model="dateRange" type="daterange" range-separator="至"
          class="date-auto" start-placeholder="开始" end-placeholder="结束" value-format="YYYY-MM-DD" />
        <el-select v-if="isArchivedTab" v-model="filters.year" placeholder="归档年份" clearable style="width:130px" @change="onYearChange">
          <el-option v-for="y in archiveYears" :key="y.year" :label="`${y.year} 年 (${y.count})`" :value="y.year" />
        </el-select>
        <el-input v-model="filters.keyword" placeholder="备注关键字" clearable style="width:160px" />
        <el-button type="primary" @click="onQuery">查询</el-button>
        <el-button @click="resetFilter">重置</el-button>
        <el-button type="warning" plain :loading="exporting" @click="doExport">导出所选</el-button>
        <el-button type="success" v-if="canCreate && !isArchivedTab" @click="openCreate">记一笔</el-button>
      </div>

      <el-tabs v-model="activeTab" class="bill-tabs" @tab-change="onTabChange">
        <el-tab-pane name="active">
          <template #label><span>账单明细 <el-badge :value="activeTotal" :max="99999" class="tab-badge" /></span></template>
          <div class="batch-bar" v-if="canUpdate || canRemove">
            <span class="batch-tip">已选 {{ selected.length }} 条</span>
            <el-button type="warning" plain :disabled="!selected.length || !canUpdate" @click="batchArchive(true)">批量归档</el-button>
            <el-button type="danger" plain :disabled="!selected.length || !canRemove" @click="batchRemove">批量删除</el-button>
          </div>
          <div class="flat-groups bill-table-wrap" ref="activeFlatRef"><el-table ref="activeTableRef" :data="rows" row-key="id" size="small" border v-loading="loading"
            @selection-change="v => selected = v">
            <el-table-column type="selection" width="44" reserve-selection v-if="canUpdate || canRemove" />
            <el-table-column prop="bill_date" label="日期" min-width="110" />
            <el-table-column prop="type" label="类型" min-width="75">
              <template #default="{ row }"><el-tag :type="row.type==='income'?'danger':'success'" size="small">{{ row.type==='income'?'收入':'支出' }}</el-tag></template>
            </el-table-column>
            <el-table-column prop="parent_name" label="一级分类" min-width="100" show-overflow-tooltip />
            <el-table-column prop="category_name" label="分类" min-width="100" show-overflow-tooltip />
            <el-table-column prop="channel_name" label="渠道" min-width="90" show-overflow-tooltip />
            <el-table-column prop="amount" label="金额" min-width="100" class-name="money">
              <template #default="{ row }"><b>{{ Number(row.amount).toFixed(2) }}</b></template>
            </el-table-column>
            <el-table-column prop="note" label="备注" min-width="130" show-overflow-tooltip />
            <el-table-column prop="owner_name" label="归属账号" min-width="100" v-if="isAdmin" />
            <el-table-column label="操作" width="170" fixed="right" class-name="op-cell" v-if="canUpdate || canRemove">
              <template #default="{ row }">
                <el-button link type="primary" v-if="canUpdate" @click="openEdit(row)">编辑</el-button>
                <el-button link type="warning" v-if="canUpdate" @click="archiveOne(row, true)">归档</el-button>
                <el-button link type="danger" v-if="canRemove" @click="remove(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table></div>
        </el-tab-pane>

        <el-tab-pane name="archived">
          <template #label><span>归档记录 <el-badge :value="archivedTotal" :max="99999" class="tab-badge" /></span></template>
          <div class="batch-bar" v-if="canUpdate">
            <span class="batch-tip">已选 {{ selected.length }} 条</span>
            <el-button type="success" plain :disabled="!selected.length" @click="batchArchive(false)">批量还原</el-button>
            <span class="batch-tip">归档账单只读，仅可查看或还原</span>
          </div>
          <div class="flat-groups bill-table-wrap" ref="archivedFlatRef"><el-table ref="archivedTableRef" :data="rows" row-key="id" size="small" border v-loading="loading"
            @selection-change="v => selected = v">
            <el-table-column type="selection" width="44" reserve-selection v-if="canUpdate" />
            <el-table-column prop="bill_date" label="日期" min-width="110" />
            <el-table-column prop="type" label="类型" min-width="75">
              <template #default="{ row }"><el-tag :type="row.type==='income'?'danger':'success'" size="small">{{ row.type==='income'?'收入':'支出' }}</el-tag></template>
            </el-table-column>
            <el-table-column prop="parent_name" label="一级分类" min-width="100" show-overflow-tooltip />
            <el-table-column prop="category_name" label="分类" min-width="100" show-overflow-tooltip />
            <el-table-column prop="channel_name" label="渠道" min-width="90" show-overflow-tooltip />
            <el-table-column prop="amount" label="金额" min-width="100" class-name="money">
              <template #default="{ row }"><b>{{ Number(row.amount).toFixed(2) }}</b></template>
            </el-table-column>
            <el-table-column prop="note" label="备注" min-width="130" show-overflow-tooltip />
            <el-table-column prop="owner_name" label="归属账号" min-width="100" v-if="isAdmin" />
            <el-table-column label="归档时间" min-width="130">
              <template #default="{ row }">{{ row.archived_at ? row.archived_at.replace('T',' ').slice(0,16) : '' }}</template>
            </el-table-column>
            <el-table-column label="操作" width="170" fixed="right" class-name="op-cell">
              <template #default="{ row }">
                <el-button link type="info" @click="openView(row)">查看</el-button>
                <el-button link type="success" v-if="canUpdate" @click="archiveOne(row, false)">还原</el-button>
              </template>
            </el-table-column>
          </el-table></div>
        </el-tab-pane>
      </el-tabs>

      <el-pagination style="margin-top:14px;justify-content:flex-end;flex-shrink:0" layout="total, sizes, prev, pager, next"
        :total="total" v-model:current-page="page" v-model:page-size="pageSize"
        :page-sizes="[20,50,100]" @current-change="load" @size-change="load" />
    </div>

    <el-dialog v-model="dialog" :title="dialogTitle" width="520px">
      <el-form ref="formRef" :model="form" :rules="readonly ? {} : rules" label-width="80px" :disabled="readonly">
        <el-form-item label="类型" prop="type">
          <el-radio-group v-model="form.type" @change="onTypeChange">
            <el-radio-button label="expense">支出</el-radio-button>
            <el-radio-button label="income">收入</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="金额" prop="amount"><el-input-number v-model="form.amount" :min="0" :precision="2" style="width:200px" /></el-form-item>
        <el-form-item label="分类" prop="category">
          <el-select v-model="form.category" placeholder="选择分类" filterable style="width:100%">
            <el-option v-for="c in typeCategories" :key="c.id" :label="c.parent ? c.parent+' / '+c.name : c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="渠道">
          <el-select v-model="form.channel" placeholder="可不填" clearable filterable style="width:100%">
            <el-option v-for="c in formChannels" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期" prop="bill_date"><el-date-picker v-model="form.bill_date" type="date" class="date-auto" value-format="YYYY-MM-DD" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="form.note" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog=false">{{ readonly ? '关闭' : '取消' }}</el-button>
        <el-button v-if="!readonly" type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api, downloadExcel } from '../api'
import { useUserStore } from '../stores/user'
import { fitRows, watchFitRows } from '../utils/fitRows'

const store = useUserStore()
const route = useRoute()
const myPerm = computed(() => store.menuPerm(route.path))
const canCreate = computed(() => myPerm.value.can_create || (!store.myMenus.length && store.canEdit))
const canUpdate = computed(() => myPerm.value.can_edit || (!store.myMenus.length && store.canEdit))
const canRemove = computed(() => myPerm.value.can_delete || (!store.myMenus.length && store.canEdit))
const isAdmin = computed(() => store.isAdmin)

const rows = ref([]), total = ref(0), loading = ref(false)
const activeTotal = ref(0), archivedTotal = ref(0)
const page = ref(1), pageSize = ref(20)
const activeTab = ref('active')
const selected = ref([])
const activeTableRef = ref(null), archivedTableRef = ref(null)
const activeFlatRef = ref(null), archivedFlatRef = ref(null)
function clearSelection() {
  activeTableRef.value?.clearSelection()
  archivedTableRef.value?.clearSelection()
  selected.value = []
}
const isArchivedTab = computed(() => activeTab.value === 'archived')
const categories = ref([]), channels = ref([]), archiveYears = ref([])
const filters = reactive({ type: '', category_id: null, channel_id: null, keyword: '', year: null })
const dateRange = ref(null)

async function loadMeta() {
  categories.value = await api.categories()
  channels.value = await api.channels()
}
async function loadYears() { archiveYears.value = await api.archiveYears() }
function buildParams() {
  const params = { page: page.value, page_size: pageSize.value, archived: isArchivedTab.value, ...filters }
  if (!isArchivedTab.value) delete params.year
  if (dateRange.value) { params.date_from = dateRange.value[0]; params.date_to = dateRange.value[1] }
  Object.keys(params).forEach(k => (params[k] === '' || params[k] === null) && delete params[k])
  return params
}
async function load() {
  loading.value = true
  try {
    const res = await api.bills(buildParams())
    rows.value = res.results
    total.value = res.count
    if (!isArchivedTab.value) activeTotal.value = res.count
    else archivedTotal.value = res.count
  } finally { loading.value = false }
  await fitRows(isArchivedTab.value ? archivedFlatRef : activeFlatRef)
}
async function loadTotals() {
  const base = { page: 1, page_size: 1, ...filters }
  if (dateRange.value) { base.date_from = dateRange.value[0]; base.date_to = dateRange.value[1] }
  Object.keys(base).forEach(k => (base[k] === '' || base[k] === null) && delete base[k])
  const activeBase = { ...base }; delete activeBase.year
  const [a, b] = await Promise.all([
    api.bills({ ...activeBase, archived: false }),
    api.bills({ ...base, archived: true }),
  ])
  activeTotal.value = a.count
  archivedTotal.value = b.count
}
function onYearChange() { page.value = 1; clearSelection(); load(); loadTotals() }
function onQuery() { page.value = 1; clearSelection(); load(); loadTotals() }
function onTabChange() {
  clearSelection()
  page.value = 1
  load()
}
function resetFilter() {
  filters.type = ''; filters.category_id = null; filters.channel_id = null; filters.keyword = ''; filters.year = null
  dateRange.value = null; page.value = 1; clearSelection(); load(); loadTotals()
}

const exporting = ref(false)
async function doExport() {
  if (!selected.value.length) { ElMessage.warning('请先勾选要导出的账单记录'); return }
  const ids = selected.value.map(r => r.id).join(',')
  const params = { archived: isArchivedTab.value, ids }
  exporting.value = true
  try {
    const res = await api.exportBills(params)
    downloadExcel(res, (isArchivedTab.value ? '归档记录' : '账单明细') + '.xlsx')
    ElMessage.success(`已导出勾选的 ${selected.value.length} 条记录`)
  } catch (e) { ElMessage.error('导出失败：' + JSON.stringify(e.response?.data || {})) }
  finally { exporting.value = false }
}

const dialog = ref(false), editing = ref(false), readonly = ref(false), saving = ref(false)
const dialogTitle = computed(() => readonly.value ? '查看账单（已归档）' : (editing.value ? '编辑账单' : '新增账单'))
const formRef = ref(null)
const form = reactive({ id: null, type: 'expense', amount: 0, category: null, channel: null, bill_date: '', note: '' })
const rules = {
  amount: [{ required: true, message: '请输入金额', trigger: 'blur' },
    { type: 'number', min: 0, message: '金额不能为负数', trigger: 'blur' }],
  category: [{ required: true, message: '请选择分类', trigger: 'change' }],
  bill_date: [{ required: true, message: '请选择日期', trigger: 'change' }],
}
const typeCategories = computed(() => categories.value.filter(c => c.type === form.type && (c.is_active || c.id === form.category)))
const formChannels = computed(() => channels.value.filter(c => c.is_active || c.id === form.channel))
function onTypeChange() { form.category = null }

function fillForm(row) {
  Object.assign(form, { id: row.id, type: row.type, amount: Number(row.amount),
    category: row.category, channel: row.channel, bill_date: row.bill_date, note: row.note })
  form.type = row.type
  dialog.value = true
  nextTick(() => formRef.value?.clearValidate())
}
function openCreate() {
  editing.value = false; readonly.value = false
  Object.assign(form, { id: null, type: 'expense', amount: 0, category: null, channel: null,
    bill_date: new Date().toISOString().slice(0, 10), note: '' })
  dialog.value = true
  nextTick(() => formRef.value?.clearValidate())
}
function openEdit(row) { editing.value = true; readonly.value = false; fillForm(row) }
function openView(row) { editing.value = false; readonly.value = true; fillForm(row) }
async function save() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  const payload = { type: form.type, amount: form.amount, category: form.category,
    channel: form.channel, bill_date: form.bill_date, note: form.note }
  try {
    if (editing.value) await api.updateBill(form.id, payload)
    else await api.createBill(payload)
    ElMessage.success('已保存'); dialog.value = false; load(); loadTotals()
  } catch (e) { ElMessage.error('保存失败：' + JSON.stringify(e.response?.data || {})) }
  finally { saving.value = false }
}
async function remove(row) {
  await ElMessageBox.confirm(`确定删除这笔 ${row.amount} 元的账单？`, '提示', { type: 'warning' })
  await api.deleteBill(row.id); ElMessage.success('已删除'); load(); loadTotals()
}

async function archiveOne(row, archived) {
  const msg = archived ? `归档这笔 ${row.amount} 元的账单？归档后仅可查看或还原。` : `还原这笔 ${row.amount} 元的账单为可编辑状态？`
  await ElMessageBox.confirm(msg, archived ? '归档' : '还原', { type: 'warning' })
  await api.batchArchiveBills([row.id], archived)
  ElMessage.success(archived ? '已归档' : '已还原'); load(); loadTotals(); loadYears()
}
async function batchArchive(archived) {
  if (!selected.value.length) return
  const ids = selected.value.map(r => r.id)
  const msg = archived ? `确定归档选中的 ${ids.length} 条账单？归档后仅可查看或还原。` : `确定还原选中的 ${ids.length} 条账单为可编辑状态？`
  await ElMessageBox.confirm(msg, archived ? '批量归档' : '批量还原', { type: 'warning' })
  const res = await api.batchArchiveBills(ids, archived)
  ElMessage.success(res.detail || '操作成功')
  clearSelection(); load(); loadTotals(); loadYears()
}
async function batchRemove() {
  if (!selected.value.length) return
  const ids = selected.value.map(r => r.id)
  await ElMessageBox.confirm(`确定删除选中的 ${ids.length} 条账单？此操作不可恢复。`, '批量删除', { type: 'warning' })
  const res = await api.batchDeleteBills(ids)
  ElMessage.success(res.detail || '已删除')
  clearSelection(); load(); loadTotals()
}

let unbindFit = null
onMounted(async () => {
  loadMeta(); loadTotals(); loadYears()
  await load()
  unbindFit = watchFitRows(() => fitRows(() => isArchivedTab.value ? archivedFlatRef : activeFlatRef))
})
onUnmounted(() => unbindFit && unbindFit())
</script>
