# Android 模拟器故障追踪

原始工作流在 64ac8d6 上的两项任务均失败。[完整日志](https://github.com/forlorinna/kl/actions/runs/46217205403)

| 环境 | 原始故障 | 证据 |
|---|---|---|
| Android 16，Google APIs（API 36） | 系统镜像能启动，KVM v12 可用，x86_64 客户机公布 ARM64 转译。同证书 ARM64 APK 从 versionCode 1 覆盖至 3，飞行模式冷启动返回 `Status: ok`。Godot 加载了 3,514 个道路采样点，随后 SwiftShader 的 Vulkan 队列提交报 `VkResult error 5`，菜单和驾驶画面全黑。 | [启动、升级及渲染摘录](evidence/stage2/android/0.2.1/android-36-swiftshader/) |
| Android 17，Google ATD（API 37） | 系统镜像能启动，KVM v12 可用。客户机只公布 x86_64，脚本在安装前的 ARM64 ABI 断言退出。另一次 Android 17 Google APIs 试验失败于 PackageManager binder 的 `Broken pipe (32)`。 | [ATD 客户机及渲染器探针](evidence/stage2/android/0.2.1/android-37-atd/) |
| Android 16，ARM64 Vulkan Lavapipe 对照 | 软件 Vulkan 驱动实际切换至 llvmpipe，仍出现队列提交错误。旧 Compatibility ARM64 构建还在 SwiftShader GLES3 触发着色器 uniform 上限。这些故障均出现在设备启动之后。 | [Lavapipe 对照日志](https://github.com/forlorinna/kl/actions/runs/46217526821) · [GLES 已知问题](https://github.com/godotengine/godot/issues/109550) |

上述两次启动成功的原始日志未出现 watchdog、引导超时或内存耗尽。SDK 许可证步骤中的 `yes: standard output: Broken pipe` 是 `sdkmanager` 结束读取标准输入后的管道关闭，与 Android 17 Google APIs 中来自 PackageManager 的 binder 异常分开报告。

CI 从固定源码构建独立 x86_64 测试包，并从原 0.1 提交构建同架构、同证书的升级基线。设备走实际 ADB 流程，包括升级、断网冷启动、加载场景和触控位移。工作流检查签名、实际 ELF 架构和下载 SHA-256，并保留 KVM、镜像、GPU、失败截图和启动日志。ARM64 发布包走原发布作业。

原生包首次复测的版本探针单独暴露出 Runner 缺少 `libpulse.so.0`。探针改为读取 emulator 的 SDK `source.properties`，实际启动仍使用 `-no-audio`。[探针失败运行](https://github.com/forlorinna/kl/actions/runs/46217769891)

原生 x86_64 已在 Android 17 ATD 执行实际安装，并覆盖升级到 versionCode 3。第一个断网断言误把 `mobile_data` 的持久偏好当作网络连通状态。实际飞行模式为 1、Wi-Fi 为 0，路由表没有条目，但该偏好保留为 1。新断言读取 Android ConnectivityService 的活动默认网络，要求冷启动前和驾驶后均无默认网络。[Android 17 原生安装日志](https://github.com/forlorinna/kl/actions/runs/46218062074/job/141206968954) · [断网断言修订后复测](https://github.com/forlorinna/kl/actions/runs/46218388743)
