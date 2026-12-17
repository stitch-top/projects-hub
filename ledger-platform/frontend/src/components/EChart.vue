<template>
  <div ref="el" :style="{ width: '100%', height: height }"></div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  option: { type: Object, required: true },
  height: { type: String, default: 'var(--chart-h, 340px)' },
})
const el = ref()
let chart = null
let ro = null

function render() {
  if (!chart) chart = echarts.init(el.value)
  chart.setOption(props.option, true)
  resize()
}

onMounted(async () => {
  await nextTick()
  render()
  window.addEventListener('resize', resize)
  // 容器尺寸变化（如 flex 铺满后高度确定）时同步重绘，避免初始 0 高度
  if (window.ResizeObserver && el.value) {
    ro = new ResizeObserver(() => resize())
    ro.observe(el.value)
  }
})
watch(() => props.option, render, { deep: true })
onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  if (ro) ro.disconnect()
  if (chart) chart.dispose()
})
function resize() { if (chart) chart.resize() }
</script>
