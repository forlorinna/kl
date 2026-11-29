# 引擎实测记录

| 候选 | 执行结果 | Android 对比 |
|---|---|---|
| Unreal Engine 5 | 先检查 Linux 官方发行，入口重定向到 Epic 登录。GitHub 源码在当前账号下返回仓库不可见。 | 无可用引擎安装或 APK。 |
| Unity 6 LTS + URP | 安装并启动已校验的 Unity Hub 4.0.2。该版本的编辑器 CLI 需要另装，系统中无已激活编辑器。所查 UnityGaussianSplatting 仓库的桌面支持不能作为 Android 验证。 | 无可比较 APK。 |
| Godot 4.7.2 | 同版本模板已安装。Linux llvmpipe OpenGL Compatibility 实际运行了 KLCC 场景和真实 3DGS 遮挡样件。输出 ARM64 单包。 | 签名与 ZIP/ELF 16 KB 静态校验见 evidence。设备结论以 Android 测试日志为准。 |

本候选采用 Godot Compatibility，GDGS 固定为 Raster。暂定结论来自实际可构建和桌面运行的条件。没有同机位、同设备的三引擎 APK 差分数据，因此未评分，最终引擎决策仍待实际设备比较。

官方文档

- [Unreal Engine Mobile](https://dev.epicgames.com/documentation/en-us/unreal-engine/mobile-feature-levels-and-rendering-modes-in-unreal-engine)
- [Unity Hub CLI](https://docs.unity3d.com/hub/unity-cli)
- [Godot 渲染器](https://docs.godotengine.org/en/stable/tutorials/rendering/renderers.html)
- [GDGS](https://github.com/ReconWorldLab/godot-gaussian-splatting/tree/c22024b33a24e06d8629c654825fabd0485b2dba)
