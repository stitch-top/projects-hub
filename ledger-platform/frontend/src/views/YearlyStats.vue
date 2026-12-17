<template>
  <div class="fill-page" style="height:100%">
    <div class="filter-bar" style="flex-shrink:0">
      <el-select v-model="year" placeholder="选择年份" style="width:120px" @change="load">
        <el-option v-for="y in years" :key="y" :label="`${y} 年`" :value="y" />
      </el-select>
      <el-select v-if="isAdmin" v-model="ownerId" placeholder="全部账号" clearable style="width:150px" @change="load">
        <el-option v-for="u in users" :key="u.id" :label="u.username" :value="u.id" />
      </el-select>
      <el-button @click="load">刷新</el-button>
      <el-button @click="resetFilter">重置</el-button>
      <el-button type="warning" plain :loading="exporting" @click="doExport">导出 Excel</el-button>
    </div>
    <el-row :gutter="16" style="flex-shrink:0">
      <el-col :span="6"><div class="stat-card"><div class="label">全年记录</div><div class="value">{{ o.count||0 }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">全年收入</div><div class="value income money">{{ (o.income||0).toFixed(2) }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">全年支出</div><div class="value expense money">{{ (o.expense||0).toFixed(2) }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">全年结余</div><div class="value money">{{ (o.balance||0).toFixed(2) }}</div></div></el-col>
    </el-row>
    <div class="page-card" style="margin-top:16px;flex:1 1 0;min-height:0;display:flex;flex-direction:column"><h3 class="page-title">月度收支柱状图</h3><div class="chart-fill"><EChart :option="monthBar" height="100%" /></div></div>
    <el-row :gutter="16" class="fill-row" style="flex:1 1 0;min-height:0">
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">年度支出分类占比</h3><div class="chart-fill"><EChart :option="pieExpense" height="100%" /></div></div></el-col>
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">年度渠道分布</h3><div class="chart-fill"><EChart :option="channelPie" height="100%" /></div></div></el-col>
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
const currentYear = now.getFullYear()
const years = Array.from({ length: 6 }, (_, i) => currentYear - i)
const year = ref(currentYear)
const users = ref([]), ownerId = ref(null)
const d = ref({}), o = computed(() => d.value.overview || {})
async function load() {
  d.value = await api.yearly({ year: year.value, ...(ownerId.value ? { owner_id: ownerId.value } : {}) })
}

function resetFilter() {
  year.value = currentYear; ownerId.value = null; load()
}

const exporting = ref(false)
async function doExport() {
  exporting.value = true
  try { await doExportStats({ report: 'yearly', year: year.value, owner_id: ownerId.value }, '每年汇总.xlsx') }
  finally { exporting.value = false }
}
onMounted(async () => { if (isAdmin.value) users.value = (await api.users()).results; load() })

const monthBar = computed(() => ({
  tooltip: { trigger: 'axis' }, legend: { data: ['收入', '支出'] },
  grid: { left: 50, right: 20, bottom: 30, top: 40 },
  xAxis: { type: 'category', data: (d.value.monthly || []).map(x => x.month + '月') },
  yAxis: { type: 'value' },
  series: [
    { name: '收入', type: 'bar', data: (d.value.monthly || []).map(x => x.income) },
    { name: '支出', type: 'bar', data: (d.value.monthly || []).map(x => x.expense) },
  ],
}))
const pieExpense = computed(() => ({
  tooltip: { trigger: 'item' },
  series: [{ type: 'pie', radius: ['35%', '65%'], data: (d.value.by_category_expense || []).map(x => ({ name: x.name, value: x.total })) }],
}))
const channelPie = computed(() => ({
  tooltip: { trigger: 'item' },
  series: [{ type: 'pie', radius: '62%', data: (d.value.by_channel || []).map(x => ({ name: x.name, value: x.total })) }],
}))
</script>
