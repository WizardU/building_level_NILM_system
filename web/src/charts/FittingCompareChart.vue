<template>
  <div ref="chartRef" style="width: 100%; height: 350px;"></div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  data: { type: Object, required: true }
})

const chartRef = ref(null)
let chartInstance = null

// 生成图表配置
const getOption = (data) => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['Ground Truth (真实值)', 'Prediction (预测值)'], bottom: 0 },
  grid: { top: 30, left: '3%', right: '4%', bottom: '15%', containLabel: true },
  xAxis: { type: 'category', data: data.timestamps || [] },
  yAxis: { type: 'value', name: 'Power (W)' },
  series: [
    {
      name: 'Ground Truth (真实值)',
      type: 'line',
      data: data.groundTruth || [],
      itemStyle: { color: '#94A3B8' },
      lineStyle: { width: 2, type: 'dashed' },
      showSymbol: false
    },
    {
      name: 'Prediction (预测值)',
      type: 'line',
      data: data.prediction || [],
      itemStyle: { color: '#38BDF8' },
      lineStyle: { width: 2.5 },
      showSymbol: false
    }
  ]
})

onMounted(() => {
  if (!chartRef.value) return
  chartInstance = echarts.init(chartRef.value)
  chartInstance.setOption(getOption(props.data))
})

watch(() => props.data, (newData) => {
  if (chartInstance) {
    chartInstance.setOption(getOption(newData))
  }
}, { deep: true })
</script>