# 联想拯救者 Y7000P 2020H · macOS Tahoe 26

**Intel UHD 630 驱动内屏，RTX 2060 Mobile 负责 HDMI 外屏。** 记录一台双显卡笔记本如何从“进桌面再插 HDMI 没信号”，走到无需重启 WindowServer 就能点亮外屏。仓库提供本机 OpenCore 引导文件、NVRMFB 实验补丁源码、模拟测试和恢复说明。

[使用 EFI 前先看这里](docs/efi.md) · [补丁构建与验证](docs/first-hdmi.md) · [无信号和重启卡住](docs/troubleshooting.md) · [组件来源](THIRD_PARTY.md)

> [!WARNING]
> **本机仍偶发热重启卡住。** 当前 EFI 配合已装好 NullMoth 3.4.1 的系统使用，包含特定机型的硬件映射、系统安全设置和驱动屏蔽项。请勿覆盖唯一能启动的 EFI。引导盘本身无法还原系统盘里的驱动和内核缓存。

## 先选对教程

| | 本仓库 · Tahoe 26 | [旧教程 · Sequoia 15.8](https://github.com/H-Dynamite/Y7000P-2020H-RTX2060-macOS-Sequoia) |
| --- | --- | --- |
| 内屏连接 | Intel 核显 | NVIDIA 独显直连 |
| 主要目标 | 进桌面后首次插入 HDMI | 独显驱动笔记本内屏 |
| NullMoth 版本 | 3.4.1 | 2.8 |
| 本机 SMBIOS | `MacBookPro16,1` | `MacBookPro16,4` |

只想继续使用独显直连内屏，请看旧教程。迁移到 Tahoe 时，先确认本机 BIOS 模式、屏幕实际接线及核显能否独立显示。不要把两份配置中的显卡参数拼在一起。

## 本机实测

| 项目 | 结果 |
| --- | --- |
| 机器 | Legion Y7000P 2020H · i7-10875H · 32 GB · RTX 2060 Mobile 6 GB，PCI ID `10DE:1F15` |
| 系统 | macOS Tahoe 26.7.3，Build `25G342`，Darwin 25，x86_64 |
| 系统盘与第二块盘 | Netac 512 GB NVMe、Samsung 512 GB NVMe；本次启动日志可见两块盘 |
| 拔线启动，进入桌面再接 HDMI | 已实测点亮。第一次插线使用实验补丁，驱动日志确认预留离线接口 |
| 启动时已接 HDMI | 有一次完整的成功记录，读取到 256 字节 EDID，输出 1920 × 1080 @ 60 Hz |
| 外屏刷新率 | 驱动列出 60 和 75 Hz。补丁首次激活限定 59–61 Hz，未验证长期 75 Hz 稳定性 |
| 点“重新启动” | 补丁前后都出现过卡住，全程不接 HDMI 也出现过。另有一次正常热重启 |
| 其他功能 | 无线、蓝牙、音频、睡眠唤醒、续航及长期负载没有做完整回归，不凭 kext 列表判定可用 |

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
