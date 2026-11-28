import * as Cesium from 'cesium'
import 'cesium/Build/Cesium/Widgets/widgets.css'

const TDT_TK = import.meta.env.VITE_TIANDITU_TK
const TDT_SUBDOMAINS = ['0', '1', '2', '3', '4', '5', '6', '7']

// 天地图 WMTS 瓦片服务（Web 墨卡托，CGCS2000，与 WGS84 成果叠加无 GCJ-02 偏移）
function tiandituProvider(layer) {
  return new Cesium.UrlTemplateImageryProvider({
    url:
      `https://t{s}.tianditu.gov.cn/${layer}_w/wmts?service=wmts&request=GetTile` +
      `&version=1.0.0&LAYER=${layer}&tileMatrixSet=w&FORMAT=tiles` +
      `&TILECOL={x}&TILEROW={y}&TILEMATRIX={z}&tk=${TDT_TK}`,
    subdomains: TDT_SUBDOMAINS,
    tilingScheme: new Cesium.WebMercatorTilingScheme(),
    maximumLevel: 18
  })
}

export function createViewer(container) {
  let baseLayer
  if (TDT_TK) {
    // 已配置天地图密钥：使用在线影像底图
    baseLayer = new Cesium.ImageryLayer(tiandituProvider('img'))
  } else {
    // 未配置密钥：回退到 Cesium 内置离线底图（WGS84，无偏移，仅低精度）
    baseLayer = Cesium.ImageryLayer.fromProviderAsync(
      Cesium.TileMapServiceImageryProvider.fromUrl(
        `${import.meta.env.BASE_URL}cesium/Assets/Textures/NaturalEarthII`
      )
    )
  }

  const viewer = new Cesium.Viewer(container, {
    baseLayer,
    baseLayerPicker: false,
    terrainProvider: new Cesium.EllipsoidTerrainProvider(),
    animation: false,
    timeline: false,
    // 保留绘制缓冲区：保证截图/像素采样可用（文档含场景截图功能）
    contextOptions: {
      webgl: { preserveDrawingBuffer: true }
    }
  })

  // 武汉市中心定位（第一阶段 MVP：定位武汉）
  // 使用垂直俯视，保证 LST 叠加层居中显示；斜视会使地面视点北偏、图层被挤出画面
  viewer.camera.setView({
    destination: Cesium.Cartesian3.fromDegrees(114.3055, 30.5928, 200000),
    orientation: {
      heading: 0,
      pitch: Cesium.Math.toRadians(-90),
      roll: 0
    }
  })

  return viewer
}

// 天地图地名注记（透明 PNG），需在业务叠加层之后调用以保证注记位于最上层
export function addTiandituAnnotation(viewer) {
  if (!TDT_TK) return
  viewer.imageryLayers.addImageryProvider(tiandituProvider('cia'))
}
