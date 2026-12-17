<template>
  <div class="fill-page" style="height:100%">
    <div class="page-card" style="flex-shrink:0">
      <h3 class="page-title">消费分析 <el-tag size="small" type="info">{{ d.period || '全部数据' }}</el-tag></h3>
      <div class="filter-bar">
        <el-select v-model="f.period" style="width:125px" @change="onPeriodChange">
          <el-option label="近30天" value="recent30" />
          <el-option label="本周" value="week" />
          <el-option label="本月" value="month" />
          <el-option label="本年" value="year" />
          <el-option label="自定义日期" value="custom" />
          <el-option label="全部数据" value="all" />
        </el-select>
        <el-date-picker v-if="f.period==='month'" v-model="monthVal" type="month" placeholder="选择月份"
          class="date-auto" value-format="YYYY-MM" @change="load" />
        <el-date-picker v-else-if="f.period==='year'" v-model="yearVal" type="year" placeholder="选择年份"
          class="date-auto" value-format="YYYY" @change="load" />
        <el-date-picker v-else-if="f.period==='custom'" v-model="range" type="daterange" range-separator="至"
          class="date-auto" start-placeholder="开始" end-placeholder="结束" value-format="YYYY-MM-DD" @change="load" />
        <el-select v-model="f.type" placeholder="收支类型" clearable style="width:110px">
          <el-option label="支出" value="expense" /><el-option label="收入" value="income" />
        </el-select>
        <el-select v-model="f.category_id" placeholder="分类" clearable filterable style="width:140px">
          <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
        <el-select v-model="f.channel_id" placeholder="渠道" clearable filterable style="width:140px">
          <el-option v-for="c in channels" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
        <el-select v-if="isAdmin" v-model="f.owner_id" placeholder="指定账号" clearable style="width:140px">
          <el-option v-for="u in users" :key="u.id" :label="u.username" :value="u.id" />
        </el-select>
        <el-button type="primary" @click="load">分析</el-button>
        <el-button @click="resetFilter">重置</el-button>
      </div>
      <el-row :gutter="16" style="margin-top:14px">
        <el-col :span="6"><div class="stat-card"><div class="label">记录数</div><div class="value">{{ o.count||0 }}</div></div></el-col>
        <el-col :span="6"><div class="stat-card"><div class="label">收入合计</div><div class="value income money">{{ (o.income||0).toFixed(2) }}</div></div></el-col>
        <el-col :span="6"><div class="stat-card"><div class="label">支出合计</div><div class="value expense money">{{ (o.expense||0).toFixed(2) }}</div></div></el-col>
        <el-col :span="6"><div class="stat-card"><div class="label">结余</div><div class="value money">{{ (o.balance||0).toFixed(2) }}</div></div></el-col>
      </el-row>
    </div>

    <div class="page-card" style="margin-top:16px;flex-shrink:0">
      <div class="tips-grid">
        <el-alert v-for="(tip,i) in d.tips" :key="i" :title="tip.title" :description="tip.detail"
          :type="tip.level==='danger'?'error':tip.level==='warn'?'warning':tip.level==='ok'?'success':'info'"
          show-icon :closable="false" />
      </div>
      <p class="tip">{{ d.ai_hint }}</p>
    </div>

    <el-row :gutter="16" class="fill-row" style="flex:1 1 0;min-height:0">
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">支出 TOP8</h3><div class="chart-fill"><EChart :option="expPie" height="100%" /></div></div></el-col>
      <el-col :span="12"><div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">收入来源 TOP8</h3><div class="chart-fill"><EChart :option="incPie" height="100%" /></div></div></el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { api } from '../api'
import { useUserStore } from '../stores/user'
import EChart from '../components/EChart.vue'

const store = useUserStore()
const isAdmin = computed(() => store.isAdmin)
const categories = ref([]), channels = ref([]), users = ref([])
const d = ref({ tips: [], period: '全部数据' })
const o = computed(() => d.value.overview || {})

const f = reactive({ period: 'all', type: '', category_id: null, channel_id: null, owner_id: null })
const monthVal = ref(null), yearVal = ref(null), range = ref(null)

function onPeriodChange() {
  // 切换区间时清掉其它区间专用的日期参数，避免互相干扰
  monthVal.value = null; yearVal.value = null; range.value = null
  load()
}

function resetFilter() {
  Object.assign(f, { period: 'all', type: '', category_id: null, channel_id: null, owner_id: null })
  monthVal.value = null; yearVal.value = null; range.value = null
  load()
}

async function load() {
  const params = { ...f }
  if (f.period === 'month' && monthVal.value) {
    params.year = monthVal.value.slice(0, 4)
    params.month = Number(monthVal.value.slice(5, 7))
  }
  if (f.period === 'year' && yearVal.value) params.year = yearVal.value
  if (f.period === 'custom' && range.value) {
    params.date_from = range.value[0]; params.date_to = range.value[1]
  }
  Object.keys(params).forEach(k => (params[k] === '' || params[k] === null) && delete params[k])
  d.value = await api.insights(params)
}

onMounted(async () => {
  categories.value = await api.categories()
  channels.value = await api.channels()
  if (isAdmin.value) users.value = (await api.users()).results
  load()
})

const expPie = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
  series: [{ type: 'pie', radius: ['42%','82%'], label: { fontSize: 14 },
    data: (d.value.expense_by_category||[]).map(x=>({name:x.name,value:x.total})) }],
}))
const incPie = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
  series: [{ type: 'pie', radius: '82%', label: { fontSize: 14 },
    data: (d.value.income_by_category||[]).map(x=>({name:x.name,value:x.total})) }],
}))
</script>
