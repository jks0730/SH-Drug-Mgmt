<template>
  <el-card class="map-card">
    <template #header>
      <div class="card-header">
        <span>供应商地图</span>
        <div>
          <el-tag v-if="allSuppliers.length > 0" type="info">
            共 {{ allSuppliers.length }} 个供应商
          </el-tag>
          <el-tag v-if="searchResult && searchResult.filtered > 0" type="success" style="margin-left: 10px">
            匹配 {{ searchResult.filtered }} 个
          </el-tag>
        </div>
      </div>
    </template>

    <div class="map-container">
      <div id="amap-container" style="width: 100%; height: 600px;"></div>
      <div class="map-legend">
        <div class="legend-item">
          <img :src="pharmacyIcon" class="legend-img" alt="我的位置" />
          <span>我的位置</span>
        </div>
        <div class="legend-item">
          <img :src="supplierNormalIcon" class="legend-img" alt="普通供应商" />
          <span>普通供应商</span>
        </div>
        <div class="legend-item">
          <img :src="supplierMatchedIcon" class="legend-img" alt="匹配的供应商" />
          <span>匹配的供应商</span>
        </div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { loadAmap } from '@/utils/amapLoader'

const props = defineProps({
  allSuppliers: {
    type: Array,
    default: () => []
  },
  myLocation: {
    type: Object,
    default: null
  },
  searchResult: {
    type: Object,
    default: null
  },
  pharmacyIcon: { type: String, required: true },
  supplierNormalIcon: { type: String, required: true },
  supplierMatchedIcon: { type: String, required: true },
  defaultCenter: {
    type: Array,
    default: () => [116.397128, 39.916527]
  }
})

let map = null
let markers = []
let polylines = []

// 清除所有标记和路径
const clearMarkers = () => {
  if (markers.length > 0) {
    map.remove(markers)
    markers = []
  }
  if (polylines.length > 0) {
    map.remove(polylines)
    polylines = []
  }
}

// 更新地图标记
const updateMapMarkers = () => {
  if (!map) return

  clearMarkers()

  const allPoints = []
  const matchedSupplierIds = new Set(
    props.searchResult?.suppliers?.map(s => s.id) || []
  )

  // 添加药店标记（红色）
  if (props.myLocation?.has_location) {
    const pharmacyMarker = new AMap.Marker({
      position: [props.myLocation.longitude, props.myLocation.latitude],
      title: '我的位置',
      icon: new AMap.Icon({
        size: new AMap.Size(40, 40),
        image: props.pharmacyIcon,
        imageSize: new AMap.Size(40, 40)
      }),
      offset: new AMap.Pixel(-20, -20),
      zIndex: 200
    })

    markers.push(pharmacyMarker)
    allPoints.push([props.myLocation.longitude, props.myLocation.latitude])

    // 添加药店信息窗口
    const pharmacyInfo = new AMap.InfoWindow({
      content: `
        <div style="padding: 12px;">
          <h4 style="margin: 0 0 10px 0; color: #ef4444; font-size: 16px;">📍 ${props.myLocation.name}</h4>
          <p style="margin: 5px 0;">地址: ${props.myLocation.address}</p>
          <p style="margin: 5px 0;">经度: ${props.myLocation.longitude.toFixed(6)}</p>
          <p style="margin: 5px 0;">纬度: ${props.myLocation.latitude.toFixed(6)}</p>
        </div>
      `
    })

    pharmacyMarker.on('click', () => {
      pharmacyInfo.open(map, pharmacyMarker.getPosition())
    })
  }

  // 添加供应商标记
  props.allSuppliers.forEach((supplier) => {
    if (!supplier.longitude || !supplier.latitude) return

    const isMatched = matchedSupplierIds.has(supplier.id)
    const matchedSupplier = props.searchResult?.suppliers?.find(s => s.id === supplier.id)

    // 根据是否匹配使用不同的图标和大小
    const iconSize = isMatched ? 36 : 28
    const iconColor = isMatched ? '#4096ff' : '#999999'
    const zIndex = isMatched ? 150 : 100

    const supplierMarker = new AMap.Marker({
      position: [supplier.longitude, supplier.latitude],
      title: supplier.name,
      icon: new AMap.Icon({
        size: new AMap.Size(iconSize, iconSize),
        image: isMatched ? props.supplierMatchedIcon : props.supplierNormalIcon,
        imageSize: new AMap.Size(iconSize, iconSize)
      }),
      offset: new AMap.Pixel(-iconSize / 2, -iconSize / 2),
      zIndex: zIndex
    })

    markers.push(supplierMarker)
    allPoints.push([supplier.longitude, supplier.latitude])

    // 构建信息窗口内容
    let inventoryHtml = ''
    if (isMatched && matchedSupplier?.inventory) {
      const inv = matchedSupplier.inventory
      inventoryHtml = `
        <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid #eee;">
          <p style="margin: 5px 0; font-weight: bold; color: #4096ff;">💊 库存药品</p>
          <p style="margin: 5px 0; padding-left: 10px;">${inv.drug_info?.generic_name || ''} (${inv.drug_info?.brand_name || ''})</p>
          <p style="margin: 5px 0; padding-left: 10px; font-size: 12px;">${inv.drug_info?.specification || ''}</p>
          <p style="margin: 5px 0;"><strong>库存:</strong> <span style="color: #67c23a;">${inv.quantity}</span></p>
          <p style="margin: 5px 0;"><strong>价格:</strong> <span style="color: #f56c6c; font-weight: bold;">¥${inv.unit_price}</span></p>
          <p style="margin: 5px 0;"><strong>距离:</strong> <span style="color: #409eff;">${matchedSupplier.distance_text}</span></p>
        </div>
      `
    }

    // 地理编码标识
    const geocodedBadge = supplier.geocoded
      ? '<span style="background: #fef0c7; color: #9c6400; padding: 2px 8px; border-radius: 4px; font-size: 12px; margin-left: 8px;">📍 地址解析</span>'
      : ''

    // 添加供应商信息窗口
    const supplierInfo = new AMap.InfoWindow({
      content: `
        <div style="padding: 12px; min-width: 260px;">
          <h4 style="margin: 0 0 10px 0; color: ${iconColor}; font-size: 16px;">
            ${isMatched ? '🏭' : '⚪'} ${supplier.name} ${geocodedBadge}
          </h4>
          <p style="margin: 5px 0;"><strong>地址:</strong> ${supplier.address}</p>
          <p style="margin: 5px 0;"><strong>联系人:</strong> ${supplier.contact_person}</p>
          <p style="margin: 5px 0;"><strong>电话:</strong> ${supplier.contact_phone}</p>
          ${inventoryHtml}
        </div>
      `
    })

    supplierMarker.on('click', () => {
      supplierInfo.open(map, supplierMarker.getPosition())
    })

    // 如果是匹配的供应商且有药店位置，绘制路径
    if (isMatched && props.myLocation?.has_location && matchedSupplier) {
      const path = [
        [props.myLocation.longitude, props.myLocation.latitude],
        [supplier.longitude, supplier.latitude]
      ]

      const polyline = new AMap.Polyline({
        path: path,
        strokeColor: '#4096ff',
        strokeWeight: 3,
        strokeOpacity: 0.6,
        strokeStyle: 'solid',
        zIndex: 50
      })

      polylines.push(polyline)
    }
  })

  // 将所有标记和路径添加到地图
  if (markers.length > 0) map.add(markers)
  if (polylines.length > 0) map.add(polylines)

  // 自动调整视野以包含所有标记
  if (allPoints.length > 0) {
    if (allPoints.length === 1) {
      try {
        map.setCenter(allPoints[0])
        map.setZoom(14)
      } catch (e) {
        map.setFitView(markers, false, [50, 50, 50, 50])
      }
    } else {
      map.setFitView(markers, false, [50, 50, 50, 50])
    }
  }
}

// 暴露方法供父组件调用
defineExpose({ updateMapMarkers })

// 初始化地图
const initMap = async () => {
  try {
    await loadAmap()
  } catch (error) {
    ElMessage.error(error.message || '地图加载失败，请刷新页面重试')
    return
  }

  map = new AMap.Map('amap-container', {
    zoom: 11,
    center: props.myLocation?.has_location
      ? [props.myLocation.longitude, props.myLocation.latitude]
      : props.defaultCenter,
    viewMode: '2D'
  })

  // 添加缩放控件
  try {
    if (AMap.Scale) map.addControl(new AMap.Scale())
  } catch (err) {
    ElMessage.warning('地图缩放控件初始化失败')
  }

  try {
    if (AMap.ToolBar) map.addControl(new AMap.ToolBar())
  } catch (err) {
    ElMessage.warning('地图工具栏初始化失败')
  }

  // 等待地图 ready 后更新标记
  map.on && map.on('complete', () => {
    try { updateMapMarkers() } catch (e) {
      ElMessage.warning('地图标记更新失败')
    }
  })
}

// 监听关键依赖变化，自动刷新标记
watch(
  () => [props.allSuppliers, props.searchResult, props.myLocation],
  () => { if (map) updateMapMarkers() },
  { deep: false }
)

onMounted(async () => {
  await nextTick()
  await initMap()

  // 容错回退：若 map 短时内未触发 complete，延时再尝试更新标记
  setTimeout(() => {
    try { updateMapMarkers() } catch (e) {
      ElMessage.warning('地图标记更新失败')
    }
  }, 800)
})

onBeforeUnmount(() => {
  if (map) {
    map.destroy()
    map = null
  }
})
</script>

<style scoped>
.map-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.map-container {
  margin: 20px 0;
}

.map-legend {
  margin-top: 10px;
  display: flex;
  gap: 20px;
  padding: 10px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 5px;
}

.legend-img {
  width: 20px;
  height: 20px;
  display: inline-block;
  vertical-align: middle;
  border-radius: 50%;
}
</style>
