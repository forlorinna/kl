PROJECT REAL KL / 吉隆坡城市人生
0.1.0-candidate 开发候选

APK 为独立 Android ARM64 包。查看同目录 SHA256SUMS.txt，再从 Android 文件管理器打开 APK。
此版基于 Godot 4.7.2，模板 minSdk 24，targetSdk 36。预期目标仍为 Android 12 及更新版本。
签名与 16 KB 对齐有静态验证。设备运行结果见证据包内 android-smoke.txt；真实手机未测。
完整城市、地铁实体、连续乘车、高清全城分卷及吉隆坡实拍扫描仍未开放。

选择“探索 KLCC”进入室外样件。横屏左下摇杆移动，另一手指拖动视角。点击左上小地图进入本地地图，右上暂停键返回。
桌面验证使用 WASD、Shift、鼠标、M、Esc。标题页可切换简体中文、English、Bahasa Melayu。
“实拍三维样件”使用 Marcel Padilla 的实拍盆栽验证高斯渲染。可拖动视角并开启网格遮挡。
“离线资源”可导入 RealKL-rail-reference-v1.pck。它包含 6 条公开线路的参考线路数据，约 174 KiB，基础 APK 无需该包。
导入成功显示线路数。系统文件选择器可用性取决于平台。Android 文件选择器行为未验证。
地图数据 © OpenStreetMap contributors，ODbL 1.0。轨道参考数据来自 Prasarana 与 Malaysia Government Open API，CC BY 4.0。
摄影天空及部分材质、树木来自 Poly Haven，CC0。详见仓库 data/research 与各文件的许可证。

复建
1. 准备 Godot 4.7.2、同版本 Android 模板、JDK 21、Android CLI、platform-tools 与 Build Tools 36.0.0。
2. 设置 ANDROID_SDK_ROOT 与 Godot EditorSettings 中的 SDK/JDK 路径。从仓库根运行 tools/build_android.sh。
3. 发布版专用密钥须从受控秘密存储提供。当前脚本使用独立本地候选证书，输出不会包含私钥。
4. 可执行 tests/smoke.gd 检查本地游戏状态、移动、语言和资源包；完整命令位于 GitHub CI 文件。
5. 另行提供 Blender 母版归档。data/raw 原始地图文件需从记录的合法来源重获。

Runtime screenshot assets and source references are in docs/evidence.

第二阶段开发候选
从主菜单选择“从文良港出发”，可沿真实路网引导驾驶至市中心的五个目的地。桌面 W 加速、S 刹车、A/D 在车道内微调。Android 使用屏幕上的油门和刹车。
把 RealKL-dataran-art-v1.pck 导入“独立广场历史建筑外观”，可在路线末段查看苏丹阿都沙末大厦外景。项目文档 docs/stage2.md 说明了现场验收、地形与设备测试限制。
