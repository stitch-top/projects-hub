<template>
  <div class="fill-page" style="height:100%">
    <div class="page-card" style="flex-shrink:0">
      <h3 class="page-title">查询统计</h3>
      <div class="filter-bar">
        <el-select v-model="f.type" placeholder="收支类型" clearable style="width:110px">
          <el-option label="支出" value="expense" /><el-option label="收入" value="income" />
        </el-select>
        <el-select v-model="f.category_id" placeholder="分类" clearable filterable style="width:150px">
          <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
        <el-select v-model="f.channel_id" placeholder="渠道" clearable filterable style="width:150px">
          <el-option v-for="c in channels" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
        <el-date-picker v-model="range" type="daterange" range-separator="至" start-placeholder="开始" end-placeholder="结束"
          class="date-auto" value-format="YYYY-MM-DD" />
        <el-button type="primary" @click="load">统计</el-button>
        <el-button @click="resetFilter">重置</el-button>
        <el-button type="warning" plain :loading="exporting" @click="doExport">导出 Excel</el-button>
        <el-select v-if="isAdmin" v-model="f.owner_id" placeholder="指定账号" clearable style="width:150px" @change="load">
          <el-option v-for="u in users" :key="u.id" :label="u.username" :value="u.id" />
        </el-select>
      </div>

      <el-row :gutter="16">
        <el-col :span="6"><div class="stat-card"><div class="label">记录数</div><div class="value">{{ s.count||0 }}</div></div></el-col>
        <el-col :span="6"><div class="stat-card"><div class="label">收入合计</div><div class="value income money">{{ (s.income||0).toFixed(2) }}</div></div></el-col>
        <el-col :span="6"><div class="stat-card"><div class="label">支出合计</div><div class="value expense money">{{ (s.expense||0).toFixed(2) }}</div></div></el-col>
        <el-col :span="6"><div class="stat-card"><div class="label">结余</div><div class="value money">{{ (s.balance||0).toFixed(2) }}</div></div></el-col>
      </el-row>
    </div>

    <el-row :gutter="16" class="fill-row" style="flex:1 1 0;min-height:0">
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">支出分类饼图</h3><div class="chart-fill"><EChart :option="pieExpense" height="100%" /></div></div></el-col>
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">收入分类饼图</h3><div class="chart-fill"><EChart :option="pieIncome" height="100%" /></div></div></el-col>
    </el-row>
    <el-row :gutter="16" class="fill-row" style="flex:1 1 0;min-height:0">
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">渠道消费柱状图</h3><div class="chart-fill"><EChart :option="barChannel" height="100%" /></div></div></el-col>
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">金额 TOP10</h3>
        <div class="table-fill"><el-table :data="d.top10 || []" size="small" height="100%">          <el-table-column prop="bill_date" label="日期" width="110" />
          <el-table-column prop="parent_name" label="一级分类" min-width="110" show-overflow-tooltip />
          <el-table-column prop="category_name" label="分类" min-width="110" show-overflow-tooltip />
          <el-table-column prop="channel_name" label="渠道" min-width="110" show-overflow-tooltip />
          <el-table-column prop="note" label="备注" min-width="120" show-overflow-tooltip />
          <el-table-column prop="amount" label="金额" width="110" /></el-table></div>
      </div></el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { api } from '../api'
import { doExportStats } from '../utils/export'
import { useUserStore } from '../stores/user'
import EChart from '../components/EChart.vue'

const store = useUserStore()
const isAdmin = computed(() => store.isAdmin)
const categories = ref([]), channels = ref([]), users = ref([])
const f = reactive({ type: '', category_id: null, channel_id: null, owner_id: null })
const range = ref(null)
const d = ref({}), s = computed(() => d.value.overview || {})

async function load() {
  const params = { ...f }
  if (range.value) { params.date_from = range.value[0]; params.date_to = range.value[1] }
  Object.keys(params).forEach(k => (params[k] === '' || params[k] === null) && delete params[k])
  d.value = await api.querySummary(params)
}

function resetFilter() {
  Object.assign(f, { type: '', category_id: null, channel_id: null, owner_id: null })
  range.value = null
  load()
}

const exporting = ref(false)
async function doExport() {
  const params = { ...f, report: 'query' }
  if (range.value) { params.date_from = range.value[0]; params.date_to = range.value[1] }
  exporting.value = true
  try { await doExportStats(params, '查询统计.xlsx') }
  finally { exporting.value = false }
}
onMounted(async () => {
  categories.value = await api.categories()
  channels.value = await api.channels()
  if (isAdmin.value) users.value = (await api.users()).results
  load()
})

const pieExpense = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
  series: [{ type: 'pie', radius: ['40%', '68%'],
    data: (d.value.by_category_expense || []).map(x => ({ name: x.name, value: x.total })) }],
}))
const pieIncome = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
  series: [{ type: 'pie', radius: ['40%', '68%'],
    data: (d.value.by_category_income || []).map(x => ({ name: x.name, value: x.total })) }],
}))
const barChannel = computed(() => ({
  tooltip: { trigger: 'axis' }, grid: { left: 70, right: 20, bottom: 30, top: 20 },
  xAxis: { type: 'value' }, yAxis: { type: 'category', data: (d.value.by_channel || []).map(x => x.name) },
  series: [{ type: 'bar', data: (d.value.by_channel || []).map(x => x.total) }],
}))
</script>
