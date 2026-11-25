<template>
  <div ref="chartRef" style="width: 100%; height: 350px;"></div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import * as echarts from 'echarts'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  dates: { type: Array, required: true },
  energyData: { type: Array, required: true }
})

const { locale, t, te } = useI18n()
const chartRef = ref(null)
let chartInstance = null

// 根据当前语言生成图表 Option
const getOption = (dates, energyData) => {
  const isZh = locale.value === 'zh'
  
  // 翻译或 fallback
  const seriesName = te('analytics.dailyConsumption') ? t('analytics.dailyConsumption') : (isZh ? '每日耗电量' : 'Daily Consumption')
  const yAxisName = isZh ? '电量 (kWh)' : 'Energy (kWh)'

  return {
    tooltip: { 
      trigger: 'axis', 
      formatter: '{b}: {c} kWh' 
    },
    grid: { top: 30, left: '3%', right: '4%', bottom: '10%', containLabel: true },
    xAxis: { type: 'category', data: dates },
    yAxis: { type: 'value', name: yAxisName },
    series: [
      {
        name: seriesName,
        type: 'bar',
        barWidth: '40%',
        data: energyData,
        itemStyle: {
          color: '#38BDF8',
          borderRadius: [4, 4, 0, 0]
        }
      }
    ]
  }
}

const renderChart = () => {
  if (chartInstance) {
    chartInstance.setOption(getOption(props.dates, props.energyData))
  }
}

onMounted(() => {
  if (!chartRef.value) return
  chartInstance = echarts.init(chartRef.value)
  renderChart()
})

// 监听数据变化重新渲染
watch([() => props.dates, () => props.energyData], () => renderChart(), { deep: true })

// 监听语言切换（locale 改变时重新渲染图表文字）
watch(locale, () => renderChart())
</script>