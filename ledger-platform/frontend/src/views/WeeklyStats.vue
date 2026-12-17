<template>
  <div class="fill-page" style="height:100%">
    <div class="filter-bar" style="flex-shrink:0">
      <el-date-picker v-model="selectedDate" type="date" value-format="YYYY-MM-DD"
        placeholder="选择起始日期（自动统计其后一周）"
        class="date-auto" :shortcuts="shortcuts" :clearable="false" @change="load" />
      <el-tag>统计区间：{{ dateRange[0] }} 至 {{ dateRange[1] }}（所选日期起一周）</el-tag>
      <el-select v-if="isAdmin" v-model="ownerId" placeholder="全部账号" clearable style="width:150px" @change="load">
        <el-option v-for="u in users" :key="u.id" :label="u.username" :value="u.id" />
      </el-select>
      <el-button @click="load">刷新</el-button>
      <el-button @click="resetFilter">重置</el-button>
      <el-button type="warning" plain :loading="exporting" @click="doExport">导出 Excel</el-button>
    </div>
    <el-row :gutter="16" style="flex-shrink:0">
      <el-col :span="6"><div class="stat-card"><div class="label">所选区间记录</div><div class="value">{{ o.count||0 }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">所选区间收入</div><div class="value income money">{{ (o.income||0).toFixed(2) }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">所选区间支出</div><div class="value expense money">{{ (o.expense||0).toFixed(2) }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">所选区间结余</div><div class="value money">{{ (o.balance||0).toFixed(2) }}</div></div></el-col>
    </el-row>
    <div class="page-card" style="margin-top:16px;flex:1 1 0;min-height:0;display:flex;flex-direction:column"><h3 class="page-title">每日收支折线图</h3><div class="chart-fill"><EChart :option="lineOption" height="100%" /></div></div>
    <el-row :gutter="16" class="fill-row" style="flex:1 1 0;min-height:0">
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">支出分类占比</h3><div class="chart-fill"><EChart :option="pieOption" height="100%" /></div></div></el-col>
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">渠道分布</h3><div class="chart-fill"><EChart :option="channelOption" height="100%" /></div></div></el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useUserStore } from '../stores/user'
import EChart from '../components/EChart.vue'
import { doExportStats } from '../utils/export'

const store = useUserStore()
const isAdmin = computed(() => store.isAdmin)
const users = ref([]), ownerId = ref(null)

// 只选一个起始日期，自动计算从该日期开始的一周（共 7 天）
const fmt = (dt) => `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-${String(dt.getDate()).padStart(2, '0')}`
function mondayOf(offset = 0) {
  const now = new Date()
  const dow = now.getDay() || 7 // 周一=1 ... 周日=7
  const mon = new Date(now); mon.setDate(now.getDate() - dow + 1 + offset * 7)
  return mon
}
// 由起始日期推算其后 6 天的结束日期
function weekEndOf(startStr) {
  const dt = new Date(startStr + 'T00:00:00')
  dt.setDate(dt.getDate() + 6)
  return fmt(dt)
}
const defaultDate = fmt(mondayOf(0)) // 默认本周一
const selectedDate = ref(defaultDate)
const dateRange = computed(() => [selectedDate.value, weekEndOf(selectedDate.value)])
const shortcuts = [
  { text: '本周', value: () => fmt(mondayOf(0)) },
  { text: '上周', value: () => fmt(mondayOf(-1)) },
  { text: '今天', value: () => fmt(new Date()) },
]

const d = ref({}), o = computed(() => d.value.overview || {})
function rangeParams() {
  const params = {}
  if (dateRange.value?.length === 2) {
    params.date_from = dateRange.value[0]
    params.date_to = dateRange.value[1]
  }
  if (ownerId.value) params.owner_id = ownerId.value
  return params
}
async function load() {
  d.value = await api.weekly(rangeParams())
}

function resetFilter() {
  selectedDate.value = defaultDate; ownerId.value = null; load()
}

const exporting = ref(false)
async function doExport() {
  exporting.value = true
  try { await doExportStats({ report: 'weekly', ...rangeParams() }, '每周汇总.xlsx') }
  finally { exporting.value = false }
}
onMounted(async () => { if (isAdmin.value) users.value = (await api.users()).results; load() })

const lineOption = computed(() => ({
  tooltip: { trigger: 'axis' }, legend: { data: ['收入', '支出'] },
  grid: { left: 50, right: 20, bottom: 30, top: 40 },
  xAxis: { type: 'category', data: (d.value.daily || []).map(x => x.date.slice(5)) },
  yAxis: { type: 'value' },
  series: [
    { name: '收入', type: 'line', smooth: true, areaStyle: {}, data: (d.value.daily || []).map(x => x.income) },
    { name: '支出', type: 'line', smooth: true, areaStyle: {}, data: (d.value.daily || []).map(x => x.expense) },
  ],
}))
const pieOption = computed(() => ({
  tooltip: { trigger: 'item' },
  series: [{ type: 'pie', radius: '65%', data: (d.value.by_category_expense || []).map(x => ({ name: x.name, value: x.total })) }],
}))
const channelOption = computed(() => ({
  tooltip: { trigger: 'axis' }, grid: { left: 80, right: 20, top: 20, bottom: 30 },
  xAxis: { type: 'value' }, yAxis: { type: 'category', data: (d.value.by_channel || []).map(x => x.name) },
  series: [{ type: 'bar', data: (d.value.by_channel || []).map(x => x.total) }],
}))
</script>
