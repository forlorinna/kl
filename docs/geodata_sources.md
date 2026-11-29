# 地理、交通及资产来源

- 地理冻结为 2026-11-29 下载批次。WGS84 与 EPSG:32647 投影、固定本地原点和米制方向记录在各 JSON 的 meta 字段。地理范围目前仍是研究包络。垂直基准、城市路层与边界精度待实测。地图署名 © OpenStreetMap contributors，ODbL 1.0。对 Lake Symphony 则另核查 OSM 多边形关系 12236642，保留外圈和岛内圈。
- 道路图保留 OSM 节点 ID、道路标签、桥隧与层级信息。离线参考图保留元数据。仅 KLCC 地表样件以近似平坦基准制作，未推导立交坡度或跨区驾驶。
- 轨道资料来自 Prasarana / Malaysia Government Open API 的静态 GTFS。保留工作日代表车次的正反站序、线路颜色和公开中心线几何。不是实时班次。KLCC LRT 与 Persiaran KLCC MRT 在图中使用不同标识，TRX 两线路也保留各自站点记录。换乘标识、入场/出闸连接与高度有待现场参考。数据许可 CC BY 4.0。
- KLCC 材质摄影扫描为 CC0 的 Poly Haven Asphalt Track、Grass Ground、Grass Concrete Pavement。树位来自 OSM。树形卡片由 Poly Haven Island Tree 02 三维模型在 Blender 烘焙，树种、树高和现场冠形未测绘。
- 摄影天空 Poly Haven Kloofendal 48d Partly Cloudy Pure Sky，CC0，SHA-256 fd94c84997b8a3c353b62c2125a9b44e19509956986a126e472684432a02d798。作为光照参考；拍摄地并非吉隆坡。
- 检索了吉隆坡 photogrammetry、3DGS、城市网格和 LiDAR 公开数据。找到开发参考和其他地区数据；本阶段没有确认可用于训练及游戏再分发的吉隆坡高斯资产。实拍测试的 Houseplant 许可为 CC BY 4.0，作者 Marcel Padilla，依据库内校验值下载。
- 地标逐项来源记录于 data/research/landmark_inventory.csv。首栋建筑的资料与尺寸口径见 assets/source/blender/petronas。

[OSM 地理数据](https://download.geofabrik.de/asia/malaysia-singapore-brunei.html) · [ODbL](https://www.openstreetmap.org/copyright) · [官方 GTFS 说明](https://developer.data.gov.my/realtime-api/gtfs-static.en) · [MRT Kajang](https://www.mymrt.com.my/projects/kajang-line/stations/) · [MRT Putrajaya](https://www.mymrt.com.my/projects/putrajaya-line/stations/) · [实拍 Gaussian 样本](https://github.com/marcelpadilla/splats/tree/data-2026-08-11/data/plant)
