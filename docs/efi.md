# 使用本机的 OpenCore 配置

[首页](../README.md) · [实验补丁](first-hdmi.md) · [故障排查](troubleshooting.md)

## 先确认使用场景

这份 EFI 来自已安装 macOS Tahoe、已配置 NullMoth 系统驱动的 Y7000P 2020H。若尚不能用核显进入桌面，请先按 [OpenCore 安装指南](https://dortania.github.io/OpenCore-Install-Guide/) 建立可启动的基础环境。当前配置启用了对 `com.apple.iokit.IONDRVSupport` 的排除，未经无驱动首次安装验证。

> [!CAUTION]
> 本机的 `SecureBootModel` 为 `Disabled`，`csr-active-config` 是 `430A0000`（Data），启动参数还包含 AMFI 相关例外。这会降低系统保护。先阅读[所用版本的驱动说明](https://github.com/nullmoth/nvidia-macos-driver/blob/f2ca179bedcfb96eeff35aec2947648a434850c2/README.md#L90-L114)，不要把整串参数复制到日常主力机上试错。

## 1. 保存能启动的环境

- 用当前已知能启动的 EFI 制作独立恢复盘，实际从一次性启动菜单选它进入系统。先验证恢复模式也能打开，并能访问目标系统的数据卷。
- 记下 BIOS 显示模式，备份当前 `EFI/BOOT`、`EFI/OC`、原版 `/Library/Extensions/NVRMFB.kext` 和匹配的 `/Library/KernelCollections/AuxiliaryKernelExtensions.kc`。内核缓存只能配合同一系统构建和对应扩展使用。
- 若只有一只已验证过的恢复 U 盘，不要将它改成测试盘。EFI 只负责引导，对系统卷的改动需要另行还原。

## 2. 校验下载并查看硬件差异

在未修改的仓库根目录运行 `python3 tools/verify.py`。它只读取仓库文件，不挂载分区。通过校验后把 EFI 复制到仓库外的测试目录，在副本上修改。

| 检查项 | 本机设置 | 需要核对的内容 |
| --- | --- | --- |
| PlatformInfo → Generic | `MacBookPro16,1` | SystemSerialNumber、MLB、SystemUUID、ROM 原本为空。按自己的机器配置身份信息，个人副本不要提交 |
| Intel 核显 | `AAPL,ig-platform-id` 为 `0900A53E`，`device-id` 为 `A53E0000` | 表里写的是 plist 的 Data 字节顺序。确认内屏实际由核显输出 |
| 独显 | RTX 2060 Mobile，`10DE:1F15` | 确认 HDMI 接在 NVIDIA 上。端口编号以驱动日志为准 |
| 声卡 | `layout-id` 为整数 `11` | 音频映射与旧版有差异，未完整回归 |
| USB 与键盘 | USBToolBox、UTBMap、Legion 机型插件 | USB 口、键盘、EC 补丁依赖具体硬件和 BIOS |
| 网络 | ForbiddenItlwm、BTLEAdvFixup、RealtekRTL8111 | 目录有多个版本，按 `Kernel → Add` 的启用状态及内核版本判断，不要批量启用 |
| 调试 | AppleDebug 和 ApplePanic 已开，Target 为 67 | EFI 根目录可能产生调试文件。公开反馈前检查隐私字段 |

两个 NVMe 盘的 macOS 编号可能在重启后变化。本机系统盘曾分别被枚举为 disk0 和 disk1。每次操作前都用 `diskutil list physical` 和 `diskutil info /` 重新确认 APFS Physical Store。**不要照抄他人的分区号，不要覆盖 Windows 的 EFI/Microsoft。**

## 3. 准备测试引导盘

测试盘的 FAT32 引导分区根目录应有以下文件，避免多套一层仓库名或 EFI 文件夹。

```text
EFI/
├── BOOT/BOOTx64.efi
└── OC/
    ├── OpenCore.efi
    ├── config.plist
    ├── ACPI/
    ├── Drivers/
    ├── Kexts/
    ├── Resources/
    └── Tools/
```

保留当前 BIOS 的混合显卡模式，先用独立引导确认核显内屏可以工作。联想机型可在开机时尝试 F12 或 Fn + F12 打开一次性启动菜单，具体以机型为准。[联想启动设备说明](https://download.lenovo.com/pccbbs/pubs/legion_slim_5/html_en/EN/select_boot_devices.html)

## 4. 区分 EFI 和系统驱动

按 [NullMoth 3.4.1 的上游说明](https://github.com/nullmoth/nvidia-macos-driver/tree/f2ca179bedcfb96eeff35aec2947648a434850c2) 核对系统扩展版本和安装方式。本机 NVRM、NVAccel、NVRMFB、NVRMAGDC 放在 `/Library/Extensions`，由辅助内核缓存加载。不要从 OpenCore 再注入同一套 NVIDIA 扩展。本机系统还装有 LenovoPanelBridge 等组件，只有 EFI 不能复刻全部功能。

| 引导参数 | 本机用途 |
| --- | --- |
| `nvfb=1 nvaccel=1 nvfbheads=4` | 启用 NVIDIA 帧缓冲和加速，配置四个帧缓冲实例 |
| `gfxrst=4` | 本机 WhateverGreen 配置，同时是实验分支的进入条件 |
| `nvrmsettle=15000` | NVIDIA 初始化前的等待值，单位为毫秒。该值没有解决所有热重启卡住问题 |
| `nvfbfirst=0x400` | 本仓库实验模块的开关。现用配置已包含，原版 3.4.1 不识别这个新增开关 |

先验证原版系统驱动能启动，再按[补丁文档](first-hdmi.md)测试首次插线。修改配置副本时检查 `NVRAM → Add` 和 `NVRAM → Delete` 对 boot-args 的处理，用 `sysctl -n kern.bootargs` 在本机核对实际生效的参数，不要公开整串输出。

## 恢复顺序

1. **只有实验开关需要关闭**。使用没有 `nvfbfirst=0x400` 的已验证引导副本启动，核对实际参数。模块文件仍然是实验版本。
2. **改过系统驱动后无法启动**。先断开 HDMI。若当前环境支持，可尝试菜单里的 `1401: Start once without NVIDIA driver`。该项依赖配套组件，本机没有验证此恢复流程。`1401: Remove NVIDIA driver` 会执行卸载，不能把两项混用。
3. **仍无法启动**。进入预先验证过的恢复环境，先核对目标卷，再按原安装方式恢复同版 NVRMFB 与对应缓存，或使用上游的恢复方案。系统已升级或其他扩展变更时，不要直接覆盖旧缓存。
4. **恢复后验证**。先拔线进桌面，再检查内屏、外接显示和睡眠唤醒。出现异常时停止反复硬重启，记录失败阶段。
