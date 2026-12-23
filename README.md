# 联想拯救者 Y7000P 2020H · macOS Tahoe 26

**就这台 Y7000P 2020H 的日常使用体验而言，已经接近完美。** Intel UHD 630 驱动内屏，RTX 2060 Mobile 负责 HDMI 外屏。双屏同时工作时，内屏 **1080p 144 Hz**、外屏 **1080p 75 Hz**。进桌面再插 HDMI 可以直接出图，Wi-Fi 和有线网络均可用，合盖能睡眠。

[硬件与验证范围](#硬件与验证范围) · [EFI 使用与恢复](docs/efi.md) · [HDMI 补丁构建](docs/first-hdmi.md) · [故障排查](docs/troubleshooting.md) · [组件来源](THIRD_PARTY.md)

> [!WARNING]
> **目前最影响使用的是偶发热重启卡住。** 拔掉 HDMI 也出现过。当前 EFI 配合已装好 NullMoth 3.4.1 的系统使用，含机型专用映射、安全设置及驱动屏蔽项。请保留能启动的恢复环境，单独替换 EFI 无法还原系统驱动和内核缓存。

## 硬件与验证范围

**实测机型**　联想拯救者 Y7000P 2020H · Intel Core i7-10875H · 32 GB · RTX 2060 Mobile 6 GB（`10DE:1F15`）

**系统环境**　macOS Tahoe 26.7.3（`25G342`）· Darwin 25 · OpenCore · `MacBookPro16,1` · NullMoth 3.4.1 + NVRMFB r1

截至 2026-12-23，以下结果来自这台机器的日常使用、系统状态和启动记录。✅ 表示已实际使用或观察到对应功能，🔎 表示已识别设备或驱动、尚未完成实际操作测试，⚠️ 表示有已知问题，— 表示未测试。

### 内屏、独显与外接显示

| 硬件或场景 | 状态 | 本机表现 |
| --- | --- | --- |
| Intel UHD 630 · 内屏 | ✅ 正常 | 内屏走核显 eDP，实测 1920 × 1080 @ 144 Hz，接入外屏后仍为 144 Hz |
| RTX 2060 Mobile · 外屏 | ✅ 正常输出 | NVRM、NVAccel、NVRMFB、NVRMAGDC 均已加载，HDMI 由独显输出。游戏、编码和长期满载未测 |
| HDMI · 进桌面再插线 | ✅ 热插拔可用 | 使用 [NVRMFB r1 补丁](docs/first-hdmi.md) 后，拔线启动再插入可以点亮，不用重启 WindowServer。插入瞬间偶有短暂黑屏，随后自行恢复 |
| HDMI · 已接线启动 | ✅ 有成功记录 | 启动时识别到外屏并以 1080p 60 Hz 出图。偶发热重启卡住仍需单独排查 |
| HDMI · 双屏刷新率 | ✅ 75 Hz 实测 | 桌面实际运行在 1920 × 1080 @ 75 Hz。补丁首次激活先选 60 Hz 附近的时序，进入桌面后可以使用 75 Hz |
| 内屏亮度与亮度键 | 🔎 控制接口已接入 | LenovoECPanel 正在监听亮度滑块，LenovoPanelBridge 和 BrightnessKeys 已加载。未逐档验证亮度键、最低亮度和唤醒后恢复 |
| USB-C 外接显示 | — 未测 | 未接 USB-C 显示器或扩展坞，HDMI 的结果仅适用于本机 HDMI 口 |

### 键盘、小键盘与触摸板

| 硬件或场景 | 状态 | 本机表现 |
| --- | --- | --- |
| 内置主键盘 | 🔎 已识别 | VoodooPS2Keyboard 已加载，未逐键检查全部功能键组合 |
| 右侧数字小键盘 | 🔎 已接入系统 | 专用驱动 LegionITEKeypad 已接管 ITE 8910 接口，macOS 已打开小键盘输入设备。数字键、运算键和 Num Lock 切换未逐项验证 |
| Fn + Esc / Fn Lock 指示灯 | 🔎 驱动已就绪 | LegionFnLockLED 正在等待 Fn + Esc，未实际观察灯光切换 |
| 触摸板 | 🔎 精确式触摸板已识别 | VoodooI2CHID 已通过 I²C 接入精确式触摸板，多点触控接口已注册。双指滚动、捏合缩放和三四指手势未逐项实测 |

### 睡眠、供电与开关机

| 硬件或场景 | 状态 | 本机表现 |
| --- | --- | --- |
| 合盖睡眠 | ✅ 可进入睡眠 | 两次记录到 `Clamshell Sleep`，其中一次从晚上合盖到次日早上唤醒。期间有系统定时维护唤醒 |
| 空闲自动睡眠 | ✅ 正常 | 多次记录到 `Idle Sleep`，随后能恢复使用 |
| 唤醒 | ✅ 输入设备可唤醒 | 有多次键鼠等 HID 活动唤醒记录。仅开盖、不碰键鼠能否自动亮屏，以及外接 HDMI 睡眠后能否恢复，尚未单独验证 |
| 电池与电源适配器 | ✅ 状态可读 | 系统能读取电量、满电和外接电源状态。未测续航、充放电曲线和整夜待机耗电 |
| 关机后开机 | ✅ 有成功记录 | 曾在重启卡住后关机再成功进入桌面，未做连续冷启动压力测试 |
| 从 macOS 菜单重新启动 | ⚠️ 偶发卡住 | 有正常完成的记录，也出现过停在苹果标志或启动文字。补丁安装前已出现，未接外屏也会发生。[查看排查记录](docs/troubleshooting.md) |

两次明确的合盖记录均来自安装 r1 之前。安装后已记录到空闲睡眠，合盖、外屏和唤醒组合尚未完整复测。

### 无线、有线与蓝牙

| 硬件或场景 | 状态 | 本机表现 |
| --- | --- | --- |
| Intel Wi-Fi | ✅ 正常联网 | EFI 启用 ForbiddenItlwm 0.8.0-alpha.1，系统显示驱动版本 0.8.0。Wi-Fi 已取得 IP，实测可通过无线网络远程连接 |
| RJ45 有线网口 | ✅ 实测正常 | RealtekRTL8111 2.4.2 已加载，接网线实测联网正常。未测持续吞吐 |
| 蓝牙 | 🔎 已开启 | 系统能识别 USB 蓝牙控制器，蓝牙处于开启状态。IntelBluetoothFirmware、BlueToolFixup、BTLEAdvFixup 已加载，耳机和外设重连未测 |
| 隔空投送 AirDrop | — 未测 | 未测试与 iPhone 或其他 Mac 的双向传输 |
| 接力 Handoff | — 未测 | 未测试跨设备接续任务 |

### 音频、摄像头、USB 与硬盘

| 硬件或场景 | 状态 | 本机表现 |
| --- | --- | --- |
| 内置扬声器 | 🔎 输出设备已识别 | Realtek ALC257，`layout-id=11`。系统列出双声道模拟输出并设为默认，未做听音测试 |
| 麦克风 | 🔎 输入设备已识别 | 系统列出 ALC257 默认双声道输入和右侧模拟麦克风输入，未实际录音 |
| 3.5 mm 耳机接口 | 🔎 有耳机输出配置 | ALC257 输出包含 HP，未插耳机验证自动切换及耳麦输入 |
| HDMI 音频 | — 未试听 | 系统列出 NVIDIA HDMI/DP 音频设备，尚未验证显示器扬声器出声 |
| 内置摄像头 | ⚠️ 本次未识别 | 系统相机列表为空，未启动相机采集。尚未确认与隐私开关、USB 映射或驱动的关系 |
| USB | 🔎 已做端口映射 | USBToolBox + UTBMap 配置了 15 个逻辑端口，内置蓝牙和 ITE 设备已识别。未逐口测试 USB 2.0、3.x 和 Type-C 数据传输 |
| Netac 512 GB NVMe | ✅ 系统盘正常 | macOS 从该盘启动，已加载 NVMeFix |
| Samsung 512 GB NVMe | ✅ 可识别 | 当前系统已成功初始化第二块 Windows 盘，未做写入和长期压力测试 |

## 先选对教程

| | 本仓库 · Tahoe 26 | [旧教程 · Sequoia 15.8](https://github.com/H-Dynamite/Y7000P-2020H-RTX2060-macOS-Sequoia) |
| --- | --- | --- |
| 内屏连接 | Intel 核显 | NVIDIA 独显直连 |
| 主要目标 | 进桌面后首次插入 HDMI | 独显驱动笔记本内屏 |
| NullMoth 版本 | 3.4.1 | 2.8 |
| 本机 SMBIOS | `MacBookPro16,1` | `MacBookPro16,4` |

只想继续使用独显直连内屏，请看旧教程。迁移到 Tahoe 时，先确认本机 BIOS 模式、屏幕实际接线及核显能否独立显示。不要把两份配置中的显卡参数拼在一起。

## 问题出在哪里

最初，驱动能看到插入的外屏，但 macOS 的显示器设置里只有内屏。重启 WindowServer 后外屏亮了，在同一次登录中再拔插也可以。下一次开机又可能复现。

这提示我们检查 **桌面第一次枚举显示设备的时机**。借鉴 [HighDelay 的预留帧缓冲方案](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/64)，本补丁针对启动时 NVIDIA 上没有任何显示器的情形做了适配。

```mermaid
flowchart TD
    A["启动时枚举 NVIDIA 输出"] --> B{"已连接显示器？"}
    B -->|是| C["原版路径设置显示模式"]
    B -->|否| D{"实验参数、机型和端口匹配？"}
    D -->|否| E["保留原版行为"]
    D -->|是| F["预留离线 fb0，内屏继续由 Intel 输出"]
    F --> G["首次插入 HDMI，读取 EDID"]
    G --> H{"1080p 时序有效，且有空闲显示通道？"}
    H -->|否| I["保持离线，限制重试次数"]
    H -->|是| J["测试并提交模式，成功后通知 macOS"]
```

## 按需求使用

1. **只想查看配置**　从 [EFI 说明](docs/efi.md) 开始。先运行 `python3 tools/verify.py` 检查下载是否完整。Windows 可用 `py tools/verify.py`。
2. **想复现首次热插拔**　需要能独立工作的 Intel 内屏、一套匹配的系统驱动，以及[修改后的 NVRMFB](docs/first-hdmi.md)。只复制 EFI 或只加 `nvfbfirst=0x400` 都不会让原版模块获得此功能。
3. **已经可以显示，偶尔重启卡住**　先做[启动阶段排查](docs/troubleshooting.md)。保留正常启动和失败启动的对照记录，避免重复强制关机。
4. **需要恢复**　按[回退步骤](docs/efi.md#恢复顺序)区分引导配置、系统扩展和内核缓存。先准备可用的恢复环境。

## 仓库内容

| 路径 | 用途 |
| --- | --- |
| [EFI/](EFI/) | 现用 BOOT、OC 目录。保留原文件字节，不包含旧备份或运行日志 |
| [patches/first-hdmi.patch](patches/first-hdmi.patch) | 针对固定版本源码的修改，包含一个上游测试模拟对象的适配 |
| [tools/test_first_hdmi.py](tools/test_first_hdmi.py) | 从修改后的驱动源码提取关键逻辑，在模拟硬件上测试 |
| [tools/verify.py](tools/verify.py) · [SHA256SUMS](SHA256SUMS) | 校验文件内容、配置引用及关键设置 |
| [licenses/](licenses/) | 已收集的第三方许可与声明 |

这里不提供 macOS 安装镜像、整套 NVIDIA 系统驱动或自动改写启动盘的脚本。实验补丁沿用 [NullMoth 非商业许可](licenses/NullMoth-NVRMFB.txt)。
