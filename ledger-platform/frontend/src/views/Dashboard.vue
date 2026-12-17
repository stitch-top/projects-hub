<template>
  <div class="fill-page" style="height:100%">
    <el-row :gutter="16" style="flex-shrink:0">
      <el-col :span="6"><div class="stat-card"><div class="label">账号总数</div><div class="value">{{ data.accounts_count || 1 }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">我的账单数</div><div class="value">{{ data.my?.count || 0 }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">我的累计支出</div><div class="value expense money">{{ (data.my?.expense || 0).toFixed(2) }}</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="label">我的累计收入</div><div class="value income money">{{ (data.my?.income || 0).toFixed(2) }}</div></div></el-col>
    </el-row>

    <div class="page-card" style="margin-top:16px;flex:1 1 0;min-height:0;display:flex;flex-direction:column" v-if="data.is_admin">
      <h3 class="page-title">各账号账单汇总</h3>
      <div class="table-fill"><el-table :data="data.accounts" size="small" border height="100%">
        <el-table-column prop="username" label="账号" />
        <el-table-column prop="role" label="角色" width="120" />
        <el-table-column prop="count" label="账单数" width="100" />
        <el-table-column prop="income" label="收入" width="130" class-name="money" />
        <el-table-column prop="expense" label="支出" width="130" class-name="money" />
        <el-table-column prop="balance" label="结余" width="130" class-name="money" />
      </el-table></div>
    </div>

    <el-row :gutter="16" class="fill-row" style="flex:1 1 0;min-height:0">
      <el-col :span="12">
        <div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">本月收支趋势（我的）</h3><div class="chart-fill"><EChart :option="trendOption" height="100%" /></div></div>
      </el-col>
      <el-col :span="12">
        <div class="page-card" style="height:100%;display:flex;flex-direction:column"><h3 class="page-title">支出分类占比（我的）</h3><div class="chart-fill"><EChart :option="pieOption" height="100%" /></div></div>
      </el-col>
    </el-row>
    <p class="tip" style="flex-shrink:0">提示：管理员可在此看到全部账号的账单数量与金额汇总；普通账号仅能看到自己的数据。</p>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { api } from '../api'
import EChart from '../components/EChart.vue'

const data = ref({ my: {}, accounts: [] })
const monthly = ref({ daily: [], by_category_expense: [] })

onMounted(async () => {
  data.value = await api.dashboard()
  monthly.value = await api.monthly()
})

const trendOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['收入', '支出'] },
  grid: { left: 50, right: 20, bottom: 40, top: 40 },
  xAxis: { type: 'category', data: (monthly.value.daily || []).map(d => d.date.slice(5)) },
  yAxis: { type: 'value' },
  series: [
    { name: '收入', type: 'line', smooth: true, data: (monthly.value.daily || []).map(d => d.income) },
    { name: '支出', type: 'line', smooth: true, data: (monthly.value.daily || []).map(d => d.expense) },
  ],
}))

const pieOption = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
  legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'middle' },
  series: [{
    type: 'pie', radius: ['40%', '70%'], center: ['38%', '50%'],
    data: (monthly.value.by_category_expense || []).map(x => ({ name: x.name, value: x.total })),
  }],
}))
</script>
