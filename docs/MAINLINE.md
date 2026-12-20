# RoamSend 主线设计与开发计划

RoamSend 原名 AlterSendmer，是面向桌面与移动设备的个人长期原生文件传输项目。
**2026-12-20 技术方向：使用 Rune 重构客户端，按第 9 节 R0–R14 顺序推进，不设固定交付期限。**
当前源码和公开发布包仍为既有桌面客户端；目标架构未实现。第 1–8 节保留 NSH 基线、历史证据和需要继承的业务契约；与新架构或计划冲突时，以第 9 节目标为准。旧 Tauri 客户端迁移见 [迁移文档](MIGRATION.md)。

## 1.1 2026-11-27 核心简化迁移边界

sendmer 核心仓库已完成职责拆分，公开主要入口为 `send_handle(path, options)` 和
`receive(ticket, options)`。事件、取消和资源上限入口保留一个兼容周期。核心模块现在负责
transport、transfer、manifest、recovery、filesystem 和 events 的职责。

本仓库的 C12.5 迁移使用 crates.io 已发布的 `sendmer 0.13.0`，通过 crate 根部
`send_handle_with_events`、`receive_with_events_and_cancellation` 和 `ReceiveOptions`
适配原有生命周期、事件、取消、重试及缓存配置，不引用 `sendmer::core::*`。
依赖同时启用 `manifest` 和 `persistent-recovery` features，以支持 TM1 manifest 和持久接收缓存。
诊断报告同步记录依赖版本。保留历史发布记录与 GPUI 状态、偏好、历史、本地化和更新界面；
本次发布桌面版本 `v0.8.0`。AlterSendmer 与 sendmer 同步维护；
已停止维护的是独立的旧项目 AlterSendme，不应与 AlterSendmer 混淆。
Linux x86_64 / Rust 1.100.0 使用 crates.io 0.13.0 的 format、大小检查、全目标 check、
严格 Clippy 及 55 项应用测试通过，包括跨进程文件/manifest 传输、事件和取消。
CI 增加 workspace tests；原生窗口和真实弱网体验不计入本地自动验收。

## 1.2 2026-11-29 至 2026-12-06 NSH 迁移历史

本节保留 A13 系列历史设计、实现和验收记录。A13 不再作为独立的现行开发队列。
2026-12-06 起曾采用 P0–P6 线性计划；2026-12-20 已由第 9 节 R0–R14 接替。未完成的 A10/A13/P0–P6 工作按新阶段映射继续验收。
已批准的原型配色和 UI 样式保持稳定；仍需以真实原生操作、等尺寸截图和平台验收证明功能及布局正确。
旧 AlterSendmer 名称仅用于历史版本、既有安装兼容标识及历史证据链接。

### A13.1.1 NSH 重做可行性评估

Native Shell（NSH）是 Rust 原生 UI 框架，官方说明覆盖 iOS、Android、macOS、Windows、Linux、
Web、GPUI 和终端。它提供 TSX/Rust 两种开发方式、共享响应式状态、原生文本和输入、无障碍结构、
安全区域、移动导航和统一打包入口。[NSH README](https://github.com/longbridge/nsh)

NSH 的稳定版本 `0.7.2` 使用 Apache-2.0，workspace 的 Rust 版本要求为 `1.97`。官方打包文档
支持 iOS `.ipa`、Android `.apk/.aab`、macOS、Windows、Linux 和 Web。移动端仍需要 Xcode、Android
SDK、NDK、JDK、签名证书、权限声明和原生系统 API 适配。[NSH Cargo 配置](https://raw.githubusercontent.com/longbridge/nsh/main/Cargo.toml)
和 [NSH 打包文档](https://nsh.dev/docs/packaging/)

评估结论是分阶段采用 NSH 具备可行性。先使用 NSH 复刻一个独立 UI vertical slice，保留当前
AlterSendmer 的 sendmer 0.13.0 transfer adapter。验证内容包括发送、接收、取消、重试、长 ticket、
持久缓存、文件选择、剪贴板、历史和诊断。桌面先验证 macOS、Windows、Linux，移动端再验证 iOS
模拟器和 Android 模拟器。验证完成后再决定是否迁移现有 GPUI 生产界面。

NSH 重做进入条件如下：

- 同一组 sendmer 0.13.0 adapter tests 在 NSH vertical slice 中通过。
- iOS 和 Android 完成文件权限、分享入口、后台任务、通知、取消和恢复行为验证。
- Windows、macOS、Linux 完成窗口尺寸、键盘输入、长 ticket、系统文件选择器和高 DPI 验收。
- `nsh package` 完成开发包和签名包构建，更新清单、安装包和崩溃日志链路可以回读。
- NSH 版本、许可证、平台后端、发布工具和维护责任完成内部记录。

NSH 的收益集中在移动端和多平台 UI 复用。主要风险来自平台权限、后台传输、分享扩展、签名、
调试工具链和新框架维护成本。当前阶段采用验证切片，保留现有 GPUI 应用作为可回退产品基线。

### A13.1.2 原生传输工作区原型

已完成“原生传输工作区”交互式原型，文件位于
`prototypes/native-transfer-workspace/`。原型覆盖工作区导航、发送入口、接收票据校验、活动传输、
暂停/继续、取消、历史详情、设置保存和深色/浅色外观切换。布局已检查桌面默认窗口和 390x844
移动宽度。交互数据仍是演示数据，生产接入时由 `Transfer Adapter` 替换为 sendmer 0.13.0 事件。

NSH vertical slice 的后续阶段按原型中的组件边界补齐 `TransferComposer`、`TransferCard`、
`TransferDetail` 和 `SettingsPanel` 的真实传输状态。先接入真实发送和接收适配器，再补充文件选择器、
剪贴板、持久缓存和诊断链路。原型保留为视觉与交互回归基线。

### A13.1.3 NSH Rust 原生窗口切片

本次切片将 `nsh-platform-gpui 0.7.2` 嵌入 AlterSendmer 的真实 GPUI 窗口。`src/nsh_ui.rs` 提供
工作区、活动记录和传输设置三个页面，并覆盖票据输入校验、发送入口计数、接收确认、活动传输列表
和设置切换。`gpui-kit` 升级到 `0.11.0` 并启用 `gpui-fast`，以匹配 NSH 的 GPUI 后端；旧的
`app_send_view`、`app_receive_view`、`app_cards` 和 `app_render` 视图文件已删除，传输适配器和
事件清理代码继续由 `AlterSendmeApp` 承担。

本切片已通过 NSH host channel 接入现有传输适配器。选择文件、开始发送、设置票据、开始接收、停止
和复制票据动作由宿主执行，`nsh.state` 快照把选择结果、票据、阶段、进度、状态和错误回传到 NSH
页面。活动记录读取宿主历史摘要和最近结果详情，恢复缓存、Relay、保存目录、历史清理和诊断操作
直接调用现有宿主方法。真实传输仍由 sendmer 0.13.0 负责，下一阶段补充跨平台原生窗口验收和移动
宽度布局检查。

本地验收命令为：

```text
cargo fmt --all -- --check
cargo clippy --all-targets -- -D warnings
cargo test --locked --workspace
```

原生窗口验收需要在可启动桌面环境中检查 1024x720 默认窗口、最小窗口、键盘导航、票据输入和三个
页面切换。无桌面环境时，只能记录编译、静态检查和自动化测试结果，不能把无窗口结果写成视觉验收通过。

### A13.1.4 2026-12-02 工作区交互补齐（上一轮基线）

本轮基于 `ad0207392de4a4a78491a7b0e7cfb342447db4fc` 补齐 NSH 生产工作区。
默认和最小窗口继续使用 `1024x720` 与 `760x560`。这一轮的主区采用单列卡片，保留工作区、历史和设置
三个侧栏入口；传输活动、结果摘要、发送和接收按操作顺序排列。主题和 21 种语言从宿主持久
偏好恢复。设置枚举使用选项控件，布尔偏好使用开关。清理历史需要在界面内确认。

本轮修复的状态与生命周期边界如下：

- 发送票据与接收输入分别存储；输入使用递增请求编号确认，旧进度快照不能覆盖新输入。
  超过 `16,384` UTF-8 字节的编辑由宿主拒绝，恢复上一个接受值，不静默截断票据。
- 活动卡片直接读取按角色生成的结构化状态。空闲态不显示虚构任务；停止、失败、完成和
  清理阶段分别呈现。历史中的取消和失败不再标成已验证完成。
- 宿主保持一次活动传输。发送准备、接收、停止和资源清理期间，路径、票据和资源设置动作
  同时受到 UI 禁用状态和宿主校验保护。按钮重复点击不能绕过生命周期。
- 原生文件、文件夹和保存目录选择恢复独立入口。异步选择结果只有在仍属于原会话且宿主
  空闲时才接受。原生拖放继续经过同一宿主守卫。
- 宿主注册命令后再挂载 NSH。组件挂载时请求权威快照。宿主 render 发布去重快照，覆盖
  文件选择、取消收尾、诊断和更新回调，避免只刷新 GPUI 而漏掉 NSH。
- NSH 仅声明 `nsh.action` host capability。既有 sendmer `0.13.0` 传输、manifest、持久缓存
  和核心错误契约保持不变。本轮不增加发现、PAKE、移动权限或后台 daemon。

验收使用真实 NSH engine 挂载组件并分发事件，覆盖挂载握手、按钮命令、票据同步、忙碌禁用、
结构化任务和状态更新。此类测试验证组件行为，不能代替操作系统原生窗口、系统选择器、
剪贴板、输入法和高 DPI 验收。Windows 截图脚本已改为识别 NSH 控件名称与测试 ID，不再按
旧 TabItem 或第几个按钮操作。

CI 增加原生窗口证据。Windows 通过独立 STA PowerShell 进程检查页面切换、输入焦点、
剪贴板同步和超长票据拒绝。Linux 使用临时 XDG 配置、Xvfb 和 Vulkan llvmpipe，在中文深色
主题下校验两个窗口尺寸和稳定非空白截图。两者均上传截图、日志和源码/环境元数据。
这些检查不覆盖系统文件选择器、真实窗口传输闭环、输入法、高 DPI、安装与更新流程。

首轮三平台编译与严格 Clippy 通过。Windows 和 Linux 的组件测试发现直接分发 `Press`
可以绕过 NSH 平台命中检查。宿主仍会拒绝忙碌动作；UI 回调现已补充最新能力守卫，保留
原有失败断言。修复后，Windows 与 Linux 的 83 项测试均已通过。

已实际执行并检查的原生窗口证据如下：

| 环境 | 检查范围 | 证据 |
| --- | --- | --- |
| Linux / X11 / llvmpipe | 中文深色工作区；`1024x720`、`760x560`；实际尺寸、稳定非空白像素与可见布局 | [原生 Linux 截图（826e206）](https://github.com/bruceblink/alter-sendmer/actions/runs/46914422662)，`native-ui-Linux` |
| Windows / 原生窗口 | 英文系统浅色；两种尺寸的工作区、接收输入、历史和设置；语言浮层、Tab/Shift+Tab、剪贴板同步与超限拒绝 | [原生 Windows 验收（46585bd）](https://github.com/bruceblink/alter-sendmer/actions/runs/46916120529)，`native-ui-Windows` |

截图已逐张核对，未发现可见范围内的控件重叠、横向裁切或文字缺失。Windows 的视口外控件
需要先滚动到可见区域，再通过 UI Automation 定位。截图脚本保留全部输入断言，并对此增加
了有界滚动查找。完整三平台质量门禁与自动审查的最终结果见 [PR #3](https://github.com/bruceblink/alter-sendmer/pull/3)。

### A13.1.5 2026-12-03 原型一致性与完整桌面流程复验（历史记录；原 P0 工作映射见第 9 节）

人工验收发现上一轮原生 UI 与原型不一致。本轮恢复原型的 76 px 顶栏、230 px 侧栏、
标题层级、双列发送/接收卡片、活动列表顺序、稳定滚动条留白和深浅色样式。原型源文件保持
不变。真实票据语义、停止/重试、配置持久化和空历史状态继续由实际业务状态决定。

视觉验收以相同客户区像素进行 1:1 对照。基准包含三个页面、两种主题和三个窗口尺寸，
共 18 张静态原型截图；PR #6 增加四组功能状态对照，Windows/Linux 每平台共 22 组。每对证据保留原图、并排图、50% 叠图、差分图、实际尺寸及 SHA-256。
截图不缩放，也不遮盖内容差异。像素指标只描述差异，不自动判定验收通过。

2026-12-06，维护者确认当前桌面界面的配色和样式符合原型设计。各平台的截图覆盖和操作流程
验收结果见 [桌面验收记录](desktop-acceptance.md)。

桌面流程验收使用两个真实 GUI 进程、独立配置目录、系统选择器、系统剪贴板和文件摘要。
新增票据文件导入、自动复制偏好和明确保存入口；修复终态后编辑接收输入时旧进度残留。
原生流程与代码测试分别记录。当前还在修复实际执行发现的问题，不能据此声明全部桌面功能
或三平台原生流程已经通过。

本轮提交与 CI 见 [PR #4](https://github.com/bruceblink/alter-sendmer/pull/4)。逐项证据和未执行
边界见 [桌面验收记录](desktop-acceptance.md)，原型差异见 [视觉验收记录](../design-qa.md)。

## 1. 术语表与命名约定

| 规范名称 | English / 缩写 | 职责边界 | 不代表什么 |
| --- | --- | --- | --- |
| 核心传输层 | sendmer Core | 负责 ticket、点对点传输、重试、限速、路径安全和资源清理 | 不负责 GPUI 状态、本地化或更新界面 |
| 桌面客户端 | RoamSend Desktop | 负责 GPUI 交互、配置、传输状态展示、历史和平台集成 | 不复制协议、缓存数据库或限速器 |
| 传输适配器 | Transfer Adapter | 将桌面配置、取消和事件映射到 sendmer 公开 API | 不是第二套传输实现 |
| 传输票据 | Ticket | 允许接收方连接并请求内容的 bearer capability | 不是账号、长期授权或云端分享链接 |
| 传输会话 | Transfer Session | 一次 send 或 receive 的应用层生命周期 | 不是单条 QUIC 连接或 UI 页面 |
| 事件信封 | Event Envelope | 承载 schema 版本、会话 ID、序号、阶段和事件载荷 | 不参与控制流，也不替代函数返回值 |
| 结构化错误 | Transfer Error | 提供稳定错误码、失败阶段、可重试属性和安全摘要 | 不是本地化文案或完整内部错误链 |
| 上传速率上限 | Upload Rate Limit | 一个 sender 对所有接收方共享的 payload 上限 | 不是每个 peer 的独立配额或精确 QoS |
| 持久接收缓存 | Persistent Receive Cache | 由 sendmer 保留已验证数据，供后续 receive 进程恢复 | 不是云存储、永久会话或跨设备同步 |

项目公开名称为 `RoamSend`，GitHub 仓库为 `bruceblink/roamsend`。当前桌面窗口、应用菜单和工作区
显示 `RoamSend`。可执行文件使用 `roamsend`，Windows 文件名为 `roamsend.exe`。
桌面安装包沿用 `AlterSendmer`，内部 Rust 库沿用 `alter_sendmer`。
安装标识使用 `top.likanug.alter-sendme`，配置目录沿用 `AlterSendme` 以兼容现有安装。

## 2. 产品边界与既有 NSH 基线

本版 `AlterSendmer v0.8.0` 使用 crates.io 的 `sendmer 0.13.0`、`gpui-kit 0.11.0` 和
`nsh-platform-gpui 0.7.2`。
自 `v0.7.0` 起，桌面客户端通过 GPUI Kit 加载原生平台后端。
桌面客户端
提供不依赖账号、服务器或云端存储的原生点对点文件传输。传输票据是 bearer capability：
拿到有效票据即可接收，因此界面和文档必须提醒用户只通过可信渠道分享。

桌面客户端负责：

- 文件/目录选择、拖放、ticket 输入与剪贴板、保存位置和系统 reveal。
- 发送/接收状态、进度、取消、重试、历史、诊断、主题和 21 种语言。
- 将 relay、重试、上传上限和持久缓存偏好映射到 sendmer 公开选项。
- 原生安装包、签名更新清单和平台发布体验。

桌面客户端不负责：

- iroh/QUIC 协议、ticket 格式、路径校验、原子导出、缓存布局、锁或 prune 规则。
- 账号、云端文件存储、后台同步、多租户控制面或自建 relay 运维。
- 使用本地 path、Git revision 或提交哈希绕过 sendmer 正式版本发布顺序。

## 3. 既有 NSH 总体架构与依赖方向

```mermaid
flowchart LR
    subgraph Desktop["AlterSendmer Desktop"]
        UI["GPUI Window\nAlterSendmeApp"]
        PREF["Preferences"]
        HIST["History / Diagnostics"]
        PLATFORM["Platform Adapters"]
        ADAPTER["Transfer Adapter"]
        EVENT["Event Projection"]
    end

    CORE["sendmer 0.13.0\nPublic API"]
    NET["iroh / TLS / QUIC / Relay"]
    PEER["Remote sendmer peer"]
    FS["Local Filesystem"]

    UI --> PREF
    UI --> HIST
    UI --> PLATFORM
    UI --> ADAPTER
    PREF --> ADAPTER
    ADAPTER --> CORE
    CORE --> EVENT
    EVENT --> UI
    CORE <--> NET
    NET <--> PEER
    PLATFORM <--> FS
    CORE <--> FS
```

依赖只能从桌面客户端指向 sendmer 公开 API。事件从核心传输层投影回 UI，但控制流仍以
异步任务的返回值和取消句柄为准。桌面客户端不得读取 sendmer 私有临时目录、manifest、
FsStore、Router 或底层 connection/request ID。

## 4. 既有应用状态与并发模型

`AlterSendmeApp` 是唯一 UI 状态机，持有当前工作区、选择路径、ticket、偏好、历史、提示和主题。
异步任务只通过 `WeakEntity` 回到 GPUI 主线程；每次传输分配 generation，旧任务完成时不得覆盖
新会话状态。

发送状态：

```text
Idle -> Preparing -> Sharing -> Metadata -> Transporting -> Finalizing -> Completed
                         \-> Stopping -> Idle
                         \-> Failed -> Retry
```

接收状态：

```text
Idle -> Connecting -> Metadata -> Transporting -> Exporting -> Finalizing -> Completed
                 \-> Stopping -> Idle
                 \-> Failed -> Retry
```

- 发送端持有 opaque `SendHandle`，直到用户停止共享或应用退出；资源关闭顺序由 sendmer 保证。
- 接收端持有 cancellation sender；取消只发出优雅取消信号，等待核心任务完成清理后再重置 UI。
- 应用退出先停止 sender，再取消并等待 receiver，不能先删除核心正在使用的目录。
- completed、failed、cancelled 互斥；失败状态保留安全摘要和可重试属性，不展示内部错误链。

## 5. 传输适配器契约

### 5.1 配置映射

| 桌面偏好 | sendmer 映射 | UI 规则 |
| --- | --- | --- |
| Relay 模式 | `SendOptions` / `ReceiveOptions` relay 配置 | 使用明确选项，不展示底层地址结构 |
| 重试与分块 | `ReceiveRetryPolicy` | 无效值在启动任务前拒绝 |
| 上传上限 | `max_upload_rate_bytes_per_sec` | 输入 `1..10240 MiB/s`，checked multiplication 转为 bytes/s；不限速为 `None` |
| 持久缓存 | `ReceiveCacheOptions` | 默认启用；新条目 TTL 为 `1 / 7 / 30` 天，默认 7 天 |
| 清理过期缓存 | `prune_receive_cache` | 只报告 removed/retained/active/unknown，不宣称清空全部缓存 |

上传上限是一个 sender 对所有接收方共享的 payload 平均上限，不包含全部 QUIC、Bao 或 relay
开销。桌面客户端不实现第二套 limiter，也不将它描述为精确线路 QoS。

持久缓存目录由桌面客户端在系统 cache 根下派生并传给 sendmer；桌面客户端不解析其中数据。
失败或取消保留已验证范围，成功导出删除对应条目。TTL 变更只影响之后创建的新条目；prune
保留活动、未过期、损坏和未来 schema 条目。

### 5.2 事件与错误映射

传输适配器实现 `sendmer::EventEmitter`，经无锁 channel 把事件交给 UI。消费者先过滤旧 generation，
再使用上游 `TransferEventStreamValidator` 校验 schema、session、role、sequence、文件名和终态。
首次违反契约后保持拒绝，直到用户显式启动新传输并重置验证器；验证通过后才投影 UI。

- `started`、`progress` 和 `file_names` 是非终态。
- `completed`、`failed`、`cancelled` 是唯一终态。
- 未知 schema、重复序号或序号缺口进入安全失败状态，不猜测事件含义。
- `TransferError.code` 驱动本地化摘要，`phase` 驱动失败位置，`retryable` 决定是否提供重试。
- 日志和历史不得持久化完整 ticket、绝对路径、节点密钥或底层连接标识。

历史保存在应用数据目录的 `history.json`，只包含角色、展示路径、大小、耗时、平均速度、时间、
结果，以及可选 session ID、错误码和阶段；新增字段保持旧文件反序列化兼容。

## 6. 既有交互与视觉规范（继承行为契约）

- 默认窗口 `1024x720`，最小 `760x560`；内容区滚动，固定控件不得因状态或翻译改变布局尺寸。
- 发送和接收位于同一传输工作区；侧栏提供工作区、历史和设置导航。活动卡片与结果摘要
  位于表单前方，诊断与更新作为次级工具。
- 接收空闲态固定为三步：`1` 传输票据、`2` 保存位置、`3` 开始接收。
- 票据输入使用 GPUI 原生文本输入，支持输入法、选择、键盘粘贴和长文本；粘贴与浏览是次级动作。
- 接收主按钮是唯一宽主按钮：无票据时禁用，失败时原位变为重试，传输中变为停止。
- 帮助内容只在展开后出现，不与接收按钮竞争，也不复制票据输入提示。
- relay、重试、下载分块、上传上限和持久缓存集中在传输设置；二元值用开关，枚举用选项控件，
  数值使用稳定宽度输入。
- 主题和语言使用紧凑控件；语言浮层在最上层并独立滚动，21 个 locale 均有核心导航与设置文案。
- 任何传输或资源清理进行中都禁用会改变资源语义的路径、票据和配置动作。侧栏导航只
  改变视图，不能重置传输；用户可以返回工作区停止任务。

界面验收至少覆盖 `1024x720` 与 `760x560` 的发送、接收和设置页，以及语言浮层。长票据、
禁用态、失败重试、长翻译和帮助展开需有可重复检查，不能只凭编译通过宣称视觉完成。

## 7. 既有平台、更新与发布契约

| 平台 | 发布资产 |
| --- | --- |
| Windows x64、ARM64 | NSIS 安装器、便携 ZIP。自动更新使用 NSIS 安装器 |
| Linux amd64、ARM64 | AppImage、DEB。自动更新使用 AppImage |
| macOS Apple Silicon | DMG、应用更新归档 |

更新归档由 cargo-packager 使用同一 minisign 信任链签名；`latest.json` 按 `OS-ARCH` 映射下载
地址、签名和安装格式。客户端只在签名验证通过后进入安装路径；启动时静默检查，用户主动检查
时才展示最新状态或错误。

CI 在 Windows、Ubuntu 和 macOS 执行 fmt、check、Clippy 和 tests。Release 在五个原生执行器
上构建，核对安装包中的二进制架构。汇总作业使用应用内置公钥验证更新签名，并验证最终校验和。
每个发布批次同时上传包、
`SHA256SUMS`、SPDX SBOM、Sigstore bundle 和 GitHub provenance attestation；签名与证明校验
失败时停止发布。Release 正文由 tag 提交范围生成，重跑同一 tag 时幂等更新。

## 8. 已完成阶段与版本矩阵

| 桌面版本 | sendmer 版本 | 已完成范围 |
| --- | --- | --- |
| `v0.3.0` | `0.7.0` | opaque `SendHandle`、上传速率配置、接收页初次层级收敛 |
| `v0.4.0` | `0.8.0` | 版本化事件、结构化错误、历史诊断字段和三平台发布 |
| `v0.5.0` | `0.9.0` | 三步接收工作流、持久接收缓存开关/TTL/prune、完整本地化与视觉验收 |
| `v0.6.0` | `0.10.0` | 会话生命周期、接收方上限、TM1 选择、跨进程兼容回归和 Windows 原生截图验收 |
| `v0.7.0` | `0.11.0` | 诊断报告导出、票据与焦点修复、传输事件流校验、GPUI Kit 依赖迁移 |
| `v0.7.1` | `0.11.0` | 修复 macOS 应用图标 |
| `v0.7.3` | `0.11.0` | 六平台原生打包、Windows ARM64、Linux ARM64、完整应用包签名和统一二进制名 |
| `v0.8.0` | `0.13.0` | 公开 API 适配、TM1 manifest 与持久接收缓存 feature、五目标原生打包和 ARM64-only macOS 发布 |

`v0.6.0` 只消费 sendmer 已发布能力，不引入账号、云存储、后台同步、
内核级网络故障注入或跨设备永久续传。

### 8.1 历史 A10 质量改进记录（不再单独排期）

`v0.7.0` 收录已完成的桌面改进。2026-08-26 已完成诊断导出子项：诊断面板可将仅含支持安全字段的
摘要保存为带时间戳的文本文件；报告固定包含角色、阶段、错误码、错误阶段、序号、耗时和
安全摘要，使用不覆盖写入，保存成功和权限失败均有本地化状态提示，并已补充文件名、内容
脱敏、稳定阶段值和重复写入保护测试。2026-08-27 已完成长票据输入边界子项：剪贴板和键盘
替换均限制为 16,384 字节，超限时保留原值并显示本地化提示，窄窗口文本不会撑破输入框；
2026-08-27 已修正票据和上传上限输入的 GPUI 焦点绑定，并扩展 Windows 截图脚本；2026-08-31
已在 Windows 真实窗口运行 `scripts/capture-ui-acceptance.ps1`，输出覆盖默认/最小窗口、语言
下拉、票据键盘焦点、格式错误后的失败与重试、帮助展开和超长票据提示的截图与操作日志。真实
网络失败重试、高 DPI、更新失败恢复和完整 Windows 原生截图验收仍未完成。2026-09-02 已补齐
发送/接收 tab 的 `aria-selected` 与语言选项容器的 `ListBox` 语义，并由同一脚本通过 Windows
UI Automation 校验选中状态；AccessKit 语义子项完成，但不代表完整辅助技术验收完成。

#### A10.2 已完成：接入 sendmer v0.11.0

`AlterSendmer v0.7.0` 使用 sendmer 提供的事件流校验器。

- 界面更新前，校验器检查会话、角色、序号和事件状态。
- 校验失败后，桌面端停止接收该次传输的后续事件。开始新传输时重建校验状态。
- 跨进程测试覆盖常规文件和 TM1 目录传输。

历史代码结构拆分（`d553615`）及 Windows 选择器、系统目录打开和进度信息修复
（`e46b9d9`、`87091d4`）继续保留；历史 42 项测试不替代最新候选测试。
未完成的桌面质量改进原归入 P0，恢复与传输证据原归入 P1；现按第 9 节映射执行。后台 daemon、跨设备同步、
账号、云端托管和多租户控制面仍须独立产品设计，不进入当前一次性文件传输主线。

## 9. 唯一现行开发计划：Rune 重构（2026-12-20）

### 9.1 技术决策与执行状态

维护者确定 Rune 为长期目标 GUI 框架。RoamSend 是个人长期项目，不设固定交付日期。
迁移成本不是否决条件，但不得以架构目标替代实际验收。采用同一仓库、逐阶段重构、独立 PR。
现有 NSH 客户端是冻结的功能、数据兼容、视觉与行为参考，不作为第二条长期产品线。
不继续增加 NSH 专属功能。必要的维护性修复由维护者单独决定，不得阻塞新架构的独立研究。
最终删除 NSH、GPUI Kit、GPUI 及相关桥接依赖。保留历史版本和可回溯提交，不删除已发布资产。

- 当前代码基线：[RoamSend main](https://github.com/bruceblink/roamsend/tree/2a050cf6dfde11746c296f049b369288ab31b37d)，tree `309b635f62a22e8bf6b1714c3eaf1bccfa0c42dc`。
- Rune 静态研究基线：[Rune dev](https://github.com/anomalyco/rune/tree/75744cec4665b9e11516d1a69f31c588cdef3e9a)。此 SHA 是 R0 的候选依赖，不是已经通过构建的依赖。上游仍处于 pre-release，README 推荐固定 dev SHA；当前 rust-toolchain.toml 为 Rust 1.99.1。RoamSend 实际最低 Rust 版本须由 R0 的干净构建确定，不能直接照抄上游工具链。
- [当前 main CI 47950931704](https://github.com/bruceblink/roamsend/actions/runs/47950931704)：Windows 和 Linux 原生桌面工作流失败；macOS job 成功，但 macOS 未执行完整原生传输矩阵。不能称旧客户端完整验收通过。
- [PR #8](https://github.com/bruceblink/roamsend/pull/8) 在本次读取时仍处于 open 状态，处理旧 NSH/GPUI GTK portal 目录选择器问题。其说明记录 Windows TM1 单文件导出还需 sendmer 正式发布修复。本计划不关闭、合并、修改该 PR，也不把其中候选证据当成 main 的通过结果。
- 旧 P0–P6 的完整计划、旧版本目标和未完成工作见[冻结的历史主线](https://github.com/bruceblink/roamsend/blob/2a050cf6dfde11746c296f049b369288ab31b37d/docs/MAINLINE.md#9-唯一线性开发计划2026-12-06-对齐)。P0–P6 不再是现行开发队列，其需求和门禁映射至 R0–R14；未验证项仍然未验证。
- 当前唯一执行位置为 **R0（待实施）**。本次变更仅制定设计。没有修改 Cargo manifest、实现代码、原型资源、CI 或 release；没有执行 Rune 构建、设备测试或 A/B 性能测试。

选型理由：Rune 将布局、文本、状态更新、绘制和平台宿主纳入同一上游体系；有机会减少 NSH → NSH Platform GPUI → GPUI Kit → GPUI 的适配链和版本协调，并统一移动端与桌面端设计语言。Rune 的内部 crate 数量并不等于应用复杂度，其独立平台后端也不意味着行为天然一致。与 Siftivra 共享 Rune 工程经验即可，不强制两个产品使用同一 SHA，也不提前建立公共组件框架。发生框架问题时先固定复现，按 Rune README 的贡献规则向上游提交 issue（上游不接收 PR）；安全问题走其私有报告渠道，等待修复或审查过的最小补丁。不得因赶进度回退为双框架长期维护。

### 9.2 Rune 已观察能力、限制与证据

以下证据均固定于候选 SHA，属于静态源码与文档抽查，不是 RoamSend 运行结果。

- [README.md](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/README.md)、[Cargo.toml](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/Cargo.toml)、[Rust 工具链](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/rust-toolchain.toml)：Rust 原生 GPU 界面，覆盖桌面与移动宿主；固定同一 Git URL 和 revision。优先 Git pin，不能误选 crates.io 同名脚本语言。升级 Rune 独立 PR，锁文件、许可证、feature、编译和交互回归一并审查。上游 MIT 许可证与[第三方声明](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/THIRD_PARTY_NOTICES.md)须随适用分发保留；RoamSend 现有 AGPL-3.0 许可不变。
- [ARCHITECTURE.md](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/ARCHITECTURE.md)：通用 input、poll、view、layout、paint 主要仍运行在调用线程，原生应用通常为 OS UI 线程。已有部分异步呈现路径（Android Vulkan submit/present、特定 macOS overlay、可选 retained-layer 与特定 Metal pose lease）。它们不是通用独立渲染线程，不能作为应用性能承诺。
- [Hello](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/examples/hello/src/main.rs)、[Live Values](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/examples/live-values/src/main.rs)、[框架 API 指南](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/crates/rune/README.md)：App/AppSpec/Cx/El、Live/LiveText、虚拟列表、Latest、headless 截图与脚本交互存在。进度可以通过细粒度订阅更新；实际开销须测量。Latest 只用于可丢弃旧结果的查询，不用于必须完整处理的传输事件。
- [桌面拖放示例](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/examples/drop-files/src/main.rs)：桌面文件拖放、打开和 reveal 等 API 存在；系统 chooser、IME、clipboard、高 DPI、无障碍和真实文件传输仍须逐平台验证。
- [IOS.md](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/IOS.md)、[iOS picker](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/crates/rune/src/platform/ios/picker.rs)：UIKit/CAMetalLayer/CADisplayLink、输入法、VoiceOver、safe area、剪贴板、文档选择和生命周期桥接存在。picker 包含有界 security-scoped URL guard；路径或 UI 对象的有效期不能替代持续文件授权。iOS GPU 实际后端由固定版本配置决定，不假定所有平台均走原生 Metal。模拟器验证不证明设备权限、锁屏或后台传输。
- [ANDROID.md](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/ANDROID.md)、[Android document provider](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/crates/rune/src/platform/android/document.rs)、[Android Hello](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/examples/android-hello/src/lib.rs)：Kotlin RuneActivity/RuneView + JNI + ANativeWindow、IME、TalkBack、SAF、分享入口存在。Android provider 用 ContentResolver 文件描述符提供 FileHandle；路径式 open_file/open_folder/save_file 在该平台被拒绝。目录树授权、持久 URI 权限、后台服务、非原子 provider 写入及 sendmer PathBuf 适配是本产品待验证项。
- [Rune CLI](https://github.com/anomalyco/rune/blob/75744cec4665b9e11516d1a69f31c588cdef3e9a/crates/rune-cli/README.md)：pin 同步、开发和打包工具存在。使用前验证实际 feature、工具链、锁解析与可复现安装；不自动替换现有 cargo-packager 更新信任链。

开发基线优先 macOS Apple Silicon，移动端最小运行验证必须在完整业务重构前完成。
Windows x64、Linux x86_64、iOS Simulator、Android Emulator 进入早期 probe；Windows ARM64、Linux ARM64 及移动真机不能由交叉编译或模拟器代替，后续单独验收。Web 不属于本轮范围。

### 9.3 目标产品与交互设计

产品目标：一个无需强制账号、默认不托管用户文件、支持直接连接和加密 relay 回退的原生文件传输工具。
五个平台共享现有已批准原型的视觉规范、导航、组件布局、交互层级与响应式行为。Rune 重构不重新设计 UI；仅允许必要的系统能力、真实业务状态、无障碍与设备适配差异，且必须按下列规则审查和验收。
核心场景按顺序为手动 ticket 传输、可恢复传输、附近设备发现与接收确认、远程短邀请码、丰富的文件选择和分享。
首次运行直接进入工作区；不强制登录、不可自动接受未知设备或在未授权前读取对方内容。

- 工作区：展示当前真实会话。遵循下列原型锁定契约，实现同一个工作区、活动记录（Activity）、传输设置（Settings）。桌面默认 1024×720、最小 760×560 逻辑尺寸，移动端以原型已有的 390×844 responsive 视图为基准；按实际客户区与 DPI 布局。不得以移动端为理由另起导航或设计语言。
- 发送：选择来源 → 验证授权、文件数量、大小 → 开始共享 → 显示/复制/保存 ticket → 真实连接、进度与结果 → 停止并清理。准备期间可取消；等待接收方不伪造传输进度。
- 接收：粘贴或导入 ticket → 验证字节、格式与目的地授权 → 明确开始接收 → 展示进度、导出与清理 → 结果和 reveal/分享。目标冲突保持原文件；失败只在上游允许时提供重试。完成状态来自真实返回与完整性证据。
- Activity：真实会话、历史摘要、终态、错误码、重试与恢复信息；取消、拒绝、失败、过期与已验证成功必须区分。后续大列表使用稳定主键的虚拟化，不提前暴露多任务功能。
- Settings：21 种现有 locale、浅色/深色/系统主题、现有 relay/重试/分块/上传上限/接收方数量/会话生命周期/manifest/缓存/诊断/更新。一次修改须有持久化结果；失败保留上一个有效值。上传速率保留 MiB/s 输入，显示速率单位与业务含义一致。默认不自动复制 ticket；用户显式启用才允许。
- UI 由真实状态和能力字段决定操作是否可用，宿主也校验相同规则；不出现无实际实现的暂停、继续、后台传输或安全授权按钮。无障碍使用语义 label、role、focus 和状态公告，不能仅依赖颜色、图标或截图。检查 CJK 输入、RTL、非 BMP 字符、长翻译、增大字号、触摸目标与键盘导航。
- 保留票据、诊断、路径及失败重试边界。近距发现、短 PIN/QR、照片分享、后台服务等按后续阶段实现，不在旧功能对等阶段强加新需求。

### 9.3.1 已批准 UI 原型锁定契约（2026-12-20）

维护者明确要求 Rune 实现与当前已批准 UI 原型保持一致。唯一视觉与交互参考为
[`prototypes/native-transfer-workspace/`](https://github.com/bruceblink/roamsend/tree/2a050cf6dfde11746c296f049b369288ab31b37d/prototypes/native-transfer-workspace)，
沿用 2026-12-06 已批准的配色与样式，以及 [design-qa.md](../design-qa.md) 记录的原型原始 SHA-256、
几何测量、历史截图和已确认的生产行为差异。其 `index.html`、`styles.css`、`app.js` 原始设计文件不得修改，
不生成替代原型，不将 Rune 默认主题、示例组件风格或旧 NSH 缺陷作为新的视觉标准。原型中的 README 保持历史说明。

- 统一设计 token：浅色与深色背景、表面、分隔线、强调色、文字、状态色、阴影、圆角、图标、字重、排版、
  组件尺寸、间距与滚动留白以原型 CSS 及同平台参考测量为准。例如深色 canvas `#0d1117`、accent `#83e2bf`，
  浅色 canvas `#f2f7f5`、accent `#087b56`；使用原型的字体层级和可用平台字体回退，不硬编码只适用于中文的单行高度。
  不更改主次按钮位置、页面层级或交互反馈来迁就框架默认组件。原型中的动态演示数据必须替换为真实状态。
- 响应式布局按现有 styles.css 的两个断点移植到 Rune 逻辑坐标：
  宽度大于 900 使用 76 高顶栏、230 宽侧栏、独立主内容滚动和双列发送/接收卡片；
  640 < 宽度 ≤ 900 改为顶栏下的横向导航，保持双列卡片；
  宽度 ≤ 640 使用 68 高顶栏、可横向滚动导航和单列卡片。
  主区的标题、发送/接收组合区、活动内容与历史摘要按原型实际顺序排列。
  390×844 移动参考沿用已有响应式视图；不得另行引入底部导航、分离发送/接收页面或替换工作区布局。
  safe area、系统键盘、横竖屏、增大字号、RTL、原生窗口 chrome 和平台辅助技术需适配，
  只在必要范围内产生可说明差异。逻辑单位与像素比例必须实测，不把 CSS px 固定为物理像素。
- 保持当前 RoamSend 产品身份、真实 ticket/发送/接收/停止/重试及安全语义。
  原型的旧名称、虚构数据、暂停/继续演示或账号装饰不能覆盖真实产品状态。
  [既有生产差异](../design-qa.md#state-matching)仍须逐项验证，不能用虚构进度、账号、已完成记录、
  假暂停、假后台运行或模拟权限来匹配像素。未具备的功能只展示真实可用状态。
- 新增功能应扩展既有设计语言，不重排已批准的工作区或设置。
  如确需改变已有视觉、布局或交互规则，先提供原型对照、原因、受影响页面/尺寸和新旧截图，
  由维护者明确批准后才可改变基准；不能单方面修改原型、放宽门禁或将差异解释为重构自由度。
- 验收：保持现有 1440×1024、1024×720、760×560 三个桌面尺寸与三页面/双主题 18 张静态、
  4 组功能状态的 22 对图像矩阵；Windows/Linux 各一套，macOS 按实际 Retina 客户区完成对应矩阵。
  补充 390×844 的三页面/双主题 6 组移动视觉对照（iOS、Android 各自记录），以及 640/641、
  900/901 逻辑宽度断点两侧布局检查。移动端以真实 OS 客户区和 safe area 对齐可比较区域，单独记录
  不可直接比较的系统 chrome 与布局差异；不得通过重采样或遮罩隐藏差异。
  同主题/语言/状态且匹配原始客户区像素，保留原图、并排、叠加、差分、参考源码哈希和实际显示倍率；
  逐图审核颜色、几何、顺序、间距、字体、对齐、滚动、焦点和响应式导航。
  原生 OS 字体 rasterization、系统权限弹窗和业务真实状态差异有独立记录，不承诺逐像素零差异，
  但任何未经批准的设计偏离、裁切、重叠、不可达控件或缺失证据均阻止视觉验收。
  Headless 捕获只验证布局，不替代实际原生截图、交互和完整传输。

### 9.4 目标架构与模块迁移

采用 Rust workspace、一个应用状态所有者、一个传输 runtime、一个 Rune UI 体系。
以下目录是 R1/R3 的目标提案，不是当前目录；不为了形式增加 crate。最初可以将 adapter、storage、platform contract 置于 core 的模块中，出现明确独立测试或平台依赖需求再拆分。

```text
roamsend/
  crates/
    roamsend-core/       # 领域模型、应用命令、状态机、事件投影、端口
    roamsend-transfer/   # sendmer 公开契约、生命周期、事件与取消适配
    roamsend-platform/   # 授权文件/目录、存储、系统能力及平台实现
    roamsend-ui/         # Rune 共享设计系统、页面、投影与绑定
  apps/
    desktop/             # macOS / Windows / Linux 的组合入口
    ios/                 # iOS host、权限、应用生命周期与签名配置
    android/             # Android host、JNI、Manifest 与服务
```

依赖方向：core 不依赖 Rune、NSH 或任何 OS UI API。transfer 和 platform 实现 core 的端口；
ui 依赖 core 的只读 ViewState 和类型化 Command，不访问 core 私有 worker、文件系统缓存或网络。
apps 负责组合依赖、runtime 初始化、窗口/Activity 生命周期接入。平台原生桥接允许少量 Swift/UIKit、Kotlin/JNI，
只处理系统能力，不复制传输逻辑或创建独立业务状态。业务网络、校验、持久缓存和限速由已发布 sendmer 负责。
不得形成 Rune 包裹 NSH/GPUI、双 UI runtime 或 JS bridge 的过渡永久架构。

静态源码迁移清单（链接均固定于当前 RoamSend 基线）：

- [src/transfer.rs](https://github.com/bruceblink/roamsend/blob/2a050cf6dfde11746c296f049b369288ab31b37d/src/transfer.rs) 与 transfer_tests.rs：优先迁移公开 API 适配和现有契约测试。保留 sendmer = 0.13.0、manifest、persistent-recovery，除非另一个经过门禁的正式依赖升级 PR 完成。发送返回 SendHandle，接收结果同时捕获 terminal event；现有 try_send + unbounded channel 需要在解耦阶段检查过载边界，不得丢失协议序号。应用不直接操作 iroh-blobs 传输或 sendmer 私有存储；现存直接依赖逐一审计后才移除。
- [src/app.rs](https://github.com/bruceblink/roamsend/blob/2a050cf6dfde11746c296f049b369288ab31b37d/src/app.rs)、app_model.rs、app_events.rs、app_event_order.rs、app_transfer.rs、app_send_lifecycle.rs、app_actions.rs：提取生命周期、事件验证、错误、历史与命令能力。现有 AlterSendmeApp 同时持有 GPUI Entity/FocusHandle、NSH state、传输句柄与偏好；这是真实耦合点。重写 UI 持有方式，不机械迁移旧字段。保留 event-order 测试，新增无 GUI reducer/effect 测试。
- [src/app_persistence.rs](https://github.com/bruceblink/roamsend/blob/2a050cf6dfde11746c296f049b369288ab31b37d/src/app_persistence.rs)、app_profile.rs、recovery.rs、app_diagnostics.rs、locale.rs、locales/、updater.rs、app_ticket_file.rs：复用数据含义、格式、序号和兼容 fixture；将阻塞文件 I/O 与 OS 路径解析移出 UI。恢复展示摘要不是 sendmer 核心校验凭据。更新检查与签名验证独立于 GUI 组件。
- [src/lib.rs](https://github.com/bruceblink/roamsend/blob/2a050cf6dfde11746c296f049b369288ab31b37d/src/lib.rs)、app_nsh.rs、app_nsh_preferences.rs、nsh_bridge.rs、nsh_ui*.rs、app_input.rs、app_window_view.rs：重写 Rune composition、导航、输入、主题与事件绑定。将 NSH 字符串 action 和 JSON 快照转换成类型化命令/投影；不暴露任意 host command。保留旧 fixture 与等价行为测试，不继续绑定 NSH 测试引擎。旧代码在迁移期只用于回归基线，R14 移除。
- prototypes/native-transfer-workspace/、design-qa.md、docs/desktop-acceptance.md、docs/weak-network-acceptance.md、scripts/：保留真实验收断言与历史证据；按 Rune 无障碍节点和原生宿主改造驱动，不用坐标点击、跳过失败断言或模拟网络替代既有真实传输测试。

### 9.5 数据流、并发和生命周期契约

状态所有权：一个应用控制器串行处理 Command、经过校验的事件、异步结果和平台生命周期消息；
状态机为显式 enum + reducer + effects。版本化只读 ViewState 向 Rune 发布，Rune 主线程拥有 UI-local
焦点、编辑器、浮层、滚动和导航状态。领域状态不复制到各页面。Tokio worker 拥有 I/O、SendHandle、
接收 cancellation、JoinHandle/cleanup completion 等资源，Rune 不阻塞等待网络、磁盘、锁或 shutdown。
窗口关闭不等于 transfer 终态；默认显式停止并等待清理，平台后台策略由能力与用户意图决定。

```text
Rune / platform input -> typed Command -> controller + reducer
                                           -> bounded effects -> Tokio / sendmer
sendmer ordered events -> validation -> lifecycle projection -> ViewState
operation result + cleanup acknowledgement -> controller -> terminal state
ViewState -> latest immutable snapshot / wake -> Rune UI / LiveText
```

- 命令含 request ID、session generation、所需能力；chooser、更新和持久化完成消息关联原始请求。重复开始、忙碌时修改路径/票据/资源策略、退出期间新指令由控制器拒绝，不依赖 UI 禁用。R3–R6 保留一次活动传输策略。多任务仅在 R9 的独立切片实现，须有独立生命周期、资源准入和公平性证据。
- 原始 TransferEvent 必须按 generation、role、session、schema、sequence 校验后投影。异常 schema、乱序、重复和缺口触发显式契约错误并停止接受本次流。核心回调不得阻塞 UI，不得静默丢弃事件。当前回调是同步非阻塞接口：R3 先建立有界缓冲、可检测 overflow 的粘滞故障信号及取消/资源清理通道；如果 sendmer 现行事件契约不能安全实现有界无损交付，先由 sendmer 发布支持的流控契约，禁止在原始序号流上合并 progress。故障/停止信号和终态不与 progress 争抢容量。
- 仅在原始事件通过校验后，合并 progress 投影。初始 UI 刷新上限建议 10 Hz（R5 实测后冻结），终态、错误、连接状态和可交互能力即时发布；无变化时不持续请求帧。Live/LiveText 仅更新视觉数值，不能控制传输。虚拟化长历史，不把所有文件名留在 UI。
- lifecycle 与 cleanup 双门禁：Idle → Preparing/Connecting → Sharing/Transferring → Exporting/Finalizing → terminal；Stopping 表示正在释放资源。Completed/Failed/Cancelled/Expired 明确区分，资源未释放时仍禁止重入。sender 的一次 peer 传输完成不等于停止共享；SendHandle 与其 status 仍决定共享生命周期。接收成功、用户取消、终态事件和 future 返回可能竞争，原子提交成功优先；取消请求不伪造结果，失败仅按结构化契约展示；迟到事件只可补充同 session 安全元数据，不覆盖已结算状态。每次 attempt 只有一条历史终态。
- 停止流程：拒绝新命令 → 请求停止 sender / 优雅取消 receiver → 等待结果和核心 cleanup → 释放文件授权/暂存/任务 → 原子提交必要状态 → 通知 UI 可退出。超时报告 cleanup pending/failed，不显示已经关闭；不提前删除 core 使用的文件，不用 abort 掩盖已提交结果。移动端 OS 强杀没有清理回调保证，启动时检查安全、已识别、非活动的暂存项，不猜测会话仍可继续。
- 票据是 bearer capability。UTF-8 16,384 字节上限；16,385 字节拒绝并保留此前接受值，正确处理 UTF-16 selection、IME 和非 BMP；不静默截断。发送票据和接收输入独立。默认无自动 clipboard 写入；仅用户授权导入/导出，禁止在日志、crash report、history、headless tree 或自动截图中暴露真实 ticket。
- 现有上传限制、receiver limit、session lifetime、TM1、缓存 TTL（1/7/30 日，默认 7 日）、prune active/unknown/unexpired 保留不变。缓存由核心维护，恢复与重试必须绑定同一合法 ticket/内容/目的地；不能承诺永久跨设备续传。禁止在客户端实现第二套 QUIC、PAKE、manifest、hash 或限速器。

### 9.6 平台文件与移动生命周期设计

核心应用命令使用经授权的 SourceSelection/DestinationSelection（设计名称），而非假定所有资源均为 PathBuf。
平台 adapter 负责授权、稳定资源身份、可读/可写能力、打开与释放。transfer adapter 仍按 sendmer 0.13.0 的已发布 PathBuf/receive options 契约工作。目录、多个文件以及受限 provider 不得伪装为已支持。

- 桌面：系统文件/目录选择、拖放、剪贴板、reveal、权限和路径冲突。保留用户实际选择，不自动跟随不受信符号链接或将外部路径映射为可写目标。验证 Windows UNC/长路径、Linux portal/Wayland/X11、macOS security scope/Retina/多屏，权限失效与用户取消单独处理。
- iOS：文档/照片选择、security-scoped access、sandbox、分享入口与通知；以有明确 lifetime 的 handle/lease 或用户同意的暂存副本作为来源。不得在 scope 已释放后依赖原始路径。iOS share extension、App Group、后台任务须分别设计和真机验证。不得为保持 socket 活跃滥用后台模式；系统挂起或杀进程时呈现真实中断，恢复依赖有效 ticket 和已验证缓存。
- Android：SAF content:// 和多文档选择、photo picker、系统分享 Intent；以 FileHandle/FD 读取，不做 URI → 假路径转换。不申请全盘存储访问来规避 SAF。用户明确授权时使用可验证的 URI 持久授权；否则重启后重新选择。旋转/Activity 重建不重启传输；仅在 OS 和用户授权允许时使用适当的前台服务、通知及停止入口。
- 初始兼容路径：若提供者只能流式读取，经容量预算、大小/权限校验与用户可见提示，复制到应用管理的唯一暂存目录，再交给 sendmer。避免未受控的全文件内存加载；实际空间不足前拒绝并安全清理；暂存读取失败不启动分享。原始来源不被修改。对大型目录、不可 seek、无已知大小或授权到期资源，如不能可靠实现则显式不支持，设计独立 sendmer 公共 API 扩展后再支持。
- 接收路径：优先支持 app-owned 目录及经验证的授权目标。sendmer 在受控本地目录完成校验和原子导出后，再由 adapter 以明确的用户授权向 provider 导出；外部 provider 不保证原子 rename 时不得声称最终外部文件具备相同原子性。先确认冲突与可用空间，禁止覆盖，失败保留可安全恢复的本地结果、报告仅部分导出的文件并回收自己创建的可识别临时项。最终用户可见成功须包含外部导出结果和相应完整性验证。
- OS suspend、设备锁屏、网络切换、后台执行期限、进程终止均独立建模；呈现“继续在后台”“系统已暂停/中断”“需重新授权”“可以重试”的真实能力，不能以 Rune 绘制生命周期推导传输生命周期。
- R0/R2 验证移动构建与授权 IO；R7/R8 实现生产业务和真机端到端。iOS/Android 不是桌面完成后的 UI 移植项目。每个不支持能力必须进入限制台账，不用静态截图和模拟器替代真机结果。

### 9.7 持久化、兼容、隐私与升级

- 保留现有安装标识 top.likanug.alter-sendme、旧 AlterSendme 路径和 ALTER_SENDMER_PROFILE_DIR/ALTER_SENDMER_WINDOW_SIZE 隔离约定，直到专门的兼容迁移通过；不根据项目显示名擅自修改安装身份。当前公开包名称历史保持不变。新的移动端 bundle/application ID 于 R2/R13 冻结并记录，不直接复制桌面签名配置。
- 从 src/app_profile.rs、app_persistence.rs 提取 theme、locale、preferences.json、history.json、recovery.json 与默认目录契约。读取既有字段和缺省值，拒绝未知未来 schema 的破坏性写入；旧历史 ticket 字段只读兼容并脱敏，不迁移成新持久凭据。测试缺失、损坏、未知字段、权限拒绝和空间不足。原子替换与单写者锁必须真实验证，避免 NSH 与 Rune 同时改写同一 profile；测试使用独立目录，不读真实用户文件。
- 数据迁移为幂等、事务式、可复验；若变更格式，先保存原始备份并验证恢复。回滚旧客户端不能读取新格式时，使用独立 profile 或经过验证的兼容导出，不覆盖旧原始数据。sendmer cache 保留目录与所有权，不执行新旧客户端共用写入或清空。
- 默认日志不写完整 ticket、私钥、原始路径、文件名/内容或设备个人信息；诊断只导出已有允许的安全摘要与必要资源计数。用户明确保存 ticket 不等于授权日志泄露。截图、headless/inspect socket、测试 evidence 使用合成数据。release 移除 devtools/inspect/hot-reload 等非必要调试能力并验证运行时不可打开；真实原生自动化在测试构建上运行。
- 不因 Rune 提供 bundle/update 就自动改变 cargo-packager、minisign、latest.json 或更新公钥。保留包架构、签名、公钥信任、资产完整性、失败不替换、升级回滚、SBOM、Sigstore、provenance 和 SHA-256，直到 R13 的替代设计通过。移动端遵循适用系统安装/签名与分发政策；不承诺上架商店或执行未经授权发布。
- 设备发现信息不代表身份或授权；短邀请码、PAKE、认证、撤销、会话上限等协议能力依赖 sendmer 已发布接口。新增网络/权限/密钥行为先冻结威胁模型和契约；安全要求与现行 PR 审查门禁保留。

### 9.8 分阶段实施与退出门禁

R0 → R1 → R2 → R3 → R4 → R5 → R6 → R7 → R8 → R9 → R10 → R11 → R12 → R13 → R14。
每阶段可拆分小 PR，每次只推进一个未完成切片。不得把计划、模拟数据、跳过的测试或上游示例当成验收。
任何必需平台无法验证时记为 blocked，保留当前阶段；允许修复本阶段必要的上游或工具链依赖，不跳至后续功能。

#### R0 — Rune 基线冻结与可复现工程研究

固定候选 SHA、依赖来源、Rust/Cargo、平台 SDK、features、Cargo.lock 和许可证，
建立独立最小 probe（不动生产依赖）。验证 macOS clean checkout 构建、真实窗口、headless 脚本/树、UI 唤醒 + Tokio 通信；
记录上游接口缺口、编译资源与诊断。退出：固定证据、可复跑命令和最小测试通过；证实候选 pin 可用才写正式依赖。
如需变更 SHA，记录差异和回归后重新冻结。不得发布版本。
具体交付包含 probe 的 Cargo.toml/Cargo.lock、可复现运行说明和 R0 验收记录。先在独立 probe root 执行 `cargo metadata --locked --format-version 1`、`cargo check --locked --all-targets`、`cargo test --locked`、`cargo run --locked`，再按固定 Rune 示例/API 增加 headless 截图与事件脚本。根据实际支持的 feature/target 记录命令；首次解析生成 lock 不加 --locked，之后所有验收使用 lock。当前 PR 不预创建虚假验收记录。

#### R1 — 产品和架构契约冻结

确认本节模块边界、状态/命令/效果、OS capability、文件授权、错误和数据迁移 fixture。
清点旧代码和测试，逐项编号关联新测试；按第 9.3.1 节验证原型三个设计文件哈希、参考几何、响应式断点及已批准生产差异，冻结唯一视觉基准和旧客户端不可删除的行为矩阵。
退出：设计 review 通过，状态竞争和文件权限用例可执行或有明确实现门禁；确认不会长期维护两套 UI。

#### R2 — 五个平台最小原生宿主与权限探针

同一 Rust view 在 macOS、Windows、Linux、iOS、Android 建立最小入口，不复制 UI。
逐平台验证启动首帧和退出、输入法/剪贴板、系统文件选择、native handle 授权与释放、resize/rotation/前后台及网络权限；
证明 Tokio runtime 与 sendmer 基础依赖可编译，使用合成 fixture 完成授权 IO 或确定真实阻塞。iOS simulator 与实际设备、Android emulator 与设备分别登记。
退出：五平台至少真实运行初始宿主，编译/运行/授权/真机缺口分开记录；关键移动 PathBuf/URI、安全作用域和导出策略成立。
移动真机的生产传输和后台策略保留给 R7/R8；如存在无法解决的基本能力阻塞，不进入 R3。

#### R3 — UI 无关业务核心与生命周期迁移

提取 core、transfer、platform ports 与 persistence，保持单活动会话。迁移现有 sendmer adapter、事件序号验证、取消与结果竞争、错误映射、配置/历史/恢复数据。
退出：无 Rune/NSH 的 core 测试可独立编译，现有 adapter/跨进程契约全部通过；新增 generation、重复开始、终态唯一、过载故障、stop/exit cleanup、陈旧 chooser、原子写和注入故障测试。
旧客户端如仍可构建，只作为过渡回归，不继续增加 UI 业务逻辑。

#### R4 — Rune 设计系统与自适应工作区

建立共享 token、主题、字体、语义组件、导航、21 locale 资源桥接；实现发送/接收/活动/设置骨架。
真实 ViewState 渲染与事件控制；未接入功能明确禁用。严格按第 9.3.1 节复现已有桌面与移动宽度原型；不使用独立移动设计或 Rune 默认样式重绘。
退出：headless 脚本验证稳定 key、语义树、菜单/输入边界、主题/缩放及原型断点；macOS 原生窗口与 390×844 移动宽度原型对照、逐图审查；无未经批准的视觉偏离、裁切、覆盖或不可达控件。

#### R5 — 真实传输纵向闭环

连接实际 sendmer，完成文件/目录选择、Ticket、发送/接收、进度、停止、错误/重试、导出、历史；不扩大核心协议。
验证双真实进程、独立 profile、原始 SHA-256、目的地冲突、取消及新会话归零；测试 16,384/16,385 字节、非 BMP、空文件、目录、中文路径、重复点击、迟到事件。
退出：至少 macOS 真实 Rune GUI + 第二真实 endpoint 完成双向流程及对应 core 契约；模拟交互不算通过。Windows/Linux 全矩阵在 R6。

#### R6 — 三大桌面平台功能对等与恢复

补齐设置、诊断、恢复元数据、Prune、更新接口及桌面原生行为。
继承 P0 的 12 项真实工作流与 22 组同尺寸/同状态的原始像素比较（Windows/Linux 各一套，macOS 完整功能与 Retina 对比），执行第 9.3.1 节的完整桌面视觉锁定门禁，相同功能改名必须有一一对应关系。新增真实权限失败、拖放、剪贴板恢复、IME、UI Automation/AT-SPI/VoiceOver、DPI、多屏与退出清理。
继承 P1 大文件、海量小文件、TM1、持久缓存跨进程重试的基础一致性，最终弱网矩阵归 R10。
退出：macOS/Windows/Linux 当前候选的原生功能、视觉审查和扰动前后 SHA-256 通过；Windows TM1 上游发布阻塞仍存在则不得标为通过。历史原生失败不豁免。

#### R7 — iOS 生产客户端

使用 R2 验证过的 host，接入共享 core/view；沿用第 9.3.1 节响应式移动原型，实现文档、照片、接收导出授权、分享入口（若支持）、生命周期、网络权限、通知和恢复策略。
退出：真机与桌面双向文件传输、权限拒绝/取消/过期、provider 文件、目标冲突、锁屏/退后台/被杀重启、低存储、旋转、键盘和 VoiceOver 原生验证；完成第 9.3.1 节 iOS 移动原型 6 组对照及差异审查。只支持系统允许的后台策略，不以持续运行作为不实承诺。

#### R8 — Android 生产客户端

使用 R2 host，沿用第 9.3.1 节响应式移动原型，实现 SAF/FD、provider export、分享 Intent、必要前台服务（仅在许可条件成立时）、通知/取消/恢复、Activity 重建。
退出：真实 Android 设备与桌面/iOS 的双向传输，权限撤销、非文件 URI、未知大小、provider 失败、进程重启、旋转、切后台、弱存储、IME/TalkBack 验证；完成第 9.3.1 节 Android 移动原型 6 组对照及差异审查。不得使用全盘授权或路径猜测绕过系统。

#### R9 — 附近设备、授权安全、邀请与体验增强

承接旧 P2→P3→P4 顺序：先发现与接收确认，再认证和短码威胁模型，最后多文件/混合目录/冲突策略、
并发任务、短文本/剪贴板、QR 与完成摘要。每子阶段冻结接口并获得必要 sendmer 正式版本才接入。
发现数据只作候选；身份变化需确认；短 PIN 不直接当 bearer ticket；协议层安全能力不可用则保留手动 ticket。
退出：真实局域网、跨网/relay、IPv4/IPv6、取消/拒绝/重复、越权回归与资源上限测试通过；所有功能与允许状态对应。

#### R10 — 五平台互操作与真实弱网回归

以五平台组成有向互操作矩阵（5×4 = 20 个跨平台方向；同平台另测），逐格记录版本、设备、路径、网络、文件集合、
发送/接收 SHA-256、结果和清理。至少覆盖手动 ticket、TM1、直连/relay 回退，核对旧发布桌面与新 Rune 的协议兼容，不擅自变更格式。
按[弱网验收说明](weak-network-acceptance.md)在隔离接口执行 150 ms RTT、抖动、限速、丢包、断网与组合场景；
移动真实网络切换/前后台单列测试。最终摘要一致、目标冲突保护、恢复复用、安全清理与资源无泄漏。
退出：每一必需格有实际证据；跨编译、同机模拟、未执行或只测 relay-disabled 不算完成。

#### R11 — 性能、稳定性与资源治理

测量冷/暖启动首个可交互帧、CPU/RSS、GPU/帧 P50/P95/P99、进度投影延迟、传输吞吐、尾延迟、
缓存/暂存磁盘、队列峰值、句柄和 Tokio 任务回收、移动能耗/温升。使用 release 或明确的 perf profile，固定硬件、系统、刷新率、
文件样本、sendmer 版本、网络条件，配对交替重复，保留所有结果。低频采样和 idle 应无周期性 UI 重绘。
建议初始实验：各平台每组冷/暖启动至少 20 次，1 小时空闲、1 小时持续传输及 100 次取消重启；有可运行 NSH 基线时同条件 A/B。
初始目标（尚非实测速率或正式通过阈值）：稳定 60 Hz 目标场景 P95 帧耗时不超过 16.7 ms，进度端到端 P95 ≤ 200 ms，
控制操作 P95 ≤ 100 ms；实际刷新率、测量点、波动与例外在 R11 冻结。网络吞吐不低于对照可重复波动范围；零终态丢失、零校验失败、零持续资源增长。
退出：固定预算经审查并通过；无对照设备如实记录，不能宣称 Rune 性能胜出。若未达到目标，保留阻塞并修复或经明确设计审查调整目标，不静默放宽。

#### R12 — 无障碍、国际化和交互打磨

完成 21 locale 缺失键检查、RTL/长翻译、CJK/非 BMP、系统字体缩放、对比度、键盘/焦点与触摸路径。
真实辅助技术操作关键路径，验证隐私字段不会被误读/记录。补充多屏 Retina、分数 DPI、窄窗口和移动 safe area。
退出：所有支持平台核心路径可完成，无阻断或裁切，第 9.3.1 节五平台对应视觉与响应式证据全部完成且逐图审查，截图/录屏/语义树与实机日志绑定候选提交；未获维护者批准的原型差异必须修复，不替换原型以掩盖回归。

#### R13 — 五平台发行与升级演练

桌面 macOS Apple Silicon、Windows x64/ARM64、Linux amd64/ARM64 保留原有安装/签名/更新兼容。
iOS 和 Android 明确支持版本/架构、签名、安装、卸载、升级、回滚和权限声明；真实设备安装并验证数据迁移。
核对 bundle identity、二进制架构、minisign、SHA-256、SBOM、Sigstore、provenance、更新签名失败不替换及调试功能关闭。
退出：所有适用 release rehearsal 证据通过，不创建正式 tag、不上传新 release，等待实际发布授权。

#### R14 — 正式切换与旧依赖清理

确认 R0–R13 全部适用门禁通过，无 unresolved blocker；移除 NSH、GPUI Kit、GPUI 直接和传递依赖、旧 UI 源码、
旧组件测试入口及无用 compatibility bridge；保持产品、安装与数据兼容。检查各目标 cargo tree/lock，无残留 NSH/GPUI runtime。
记录旧版本可回退边界、恢复方法、已知 OS 限制与长期升级策略，保留历史证据和 Git 对照。退出：最终候选五平台构建与对应原生回归、
代码审查、CI、发行演练完整通过；经授权后再发布。后续新增功能进入同一主线，不恢复两套 GUI。

旧要求映射：P0 → R3–R6、R12、R13；P1 → R3、R5–R6、R10、R11；P2/P3/P4 → R9；
P5 移动端 → R2、R7、R8、R10、R12，原拟 CLI/headless 产品独立评估，当前 headless 仅作测试；
P6 → R10–R14。此前提出的 v0.8.x–v1.0.x 预排不再约束 Rune 重构，已发布版本不改动；新版本号和正式发布在 R13/R14 决定。

### 9.9 验收证据、风险与停止条件

每个 PR 记录 base/head/tree、固定 Rune rev 和 sendmer 版本、工具链/SDK、target、硬件/OS、执行命令、
fixture SHA-256、测试类别、case IDs、通过/失败/阻塞/未执行数量、原始日志和截图路径、已知限制、审查状态。
阶段状态仅接受 planned/in-progress/blocked/accepted；accepted 要求当前 head 的全部适用门禁通过，
不能引用 unrelated head 或旧基线冒充。静态分析、core test、headless、模拟器、真机、真实 GUI、真实网络和发行演练分别记录。

- 框架快速演进：固定 pin 与 feature，干净构建与独立升级；上游 API/平台缺口有最小复现，不能靠无限期本地 fork 掩盖。
- 移动文件授权：R2 提前证明能力；受限 provider 无法保持安全/完整性时不启用对应功能，必要时先推进 sendmer 公共契约。
- 状态与异步竞态：reducer/事件 validator/cleanup 测试；原始事件 overflow 安全失败，拒绝重复或过期命令。
- 数据兼容：以旧 schema fixture、隔离 profile 和 rollback 证明，禁止并发双写、旧数据无备份覆盖。
- 性能：记录具体对照和渲染路径；不依据技术宣传推断实测优势。
- 质量/发布：CI 红灯、缺少实机、签名或审查失败、未正式发布核心能力时停止；保持当前稳定版本，修复后复跑，不 bypass。

## 10. 质量门禁与发布顺序

每个独立功能提交前至少执行：

```text
cargo fmt --all -- --check
cargo check --workspace --all-targets --locked
cargo clippy --workspace --all-targets --all-features --locked -- -D warnings
cargo test --workspace --all-features --locked
```

受影响界面必须增加适用平台的原生截图和交互验收；Windows 保留默认/最小窗口截图。打包变更还需运行 portable 与相应原生
packager rehearsal。版本 tag 只能指向全部门禁通过的提交。Rune 重构期间根据阶段维护独立 core 与平台 probe 的 locked 检查；不可用的原生环境、未执行的设备测试或上游 CI 不代表通过。不得降低现有门禁来取得绿色 CI。

PR 自动推进规则（2026-12-04，维护者明确授权）：

- 每个独立变更在独立分支完成本地验证后提交并推送，创建或更新 PR，启动普通 Codex Code Review。
- 常规 PR 的 Codex Security Review 默认按明确授权执行，不自动扩大到其他工作。当前持续研发任务已有维护者明确要求核对代码和安全审查，因此该任务对当前 head 执行并核对两类审查；既有安全测试、权限边界、协议及恢复安全要求保持不变。
- 核对 PR 当前 head、对应 CI 结果和审查线程；修复未解决问题后对新 head 重新验证。
- 对涉及 UI 的变更，必须检查真实原生交互、对应原始尺寸截图和视觉差异，不能以静态截图或编译通过代替验收。保留 Windows/Linux 各 12 项原生用例和各 22 组截图的完整覆盖；macOS 与其他平台缺口按 R6、R7、R8、R12 补齐。
- 变更范围内的门禁全部通过、普通代码审查（以及维护者明确要求的专项审查）完成且无未解决的阻塞问题后，使用当前 head SHA 校验并自动合并，无需再次向维护者请求确认。合并后核对 main 的实际 SHA 和 tree，删除确认已合并的源分支，再同步主线，按本文件第 9 节顺序继续下一项。
- CI 失败、必需的审查未完成、必需的证据缺失、分支冲突或权限不足时保留未合并状态，优先自主修复。不得绕过门禁、伪造验收、强制推送主线或未经授权发布版本。
- 对合并、验收和后续进展提供可核验的提交、PR、CI 及截图证据。维护者的本次授权不改变协议、恢复安全或版本发布边界。

跨项目发布顺序固定为：

1. sendmer 完成功能、契约、测试、文档和版本提交。
2. sendmer 发布 crate 与 GitHub Release，并确认 crates.io 可解析。
3. RoamSend 使用 sendmer 的正式版本号升级，完成适配、contract tests、适用平台 CI 和原生验收。
4. 在明确授权且候选全部门禁通过后发布 RoamSend；不得使用 sendmer 本地 path 或 Git revision 绕过顺序。Rune 固定 Git revision 的规则与 sendmer 发布顺序独立。

## 11. 文档维护规则

- 本文件是 RoamSend 架构、UI 规范、版本矩阵和现行线性开发计划的唯一主线来源。
- README 只保留用户能力、安装、开发入口和公开边界；`MIGRATION.md` 只记录旧 Tauri 客户端迁移。 `design-qa.md` 只记录原型与视觉验收证据；`desktop-acceptance.md` 是真实原生功能验收台账；`weak-network-acceptance.md` 是弱网与恢复证据；CHANGELOG 仅记录版本变更。
- 每次 sendmer 或 RoamSend 发布后同步更新第 2、8、9 节，并核对 sendmer 依赖版本。第 9 节维护唯一现行 R0–R14 顺序，不另建平行路线。历史记录不能改写为新验收。
- 不再新增按单个功能拆分的长期设计文档；复杂功能先在本文件中冻结边界，再在代码/PR 中记录
  实施细节，避免形成多个互相漂移的“当前计划”。
