# RealKL 第二阶段执行记录

基础项目保留 KLCC 步行、原生三语界面和摄影高斯测试。新驾驶场景由主菜单进入。线路全长 18,564.068 米，通过 838 段有向 OSM 道路边，依次串联文良港、KLCC、TRX、柏威年、Merdeka 118 与独立广场。驾驶位沿道路左侧连续推进。桌面回归验证了 37,418 个 60 Hz 移动步长，单步位移不超过 0.5 米。引导模式尚未覆盖城市自由驾驶、真实车流和全部路口规制。道路高度、桥墩及附属设施尚未现场校验。

沿线 599 栋上下文建筑采用 OSM 轮廓。205 栋有数字高度标签，其余采用有记录的楼层数换算。街区建筑身份与外观尚未逐栋校准。地表采用实际下载的 Copernicus GLO-30 约 30 米 DSM，包含树和屋顶的影响。道路坡度、桥面与地形接缝仍属估计。地图衍生数据署名 © OpenStreetMap contributors，ODbL 1.0。地形署名 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under Copernicus by the European Union and ESA。确切数据 SHA 与坐标原点见 world/tiles/stage2_corridor.json。

独立广场的苏丹阿都沙末大厦有独立 Blender 母版。依据 OSM 外轮廓、实拍照片及公布的 41 米钟塔高度制作门廊、铜穹顶、砖石和钟面。MCP 实测 1,469 个源网格及 41.0 米高度，运行网格合并为 8 个材质批次。依据照片调整了过亮与裁切构图的问题。建筑照片相机与全部细节仍待校准。渲染和原始照片许可见 evidence/stage2/sultan。

已为全部 22 个地标或片区找到至少一个 OSM 研究候选要素。轮廓和高度标签按源数据保存于 world/tiles/stage2_landmark_references.json。该清单仍需逐栋与现实照片及实测资料校准。

## 引擎和数据

Godot Mobile Vulkan 与 Compatibility OpenGL 在同一 Linux llvmpipe 环境下，运行同样的 KLCC、摄影高斯和遮挡场景。样本固定 960×540、每项 30 帧。外部 GNU time 在复测中核对了进程峰值 RSS，单独的图形显存仍未测得。原始画面和短样本帧时见 stage2_engine_benchmark.csv。本机数据不能用于手机性能排名。两个 Godot 后端也分别生成了通过静态检查的 ARM64 APK。Unity 6.3.29f1 编辑器已经安装并实际启动，URP 项目止于无有效编辑器许可。UE5 Linux 官方下载需要 Epic 账号，当前 GitHub 凭据无法读取官方 UnrealEngine 仓库。最终引擎选型未定。

吉隆坡真实摄影高斯覆盖仍为 0 平方米。核查 GitHub、Hugging Face、Zenodo、Figshare、MYSA 及学术线索的结果见 stage2_scan_audit.csv。Dataran 的照片仅用于几何和材质校准，植物高斯继续用于独立技术对照。

## 资源、打包及发布

新增独立 Dataran PCK，包含历史建筑 GLB 和纹理，APK 内保留路线。导入检查固定版本文件长度、磁盘空间和 SHA-256，保留中断临时文件，通过原子改名安装。回归测试实际写入 524,288 字节后续传、校验并从资源包实例化三维几何。已用导出的 Linux 游戏 PCK 加载建筑，并经游戏相机截图。当前只交付轨道参考卷和该建筑卷。全城流式加载、多卷管理和 Android SAF 尚未验收。

项目与 CI 位于 forlorinna/kl。GitHub 官方工作流令牌已完成 0.2.1 候选的预发行上传、重新下载和 SHA-256 复核（[工作流](https://github.com/forlorinna/kl/actions/runs/46216689442)）。本地签名和 CI 测试签名的安装链路分别记录。原生 ARM64 手机和 16 KiB 页 Android 实机启动未验证。

## 未完成验收

摄影级全城外观、22 个核心地标、实拍本地高斯、完整轨道交通、四片区步行录像、实时天气和全城高清流式资源尚未交付。本阶段的地理驾驶场景、地标外观和 APK 均为开发候选。

## Android 图形兼容修复

0.2.0 Compatibility 对照包的托管 Android 16 安装、覆盖升级及输入日志已验证。视觉复核发现 SwiftShader 的 GLES3 场景和 UI 着色器链接失败。0.2.1 将手机候选切到 Godot Mobile Vulkan。Android 16 Google APIs 模拟器启动、同证书 versionCode 1→3 覆盖安装、飞行模式冷启动和驾驶场景加载均有日志。旧工作流采用 x86_64 4 KiB 客户机的 ARM64 转译，SwiftShader 和 Lavapipe 分别出现 Vulkan 提交错误和黑帧或不可用输出。Android 17 Google APIs 能启动，但 PackageManager 对两种安装方式均返回 Broken pipe。Android 17 Google ATD 也能启动，但它只公布 x86_64 ABI。此处失败的 ARM64 构建未获 Android 画面验收。[GLES 上游问题](https://github.com/godotengine/godot/issues/109550) · [64ac8d6 工作流](https://github.com/forlorinna/kl/actions/runs/46217205403) · [ARM64 Lavapipe 对照](https://github.com/forlorinna/kl/actions/runs/46217526821)

仓库集成读取 Actions 签名秘密公钥的请求返回 403，未设置仓库签名秘密。发布候选的 0.1 升级基线和 0.2.1 均由同一次 CI 构建的独立测试证书签署。它们与此前单独发布的 CI 候选具有不同的证书。共享工作区的本地 APK 继续使用第一阶段本地签名。
