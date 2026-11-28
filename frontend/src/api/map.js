// 获取后端发布的地图图层配置
export async function getLayers() {
  const res = await fetch('/api/v1/map/layers')
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  const body = await res.json()
  return body?.data?.layers ?? []
}
