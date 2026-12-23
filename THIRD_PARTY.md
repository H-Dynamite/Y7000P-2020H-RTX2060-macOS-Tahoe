# 组件、来源与授权范围

[返回首页](README.md)

这是个人设备的引导配置和实验记录，与 Lenovo、Apple、NVIDIA、NullMoth 及 OpenCore 团队无隶属关系。各组件保留原作者的权利和许可。本仓库没有为第三方文件另行授予统一许可。

## NVRMFB

- 驱动源码基线为 [NullMoth v3.4.1](https://github.com/nullmoth/nvidia-macos-driver/tree/f2ca179bedcfb96eeff35aec2947648a434850c2)。补丁修改了帧缓冲和一个测试模拟对象。遵循 [PolyForm Noncommercial 1.0.0](licenses/NullMoth-NVRMFB.txt)，参阅[上游声明](licenses/NullMoth-NOTICE.txt)。
- 预留帧缓冲的设计参考 [GeekAudio 在 HighDelay 分支上的实现](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/64)。本机实验分支处理 NVIDIA 启动时无显示器的情况。补丁和测试有 AI 辅助编写，未经上游合并或背书。
- 构建使用 [NVIDIA open-gpu-kernel-modules 620.70.06](https://github.com/NVIDIA/open-gpu-kernel-modules/tree/620.70.06) 的接口头文件。[许可文本](licenses/NVIDIA-open-gpu-kernel-modules-COPYING.txt)
- `NullMothSafe.efi` 是本机已有的 [1401](https://github.com/nullmoth/1401) 配套引导工具。全套系统驱动及固件需另从上游获取。

Required Notice: Copyright (c) 2026 NullMoth Systems (https://nullmothsystems.com)

## EFI 组件索引

版本按当前目录中各组件的 Info.plist 记录。目录内有未启用的扩展，实际加载还取决于 config.plist 和内核版本。下表为项目索引，未对所有预编译文件做上游二进制复现。

| 类别 | 项目或文件 |
| --- | --- |
| 引导 | [OpenCorePkg](https://github.com/acidanthera/OpenCorePkg)、[OcBinaryData](https://github.com/acidanthera/OcBinaryData)、本机已有的 HfsPlus.efi 和 apfs_aligned.efi |
| 核心与传感器 | [Lilu](https://github.com/acidanthera/Lilu) 1.7.3、[VirtualSMC](https://github.com/acidanthera/VirtualSMC) 1.3.9 及插件、[YogaSMC](https://github.com/zhen-zen/YogaSMC) |
| 显示与音频 | [WhateverGreen](https://github.com/acidanthera/WhateverGreen) 1.7.2、[AppleALC](https://github.com/acidanthera/AppleALC)、[SimpleHDA](https://github.com/laobamac/SimpleHDA)、[BrightnessKeys](https://github.com/acidanthera/BrightnessKeys) |
| 兼容性 | [RTCMemoryFixup](https://github.com/acidanthera/RTCMemoryFixup)、[CpuTscSync](https://github.com/acidanthera/CpuTscSync)、[RestrictEvents](https://github.com/acidanthera/RestrictEvents)、[NVMeFix](https://github.com/acidanthera/NVMeFix)、[AMFIPass / OCLP](https://github.com/dortania/OpenCore-Legacy-Patcher) |
| 有线和无线网络 | [RealtekRTL8111](https://github.com/Mieze/RTL8111_driver_for_OS_X)、[itlwm](https://github.com/OpenIntelWireless/itlwm)、[ForbiddenItlwm](https://github.com/retropineaple/ForbiddenItlwm) |
| 蓝牙 | [IntelBluetoothFirmware](https://github.com/OpenIntelWireless/IntelBluetoothFirmware)、[BrcmPatchRAM](https://github.com/acidanthera/BrcmPatchRAM)、BTLEAdvFixup |
| 键盘和触控板 | [VoodooPS2](https://github.com/acidanthera/VoodooPS2)、[VoodooI2C](https://github.com/VoodooI2C/VoodooI2C)、[VoodooI2CHID](https://github.com/VoodooI2C/VoodooI2CHID) |
| USB | [USBToolBox](https://github.com/USBToolBox/kext)、UTBMap、UTBDefault、[XHCI-unsupported](https://github.com/RehabMan/OS-X-USB-Inject-All) |
| 机型相关 | 本机 ACPI 表、LenovoECPanel、LegionFnLockLED、LegionITEKeypad |

部分许可文本沿用[旧教程的许可目录](https://github.com/H-Dynamite/Y7000P-2020H-RTX2060-macOS-Sequoia/tree/main/licenses)，其余从相应上游收集。尚未逐一确认所有本机定制组件的独立发布页及许可版本。需要修改或再分发时，请核对对应版本的许可、来源和源码提供要求。
