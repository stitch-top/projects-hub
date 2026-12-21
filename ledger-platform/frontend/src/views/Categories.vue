<template>
  <div class="fill-page">
    <el-row :gutter="16" class="fill-row">
      <el-col :span="13">
        <div class="page-card">
          <h3 class="page-title">账单分类</h3>
          <div class="filter-bar">
            <el-switch v-model="showDisabled" active-text="含已禁用" style="margin-left:4px" />
            <el-button type="primary" @click="openCat">新增分类</el-button>
            <el-button type="warning" plain :disabled="!canBatchDisableCat" @click="batchToggleCat(false)">批量禁用</el-button>
            <el-button type="success" plain :disabled="!canBatchEnableCat" @click="batchToggleCat(true)">批量启用</el-button>
          </div>
          <p class="tip">支出与收入分开管理，各自独立排序。每行均可勾选、编辑与禁用；禁用后不再出现在新增账单的选项中，已有账单与历史统计均完整保留。</p>
          <el-tabs v-model="activeCatType" class="cat-tabs" @tab-change="fitAllTables">
            <el-tab-pane label="支出分类" name="expense">
              <div class="flat-groups" ref="expenseFlatRef"><el-table :data="expenseCats" size="small" border @selection-change="v => selExpenseCats = v" :row-class-name="rowClass">
                <el-table-column type="selection" width="42" :selectable="canOperate" />
                <el-table-column prop="name" label="分类" />
                <el-table-column prop="parent" label="一级分类" />
                <el-table-column prop="sort_order" label="排序" width="70" />
                <el-table-column prop="owner_name" label="归属" width="100" />
                <el-table-column label="状态" width="86">
                  <template #default="{ row }"><el-tag :type="row.is_active?'success':'info'" size="small">{{ row.is_active?'启用':'已禁用' }}</el-tag></template>
                </el-table-column>
                <el-table-column label="操作" width="130">
                  <template #default="{ row }">
                    <template v-if="canOperate(row)">
                      <el-button link type="primary" @click="editCat(row)">编辑</el-button>
                      <el-button v-if="row.is_active" link type="warning" @click="toggleCat(row, false)">禁用</el-button>
                      <el-button v-else link type="success" @click="toggleCat(row, true)">启用</el-button>
                    </template>
                    <span v-else class="tip">系统内置</span>
                  </template>
                </el-table-column>
              </el-table></div>
            </el-tab-pane>
            <el-tab-pane label="收入分类" name="income">
              <div class="flat-groups" ref="incomeFlatRef"><el-table :data="incomeCats" size="small" border @selection-change="v => selIncomeCats = v" :row-class-name="rowClass">
                <el-table-column type="selection" width="42" :selectable="canOperate" />
                <el-table-column prop="name" label="分类" />
                <el-table-column prop="parent" label="一级分类" />
                <el-table-column prop="sort_order" label="排序" width="70" />
                <el-table-column prop="owner_name" label="归属" width="100" />
                <el-table-column label="状态" width="86">
                  <template #default="{ row }"><el-tag :type="row.is_active?'success':'info'" size="small">{{ row.is_active?'启用':'已禁用' }}</el-tag></template>
                </el-table-column>
                <el-table-column label="操作" width="130">
                  <template #default="{ row }">
                    <template v-if="canOperate(row)">
                      <el-button link type="primary" @click="editCat(row)">编辑</el-button>
                      <el-button v-if="row.is_active" link type="warning" @click="toggleCat(row, false)">禁用</el-button>
                      <el-button v-else link type="success" @click="toggleCat(row, true)">启用</el-button>
                    </template>
                    <span v-else class="tip">系统内置</span>
                  </template>
                </el-table-column>
              </el-table></div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </el-col>
      <el-col :span="11">
        <div class="page-card">
          <h3 class="page-title">交易渠道</h3>
          <div class="filter-bar">
            <el-switch v-model="showDisabledCh" active-text="含已禁用" style="margin-left:4px" />
            <el-button type="primary" @click="openCh">新增渠道</el-button>
            <el-button type="warning" plain :disabled="!canBatchDisableCh" @click="batchToggleCh(false)">批量禁用</el-button>
            <el-button type="success" plain :disabled="!canBatchEnableCh" @click="batchToggleCh(true)">批量启用</el-button>
          </div>
          <p class="tip">每行均可勾选、编辑与禁用。禁用后不再出现在新增账单的选项中；已有账单的渠道名称与历史统计均完整保留，可随时重新启用。</p>
          <div class="flat-groups" ref="channelFlatRef"><el-table :data="visibleChannels" size="small" border @selection-change="v => selChs = v" :row-class-name="rowClass">
            <el-table-column type="selection" width="42" :selectable="canOperate" />
            <el-table-column prop="name" label="渠道名称" min-width="80" />
            <el-table-column prop="sort_order" label="排序" width="60" />
            <el-table-column prop="owner_name" label="归属" width="80" />
            <el-table-column label="状态" width="76">
              <template #default="{ row }"><el-tag :type="row.is_active?'success':'info'" size="small">{{ row.is_active?'启用':'已禁用' }}</el-tag></template>
            </el-table-column>
            <el-table-column label="操作" width="118">
              <template #default="{ row }">
                <template v-if="canOperate(row)">
                  <el-button link type="primary" @click="editCh(row)">编辑</el-button>
                  <el-button v-if="row.is_active" link type="warning" @click="toggleCh(row, false)">禁用</el-button>
                  <el-button v-else link type="success" @click="toggleCh(row, true)">启用</el-button>
                </template>
                <span v-else class="tip">系统内置</span>
              </template>
            </el-table-column>
          </el-table></div>
        </div>
      </el-col>
    </el-row>

    <el-dialog v-model="catDialog" :title="catEditing?'编辑分类':'新增分类'" width="440px">
      <el-form ref="catRef" :model="catForm" :rules="catRules" label-width="90px">
        <el-form-item label="分类名称" prop="name"><el-input v-model="catForm.name" placeholder="统一四字，如：早餐费用 / 多多购物" /></el-form-item>
        <el-form-item label="一级分类"><el-input v-model="catForm.parent" placeholder="如：餐饮美食、居住物业" /></el-form-item>
        <el-form-item label="类型" prop="type">
          <el-radio-group v-model="catForm.type">
            <el-radio-button label="expense">支出</el-radio-button>
            <el-radio-button label="income">收入</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="排序"><el-input-number v-model="catForm.sort_order" :min="0" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="catDialog=false">取消</el-button><el-button type="primary" @click="saveCat">保存</el-button></template>
    </el-dialog>

    <el-dialog v-model="chDialog" :title="chEditing?'编辑渠道':'新增渠道'" width="400px">
      <el-form ref="chRef" :model="chForm" :rules="chRules" label-width="80px">
        <el-form-item label="渠道名称" prop="name"><el-input v-model="chForm.name" placeholder="如：人民币、零钱通、支付宝" /></el-form-item>
        <el-form-item label="排序"><el-input-number v-model="chForm.sort_order" :min="0" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="chDialog=false">取消</el-button><el-button type="primary" @click="saveCh">保存</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../api'
import { useUserStore } from '../stores/user'
import { fitRows, watchFitRows } from '../utils/fitRows'

const store = useUserStore()
const isAdmin = computed(() => store.isAdmin)

const categories = ref([]), channels = ref([])
const activeCatType = ref('expense')
const expenseFlatRef = ref(null), incomeFlatRef = ref(null), channelFlatRef = ref(null)
function fitAllTables() {
  return Promise.all([
    fitRows(expenseFlatRef), fitRows(incomeFlatRef), fitRows(channelFlatRef),
  ])
}
const showDisabled = ref(false), showDisabledCh = ref(false)
// 支出/收入两个页签各自维护选中项，避免跨页签误操作
const selExpenseCats = ref([]), selIncomeCats = ref([]), selChs = ref([])
// 管理员可管理全部项（含系统内置）；普通账号只能管理自己创建的项
function canOperate(row) { return isAdmin.value || row.owner_name !== '系统' }
function rowClass({ row }) { return row.is_active ? '' : 'row-disabled' }
const expenseCats = computed(() => categories.value.filter(c => c.type === 'expense' && (showDisabled.value || c.is_active)))
const incomeCats = computed(() => categories.value.filter(c => c.type === 'income' && (showDisabled.value || c.is_active)))
const visibleChannels = computed(() => channels.value.filter(c => showDisabledCh.value || c.is_active))

const currentSelCats = computed(() => activeCatType.value === 'expense' ? selExpenseCats.value : selIncomeCats.value)
const canBatchDisableCat = computed(() => currentSelCats.value.some(r => r.is_active))
const canBatchEnableCat = computed(() => currentSelCats.value.some(r => !r.is_active))
const canBatchDisableCh = computed(() => selChs.value.some(r => r.is_active))
const canBatchEnableCh = computed(() => selChs.value.some(r => !r.is_active))

async function load() {
  categories.value = await api.categories()
  channels.value = await api.channels()
  await fitAllTables()
}

const catDialog = ref(false), catEditing = ref(false)
const catRef = ref(null)
const catForm = reactive({ id: null, name: '', parent: '', type: 'expense', sort_order: 0 })
const catRules = {
  name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }],
  type: [{ required: true, message: '请选择类型', trigger: 'change' }],
}
function openCat() { catEditing.value = false; Object.assign(catForm, { id: null, name: '', parent: '', type: activeCatType.value, sort_order: 0 }); catDialog.value = true; nextTick(() => catRef.value?.clearValidate()) }
function editCat(row) { catEditing.value = true; Object.assign(catForm, { id: row.id, name: row.name, parent: row.parent, type: row.type, sort_order: row.sort_order }); catDialog.value = true; nextTick(() => catRef.value?.clearValidate()) }
async function saveCat() {
  const valid = await catRef.value.validate().catch(() => false)
  if (!valid) return
  const payload = { name: catForm.name, parent: catForm.parent, type: catForm.type, sort_order: catForm.sort_order }
  try {
    if (catEditing.value) await api.updateCategory(catForm.id, payload)
    else await api.createCategory(payload)
    ElMessage.success('已保存'); catDialog.value = false; load()
  } catch (e) { ElMessage.error('保存失败：' + JSON.stringify(e.response?.data || {})) }
}
async function toggleCat(row, active) {
  const msg = active ? `重新启用分类「${row.name}」？将可再次用于新增账单。` : `禁用分类「${row.name}」？已有账单与统计不受影响，可随时重新启用。`
  await ElMessageBox.confirm(msg, '提示', { type: active ? 'info' : 'warning' })
  await api.setCategoryActive(row.id, active)
  ElMessage.success(active ? '已启用' : '已禁用'); load()
}
async function batchToggleCat(active) {
  const ids = currentSelCats.value.filter(r => r.is_active === !active).map(r => r.id)
  if (!ids.length) return
  await ElMessageBox.confirm(`${active ? '启用' : '禁用'}选中的 ${ids.length} 个分类？${active ? '' : '已有账单与统计不受影响。'}`, '提示', { type: active ? 'info' : 'warning' })
  await api.batchSetCategoriesActive(ids, active)
  ElMessage.success(`已${active ? '启用' : '禁用'} ${ids.length} 项`)
  if (activeCatType.value === 'expense') selExpenseCats.value = []
  else selIncomeCats.value = []
  load()
}

const chDialog = ref(false), chEditing = ref(false), chRef = ref(null), chForm = reactive({ id: null, name: '', sort_order: 0 })
const chRules = { name: [{ required: true, message: '请输入渠道名称', trigger: 'blur' }] }
function openCh() { chEditing.value = false; Object.assign(chForm, { id: null, name: '', sort_order: 0 }); chDialog.value = true; nextTick(() => chRef.value?.clearValidate()) }
function editCh(row) { chEditing.value = true; Object.assign(chForm, { id: row.id, name: row.name, sort_order: row.sort_order }); chDialog.value = true; nextTick(() => chRef.value?.clearValidate()) }
async function saveCh() {
  const valid = await chRef.value.validate().catch(() => false)
  if (!valid) return
  try {
    const payload = { name: chForm.name, sort_order: chForm.sort_order }
    if (chEditing.value) await api.updateChannel(chForm.id, payload)
    else await api.createChannel(payload)
    ElMessage.success('已保存'); chDialog.value = false; load()
  } catch (e) { ElMessage.error('保存失败：' + JSON.stringify(e.response?.data || {})) }
}
async function toggleCh(row, active) {
  const msg = active ? `重新启用渠道「${row.name}」？将可再次用于新增账单。` : `禁用渠道「${row.name}」？已有账单与统计不受影响，可随时重新启用。`
  await ElMessageBox.confirm(msg, '提示', { type: active ? 'info' : 'warning' })
  await api.setChannelActive(row.id, active)
  ElMessage.success(active ? '已启用' : '已禁用'); load()
}
async function batchToggleCh(active) {
  const ids = selChs.value.filter(r => r.is_active === !active).map(r => r.id)
  if (!ids.length) return
  await ElMessageBox.confirm(`${active ? '启用' : '禁用'}选中的 ${ids.length} 个渠道？${active ? '' : '已有账单与统计不受影响。'}`, '提示', { type: active ? 'info' : 'warning' })
  await api.batchSetChannelsActive(ids, active)
  ElMessage.success(`已${active ? '启用' : '禁用'} ${ids.length} 项`); selChs.value = []; load()
}

let unbindFit = null
onMounted(async () => {
  await load()
  unbindFit = watchFitRows(fitAllTables)
})
onUnmounted(() => unbindFit && unbindFit())
</script>

<style scoped>
.row-disabled { color: #a8abb2; }
</style>
