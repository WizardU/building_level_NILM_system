<template>
  <div class="fleet-container">
    <!-- 顶部标题栏 -->
    <div class="fleet-header mb-15">
      <div class="title-left">
        <span class="title-icon">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>
          </svg>
        </span>
        <span class="title-text">
          {{ isZh ? '分项家电监测' : 'Monitored Appliance Fleet' }}
        </span>
      </div>
      <el-tag type="success" effect="plain" round class="status-tag">
        {{ isZh ? '100% 自动解算中' : '100% Auto Disaggregating' }}
      </el-tag>
    </div>

    <!-- 家电状态卡片网格 (2列布局) -->
    <el-row :gutter="20">
      <el-col :span="12" v-for="item in applianceList" :key="item.key" class="mb-20">
        <div class="appliance-card" :class="{ 'is-running': item.status === 'ON' }">
          
          <!-- 卡片头部：图标、名称、状态标签 -->
          <div class="card-header">
            <div class="info-left">
              <!-- 精致 SVG 图标容器 -->
              <div class="appliance-icon-wrapper" :class="item.key">
                <component :is="getApplianceSvg(item.key)" />
              </div>
              <div>
                <div class="cn-name">{{ getApplianceName(item) }}</div>
              </div>
            </div>

            <!-- 运行/待机状态标签 -->
            <el-tag 
              size="small" 
              :type="item.status === 'ON' ? 'success' : 'info'" 
              effect="light" 
              round
            >
              {{ item.status === 'ON' ? (isZh ? '运行中 (ON)' : 'Running (ON)') : (isZh ? '待机 (OFF)' : 'Standby (OFF)') }}
            </el-tag>
          </div>

          <!-- 卡片中部：实时功率与今日能耗 -->
          <div class="card-body">
            <div class="power-display">
              <span class="power-val">{{ item.power }}</span>
              <span class="power-unit">{{ isZh ? '瓦 (W)' : 'W' }}</span>
            </div>
            <div class="energy-display">
              {{ isZh ? '今日耗电：' : 'Today: ' }}<span class="energy-val">{{ item.todayKWh }} kWh</span>
            </div>
          </div>

          <!-- 卡片底部：AI 模型预测置信度进度条 -->
          <div class="card-footer">
            <div class="confidence-text">
              <span>{{ isZh ? '模型预测置信度 (Confidence)' : 'Model Confidence' }}</span>
              <span class="confidence-num" :class="{ 'high-conf': item.confidence > 90 }">{{ item.confidence }}%</span>
            </div>
            <div class="progress-bar-bg">
              <div 
                class="progress-bar-fill" 
                :style="{ width: item.confidence + '%', background: item.status === 'ON' ? '#0EA5E9' : '#CBD5E1' }"
              ></div>
            </div>
          </div>

        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, h } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  list: {
    type: Array,
    default: () => []
  }
})

const { locale, t, te } = useI18n()
const isZh = computed(() => locale.value === 'zh')

// 各大电器的定制 SVG 图标渲染函数
const getApplianceSvg = (key) => {
  const normalized = keyNormalizedMap[key] || key
  switch (normalized) {
    case 'fridge':
      return () => h('svg', { viewBox: '0 0 24 24', width: '22', height: '22', fill: 'none', stroke: 'currentColor', 'stroke-width': '2' }, [
        h('rect', { x: '5', y: '2', width: '14', height: '20', rx: '2' }),
        h('line', { x1: '5', y1: '10', x2: '19', y2: '10' }),
        h('line', { x1: '9', y1: '5', x2: '9', y2: '8' }),
        h('line', { x1: '9', y1: '13', x2: '9', y2: '17' })
      ])
    case 'kettle':
      return () => h('svg', { viewBox: '0 0 24 24', width: '22', height: '22', fill: 'none', stroke: 'currentColor', 'stroke-width': '2' }, [
        h('path', { d: 'M6 10h11a2 2 0 012 2v7a2 2 0 01-2 2H7a2 2 0 01-2-2v-6a3 3 0 013-3z' }),
        h('path', { d: 'M9 6h5v4H9z' }),
        h('path', { d: 'M19 13h2a1 1 0 011 1v3a1 1 0 01-1 1h-2' })
      ])
    case 'microwave':
      return () => h('svg', { viewBox: '0 0 24 24', width: '22', height: '22', fill: 'none', stroke: 'currentColor', 'stroke-width': '2' }, [
        h('rect', { x: '2', y: '4', width: '20', height: '15', rx: '2' }),
        h('rect', { x: '5', y: '7', width: '10', height: '9', rx: '1' }),
        h('circle', { cx: '18', cy: '8', r: '1' }),
        h('circle', { cx: '18', cy: '12', r: '1' }),
        h('line', { x1: '16', y1: '16', x2: '20', y2: '16' })
      ])
    case 'dishwasher':
      return () => h('svg', { viewBox: '0 0 24 24', width: '22', height: '22', fill: 'none', stroke: 'currentColor', 'stroke-width': '2' }, [
        h('rect', { x: '3', y: '3', width: '18', height: '18', rx: '2' }),
        h('line', { x1: '3', y1: '8', x2: '21', y2: '8' }),
        h('circle', { cx: '8', cy: '14', r: '2' }),
        h('circle', { cx: '16', cy: '14', r: '2' })
      ])
    case 'washer':
    default:
      return () => h('svg', { viewBox: '0 0 24 24', width: '22', height: '22', fill: 'none', stroke: 'currentColor', 'stroke-width': '2' }, [
        h('rect', { x: '3', y: '3', width: '18', height: '18', rx: '2' }),
        h('circle', { cx: '12', cy: '13', r: '5' }),
        h('path', { d: 'M12 10a3 3 0 00-3 3' }),
        h('circle', { cx: '7', cy: '6', r: '1' })
      ])
  }
}

// 统一映射字典
const keyNormalizedMap = {
  'fridge': 'fridge',
  'Smart Refrigerator': 'fridge',
  'kettle': 'kettle',
  'Electric Kettle': 'kettle',
  'microwave': 'microwave',
  'Microwave': 'microwave',
  'dishwasher': 'dishwasher',
  'Dishwasher': 'dishwasher',
  'washer': 'washer',
  'washingMachine': 'washer',
  'Washing Machine': 'washer',
  '滚筒洗衣机': 'washer'
}

// 优化的丰满 Mock 数据（非全零，模拟真实监控状态）
const defaultList = [
  { key: 'fridge', nameZh: '智能冰箱', nameEn: 'Fridge', status: 'ON', power: 124, todayKWh: 1.85, confidence: 98.5 },
  { key: 'washer', nameZh: '滚筒洗衣机', nameEn: 'Washing Machine', status: 'ON', power: 423, todayKWh: 1.65, confidence: 96.0 },
  { key: 'kettle', nameZh: '电热水壶', nameEn: 'Kettle', status: 'OFF', power: 0, todayKWh: 0.75, confidence: 92.0 },
  { key: 'dishwasher', nameZh: '洗碗机', nameEn: 'Dishwasher', status: 'OFF', power: 0, todayKWh: 1.82, confidence: 94.0 },
  { key: 'microwave', nameZh: '微波炉', nameEn: 'Microwave', status: 'OFF', power: 0, todayKWh: 0.45, confidence: 90.0 }
]

// 响应式解析数据源
const applianceList = computed(() => {
  if (props.list && props.list.length > 0) {
    return props.list.map(item => ({
      key: item.key || item.name,
      nameZh: item.nameZh || item.name || '未知电器',
      nameEn: item.nameEn || item.key || 'Appliance',
      status: item.status || (item.power > 0 ? 'ON' : 'OFF'),
      power: item.power !== undefined ? item.power : 0,
      todayKWh: item.todayKWh || item.kWh || 0.0,
      confidence: item.confidence || 90.0
    }))
  }
  return defaultList
})

const getApplianceName = (item) => {
  const normalizedKey = keyNormalizedMap[item.key] || keyNormalizedMap[item.nameZh] || item.key
  if (normalizedKey && te(`appliances.${normalizedKey}`)) {
    return t(`appliances.${normalizedKey}`)
  }
  return isZh.value ? (item.nameZh || item.key) : (item.nameEn || item.key)
}
</script>

<style scoped>
.fleet-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.title-left {
  font-weight: 700;
  font-size: 15px;
  color: #1E293B;
  display: flex;
  align-items: center;
  gap: 8px;
}
.title-icon {
  display: flex;
  align-items: center;
  color: #0D9488;
}
.appliance-card {
  background: #FFFFFF;
  border-radius: 14px;
  border: 1px solid #E2E8F0;
  padding: 18px;
  position: relative;
  overflow: hidden;
  transition: all 0.3s ease;
}
.appliance-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
}
.appliance-card.is-running {
  border-color: #38BDF8;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.info-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
/* SVG 图标个性化背景框 */
.appliance-icon-wrapper {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #F1F5F9;
  color: #64748B;
  transition: all 0.3s ease;
}
.appliance-card.is-running .appliance-icon-wrapper {
  background: #E0F2FE;
  color: #0284C7;
}
.cn-name {
  font-size: 16px;
  font-weight: 700;
  color: #0F172A;
}
.en-name {
  font-size: 12px;
  color: #94A3B8;
}
.card-body {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 14px;
  padding-bottom: 10px;
  border-bottom: 1px dashed #F1F5F9;
}
.power-display {
  display: flex;
  align-items: baseline;
  gap: 4px;
}
.power-val {
  font-size: 28px;
  font-weight: 800;
  color: #0F172A;
}
.power-unit {
  font-size: 13px;
  color: #64748B;
}
.energy-display {
  font-size: 13px;
  color: #64748B;
}
.energy-val {
  font-weight: 600;
  color: #0F172A;
}
.card-footer {
  font-size: 12px;
}
.confidence-text {
  display: flex;
  justify-content: space-between;
  color: #64748B;
  margin-bottom: 6px;
}
.confidence-num {
  font-weight: 600;
  color: #0F172A;
}
.high-conf {
  color: #0284C7;
}
.progress-bar-bg {
  width: 100%;
  height: 6px;
  background: #F1F5F9;
  border-radius: 3px;
  overflow: hidden;
}
.progress-bar-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.4s ease;
}
.mb-15 { margin-bottom: 15px; }
.mb-20 { margin-bottom: 20px; }
</style>