# 验收关卡

| 关卡 | 状态 | 已验证及待验收 |
|---|---|---|
| G0 工具与引擎 | IN_PROGRESS | 项目级技能手动加载，Blender、MCP 与 Godot 实测。跨引擎 Android 对比缺失。 |
| G1 地理 | IN_PROGRESS | WGS84/UTM 道路、轨道、湖泊与模型定位。尚无实测高程或跨城驾驶验收。 |
| G2 视觉 | FAIL | KLCC 样件完成首轮渲染及修订。照片对照可见大量差距，其余样板未交付。 |
| G3 核心区 | NOT_STARTED | 当前运行范围为 KLCC Park 样件。 |
| G4 轨道 | NOT_STARTED | 有公开路线数据。实体车站、列车、路线、上车、车厢内移动及换乘尚未实现。 |
| G5 高斯 | BLOCKED | 外地实拍样件完成桌面 Raster 视差与遮挡，吉隆坡实拍覆盖 0 平方米，移动端未获通过证据。 |
| G6 UI | IN_PROGRESS | 桌面三语、五个规格截图，部分原生 UI。Android 安全区、多点触控与完整交互矩阵未通过验收。 |
| G7 离线性能 | IN_PROGRESS | 有 APK 基础区域与真实 PCK 导入/校验测试。未完成完整高清分卷、SAF 与性能实测。 |
| G8 最终交付 | BLOCKED | 本地签名 ARM64 候选件静态验签、ZIP/ELF 对齐通过。设备与 GitHub Release 交付未达正式要求。 |
