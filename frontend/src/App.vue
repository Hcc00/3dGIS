<template>
  <div class="layout">
    <header class="header">3D-UHI 武汉城市热岛三维可视化</header>
    <div ref="mapRef" class="map"></div>

    <div v-if="lstRecords.length" class="legend-panel">
      <div
        v-for="record in lstRecords"
        :key="record.meta.id"
        class="legend-item"
      >
        <label class="layer-toggle">
          <input
            v-model="record.visible"
            type="checkbox"
            @change="toggleLayer(record)"
          />
          {{ record.meta.name }}（{{ record.meta.date }}）
        </label>
        <div v-if="record.meta.legend" class="legend-body">
          <div class="legend-bar" :style="{ background: gradientCss(record.meta.legend) }"></div>
          <div class="legend-labels">
            <span>{{ record.meta.legend.vmin }} ℃</span>
            <span>{{ record.meta.legend.vmax }} ℃</span>
          </div>
          <div class="legend-note">
            {{ record.meta.date }} ｜ {{ record.meta.legend.stretch }} ｜
            无效数据透明
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, onBeforeUnmount, ref } from 'vue'
import { createViewer } from './cesium/createViewer'
import { loadLayers } from './cesium/layers'

const mapRef = ref(null)
const lstRecords = ref([])
let viewer = null

onMounted(async () => {
  viewer = createViewer(mapRef.value)
  try {
    lstRecords.value = await loadLayers(viewer)
  } catch (err) {
    console.error('图层加载失败', err)
  }
})

onBeforeUnmount(() => {
  if (viewer) viewer.destroy()
})

function toggleLayer(record) {
  record.layer.show = record.visible
}

function gradientCss(legend) {
  const stops = legend.stops
    .map((s) => `${s.color} ${s.position * 100}%`)
    .join(', ')
  return `linear-gradient(to right, ${stops})`
}
</script>

<style>
html,
body,
#app {
  height: 100%;
  margin: 0;
  overflow: hidden;
}
.layout {
  height: 100%;
  display: flex;
  flex-direction: column;
  position: relative;
}
.header {
  height: 40px;
  line-height: 40px;
  padding: 0 12px;
  background: #1f2937;
  color: #fff;
  font-size: 14px;
}
.map {
  flex: 1;
  position: relative;
  /* 防止 Cesium canvas 撑开 flex 子项导致页面出现滚动条 */
  min-height: 0;
  overflow: hidden;
}
.legend-panel {
  position: absolute;
  right: 16px;
  bottom: 16px;
  min-width: 220px;
  padding: 10px 12px;
  background: rgba(31, 41, 55, 0.88);
  color: #fff;
  border-radius: 6px;
  font-size: 12px;
}
.layer-toggle {
  display: block;
  margin-bottom: 6px;
  cursor: pointer;
}
.legend-bar {
  height: 10px;
  border-radius: 4px;
}
.legend-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 2px;
}
.legend-note {
  margin-top: 4px;
  opacity: 0.75;
}
</style>
