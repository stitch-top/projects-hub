<template>
  <div class="fill-page" style="height:100%">
    <div class="filter-bar" style="flex-shrink:0">
      <el-date-picker v-model="ym" type="month" value-format="YYYY-MM" placeholder="选择月份" class="date-auto" @change="load" />
      <el-select v-if="isAdmin" v-model="ownerId" placeholder="全部账号" clearable style="width:150px" @change="load">
        <el-option v-for="u in users" :key="u.id" :label="u.username" :value="u.id" />
      </el-select>
      <el-button @click="load">刷新</el-button>
      <el-button @click="resetFilter">重置</el-button>
      <el-button type="warning" plain :loading="exporting" @click="doExport">导出 Excel</el-button>
    </div>
    <el-row :gutter="16" style="flex-shrink:0">
      <el-col :span="6"><div class="stat-card"><div class="label">本月记录</div><div class="value">{{ o.count||0 }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">本月收入</div><div class="value income money">{{ (o.income||0).toFixed(2) }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">本月支出</div><div class="value expense money">{{ (o.expense||0).toFixed(2) }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">本月结余</div><div class="value money">{{ (o.balance||0).toFixed(2) }}</div></div></el-col>
    </el-row>
    <div class="page-card" style="margin-top:16px;flex:1 1 0;min-height:0;display:flex;flex-direction:column"><h3 class="page-title">每日收支折线图</h3><div class="chart-fill"><EChart :option="lineOption" height="100%" /></div></div>
    <el-row :gutter="16" class="fill-row" style="flex:1 1 0;min-height:0">
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">支出分类横向柱状图</h3><div class="chart-fill"><EChart :option="barCat" height="100%" /></div></div></el-col>
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">收入分类饼图</h3><div class="chart-fill"><EChart :option="pieIncome" height="100%" /></div></div></el-col>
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
const now = new Date()
const defaultYm = `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,'0')}`
const ym = ref(defaultYm)
const users = ref([]), ownerId = ref(null)
const d = ref({}), o = computed(() => d.value.overview || {})
async function load() {
  const [year, month] = ym.value.split('-')
  const params = { year, month }
  if (ownerId.value) params.owner_id = ownerId.value
  d.value = await api.monthly(params)
}

function resetFilter() {
  ym.value = defaultYm; ownerId.value = null; load()
}

const exporting = ref(false)
async function doExport() {
  const [year, month] = ym.value.split('-')
  exporting.value = true
  try { await doExportStats({ report: 'monthly', year, month, owner_id: ownerId.value }, '每月汇总.xlsx') }
  finally { exporting.value = false }
}
onMounted(async () => { if (isAdmin.value) users.value = (await api.users()).results; load() })

const lineOption = computed(() => ({
  tooltip: { trigger: 'axis' }, legend: { data: ['收入', '支出'] },
  grid: { left: 50, right: 20, bottom: 30, top: 40 },
  xAxis: { type: 'category', data: (d.value.daily || []).map(x => x.date.slice(8)) },
  yAxis: { type: 'value' },
  series: [
    { name: '收入', type: 'line', smooth: true, data: (d.value.daily || []).map(x => x.income) },
    { name: '支出', type: 'line', smooth: true, data: (d.value.daily || []).map(x => x.expense) },
  ],
}))
const barCat = computed(() => ({
  tooltip: { trigger: 'axis' }, grid: { left: 90, right: 20, top: 20, bottom: 30 },
  xAxis: { type: 'value' }, yAxis: { type: 'category', data: (d.value.by_category_expense || []).map(x => x.name) },
  series: [{ type: 'bar', data: (d.value.by_category_expense || []).map(x => x.total) }],
}))
const pieIncome = computed(() => ({
  tooltip: { trigger: 'item' },
  series: [{ type: 'pie', radius: '65%', data: (d.value.by_category_income || []).map(x => ({ name: x.name, value: x.total })) }],
}))
</script>
