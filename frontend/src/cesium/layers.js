import * as Cesium from 'cesium'
import { getLayers } from '../api/map.js'
import { addTiandituAnnotation } from './createViewer.js'

// 根据后端图层配置向 Cesium 添加叠加层，返回便于图例与开关控制的记录
export async function loadLayers(viewer) {
  const layers = await getLayers()
  const records = []
  for (const meta of layers) {
    if (meta.type !== 'singleTile') continue
    const [west, south, east, north] = meta.rectangle
    // Cesium 1.147：构造函数强制要求 tileWidth/tileHeight，改用 fromUrl 自动读取尺寸
    const provider = await Cesium.SingleTileImageryProvider.fromUrl(meta.url, {
      rectangle: Cesium.Rectangle.fromDegrees(west, south, east, north)
    })
    const layer = viewer.imageryLayers.addImageryProvider(provider)
    layer.alpha = meta.alpha ?? 1.0
    records.push({ meta, layer, visible: true })
  }
  // 地名注记置于业务图层之上
  addTiandituAnnotation(viewer)
  return records
}
