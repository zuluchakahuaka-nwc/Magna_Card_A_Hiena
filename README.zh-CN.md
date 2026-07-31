# Magna Carta Hiena — USB 闪存盘与 SD 卡管理套件

**Languages:** [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt-BR.md) | [العربية](README.ar.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md) | [한국어](README.ko.md)

**用于 USB 闪存盘和 SD 卡全生命周期管理的桌面工具 —— 诊断、固件级修复、数据恢复与安全擦除。**

> 仅支持 Windows 10/11 · Python 3.11+ · CustomTkinter 图形界面 · Matplotlib · pywin32 / WMI / SetupAPI (ctypes) · ReportLab / Jinja2。低级磁盘操作需要管理员权限。

## 功能特性

- **虚假容量检测** —— 识别谎报存储容量的驱动器
- **速度基准测试** —— 顺序读写吞吐量测试
- **错误扫描与 CRC 工具** —— 坏块扫描、CHKDSK、格式化、填零
- **USB 描述符读取** —— 完整设备枚举（免费的 ChipGenius 替代品）
- **固件修复/编程**，支持主流控制器：Phison (PS2251, PS2303)、Alcor Micro (AU6987–AU6989)、Silicon Motion/SMI (SM3257, SM3267, SM328x)、Chipsbank (CBM2096, CBM2098, CBM2198)；下载量产 (MP) 工具：Phison MPALL、AlcorMP、SMI MPTool、Chipsbank MPTool、Realtek MPTool、ENE UT165 MPTool
- **SD 卡真实容量锁定** —— 仅限实际可用容量的分区
- **数据恢复** —— 恢复已删除或丢失的文件
- **安全擦除** —— 不可逆的数据销毁
- **多语言界面** —— 10 种语言、深色/浅色主题、PDF / HTML / JSON 报告导出

## 安装与快速开始

```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```

也可运行 `install.bat`（安装依赖）或 `run.bat`（创建虚拟环境并启动）。构建便携 exe：`python build.py --all`。

## 使用方法

1. **以管理员身份**启动应用程序。
2. 插入 USB 驱动器或 SD 卡。
3. 在侧边栏选择设备。
4. 切换标签页：信息 · 容量测试 · 速度 · 错误 · CRC · 修复 · 数据恢复 · 擦除 · 报告 · 设置。

## 警告

本工具执行低级磁盘操作。**擦除、修复和固件功能可能永久销毁数据。** 仅在您自己的驱动器上使用，并**务必先备份数据**。使用风险自负。

## 许可证

MIT —— 见 [LICENSE](LICENSE)。
