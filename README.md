# 3D-UHI · 武汉城市热岛三维可视化与空间分析系统

基于 **CesiumJS + FastAPI + 多源遥感数据** 的城市热岛效应（UHI）三维可视化与空间分析系统。研究区域为中国湖北省武汉市，核心数据为 Landsat 8/9 地表温度（LST）产品，实现从遥感影像处理到三维场景展示的全链路闭环。

> 当前进度：**第一阶段 MVP 已跑通**——Landsat LST 处理 → 成果发布 → Cesium 三维叠加 + 图例。更多分析模块见下文路线图。

## 一、技术架构

| 层次 | 技术 |
|------|------|
| 前端 | Vue 3、CesiumJS 1.147、Vite、Element Plus（预留）、ECharts（预留） |
| 后端 | Python 3.13、FastAPI、Rasterio、GeoPandas、NumPy、Pillow |
| 空间数据 | Landsat C2 L2（ST_B10）、ECOSTRESS、武汉行政区划矢量、天地图底图 |
| 底图服务 | 天地图 `img_w` 影像 + `cia_w` 地名注记（CGCS2000，无 GCJ-02 偏移） |
| 数据库（规划） | PostgreSQL + PostGIS、Redis、MinIO |

## 二、目录结构

```
3dGIS/
├── backend/                    # Python 后端
│   ├── app/
│   │   ├── main.py             # FastAPI 入口：CORS、/data 静态挂载
│   │   ├── api/                # REST 接口：/api/v1/health、/api/v1/map/layers
│   │   ├── core/config.py      # 配置（数据目录等）
│   │   ├── algorithms/
│   │   │   ├── lst.py          # LST 处理：QA 掩膜→温度转换→行政区裁剪→统计→COG
│   │   │   └── publish.py      # 成果发布：重投影 4326→P2/P98 色带→PNG+meta.json
│   │   ├── models/ schemas/ services/ workers/ utils/   # 预留模块
│   ├── tests/test_lst.py       # 算法单元测试
│   ├── data/                   # 处理与发布成果（已被 .gitignore 忽略）
│   ├── requirements.txt
│   └── environment.yml         # Conda 环境（推荐 GDAL 栈）
├── frontend/                   # 前端
│   ├── src/
│   │   ├── App.vue             # 布局、图例面板、图层开关
│   │   ├── cesium/createViewer.js  # Cesium 初始化、天地图/离线底图、武汉定位
│   │   ├── cesium/layers.js        # 叠加层加载
│   │   └── api/map.js              # 后端接口封装
│   ├── vite.config.js          # 含 /api、/data 代理到后端
│   └── .env                    # 天地图密钥（不上传仓库）
├── 开发文档_优化稿_V1.1.docx     # 完整开发文档
└── README.md
```

## 三、已实现功能

- **Landsat LST 处理**：读取 `ST_B10`，依据 USGS 公式 `LST_C = DN × 0.00341802 + 149.0 − 273.15` 转摄氏度；`QA_PIXEL` 剔除云/卷云/云影/膨胀云；按武汉 13 区行政边界裁剪；输出均值/极值/标准差/有效像元统计与 COG。
- **成果发布**：重投影至 EPSG:4326，P2–P98 拉伸，蓝-青-黄-橙-红色带，无效像元透明，生成叠加 PNG 与 `meta.json`（含边界、图例、统计）。
- **后端服务**：`/api/v1/map/layers` 返回图层配置，`/data/...` 静态提供成果，含统一返回结构与健康检查。
- **三维可视化**：天地图卫星影像底图 + 中文地名注记；LST 温度半透明叠加；图例面板（色带、温度范围、日期、无效透明说明）与图层开关；相机定位武汉全市俯视。
- **算法测试**：温度转换、填充值、云掩膜单元测试。

## 四、启动方法

### 1. 准备数据（本地）

在 `backend/` 下准备原始数据后执行处理与发布（路径按实际修改）：

```bash
# 处理 Landsat 场景：ST_B10 + QA_PIXEL + 行政边界 -> LST COG + 统计
python -m app.algorithms.lst \
  --st-b10 "原始数据/LC08_..._ST_B10.TIF" \
  --qa-pixel "原始数据/LC08_..._QA_PIXEL.TIF" \
  --boundary "原始数据/武汉行政区划矢量图.shp" \
  --out-tif "data/processed/lst/20250817/LC08_20250817_LST_C.tif" \
  --stats-json "data/processed/lst/20250817/stats_20250817.json"

# 发布为 Web 叠加 PNG + 元数据
python -m app.algorithms.publish \
  --lst-tif "data/processed/lst/20250817/LC08_20250817_LST_C.tif" \
  --out-dir "data/published/lst/20250817" \
  --date "20250817"
```

### 2. 启动后端（端口 8000）

```bash
cd backend
# 方式一：pip
pip install -r requirements.txt
# 方式二：Conda（推荐，GDAL 栈更稳）
# conda env create -f environment.yml && conda activate uhi-wuhan

python -m uvicorn app.main:app --reload --port 8000
```

验证：`http://localhost:8000/api/v1/health` 返回 `status: up`。

### 3. 配置天地图密钥

申请浏览器端 `tk`：<https://console.tianditu.gov.cn/>（创建应用 → 浏览器端）。

在 `frontend/.env` 中填写（该文件被 `.gitignore` 忽略，不会上传）：

```
VITE_TIANDITU_TK=你的密钥
```

> 不填写也能运行，自动回退到内置离线低精度底图。

### 4. 启动前端（端口 5173）

```bash
cd frontend
npm install
npm run dev
```

打开 **http://localhost:5173/** 即可看到武汉三维场景与 LST 温度叠加。

## 五、当前成果

以 **2025-08-17 Landsat 8** 场景为例（整景云量 0.8%）：

- 武汉市地表均温 **41.26 ℃**，范围 29.5–76.7 ℃，有效像元约 875 万
- 叠加显示：中心城区红色高温带沿长江两岸分布，长江呈蓝色低温廊道穿城，东湖等水体为冷区，热岛格局清晰

## 六、路线图（规划功能）

- 多时相 LST 对比与动画（2025-04-28 场景与北京三号影像时相匹配）
- 13 区 / 缓冲区温度统计与图表、热岛分级与 SUHII 计算
- 建筑高度转 3D Tiles，三维建筑体块与热环境关联分析
- PostgreSQL/PostGIS 数据管理、用户权限、任务与报告管理
- 绿地/水体/建成环境影响因素建模

## 七、注意事项

- **LST ≠ 气温**：本系统为地表温度，与气象站空气温度、高温预警不同，成果需注明"地表温度"。
- **坐标一致性**：底图与成果统一 WGS84/CGCS2000，不使用 GCJ-02 底图叠加，避免偏移。
- **云掩膜**：分析前必须执行 `QA_PIXEL` 掩膜并报告有效像元比例。
- **密钥安全**：天地图 `tk` 仅保存在本地 `frontend/.env`，请勿提交到仓库。
