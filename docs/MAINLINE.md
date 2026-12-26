# RoamSend 主线设计与开发计划

RoamSend 原名 AlterSendmer。项目面向桌面和移动设备，当前公开发布包为 NSH/GPUI 桌面基线。
维护者于 2026-12-25 确定 Rune 原生重写为唯一研发主线，重新设计 UI 与软件功能。
本文件第 0 节定义现行计划；第 1 至第 10 节保留旧实现、功能及历史验收记录。旧 Tauri 迁移见 [迁移文档](MIGRATION.md)。

## 0. Rune 原生重写主线 V1（2026-12-25）

维护者于 2026-12-25 明确要求使用 Rune 重新实现 RoamSend，并重新打磨 UI 和软件功能。
本节是唯一现行产品、架构、研发与验收计划，优先于下文的历史 NSH/GPUI 设计和 P0–P6
计划。维护者于 2026-12-25 13:34 否定独立蓝色 R1 原型，要求先参照最新设计原型。
以仓库最新已批准的设计为视觉及交互起点，在原有设计语言中逐项打磨，不先换一套视觉风格。
旧实现、已发布安装包、原型和证据均保留；
不删除用户数据、不覆盖历史版本、不启动第二条长期客户端研发队列。没有固定交付期限。

### 0.1 当前证据和迁移边界

- 固定代码基线：[RoamSend main](https://github.com/bruceblink/roamsend/tree/58b59bbe8abe340c66ce6141474f56acee51e503)。
  根项目仍是 Rust 2024、NSH 0.7.2、GPUI Kit 0.11.0 和 sendmer 0.13.0。
  `experiments/rune-r0` 是独立 workspace，不是生产客户端。
- [现有 R0 实验](../experiments/rune-r0/README.md) 锁定 Rune 和 Rune Kit Core
  `080b6271e3f0d3e15b2d7c0a718265217a6a8084`、Rune Components 及契约
  `bc7a5291bcbfc8a2a7564adae6aaf68c41b417f2`、Rust 1.99.1。
  已有本机 macOS Metal、headless、合成状态和局部输入法实测证据，不等于完整原生产品验收。
  [PR #12](https://github.com/bruceblink/roamsend/pull/12) 仍需验证明确停机、任务回收与托管原生门禁。
- [Siftivra main](https://github.com/bruceblink/Siftivra/blob/08224deeff12a51ee028ba9f5d123c44a2afcb7b/apps/desktop/Cargo.toml)
  实际锁定 Rune `32ca207562f0f043d00773373f914f389ac7dc34`，Rust 1.100.1。
  [Rune Components main](https://github.com/bruceblink/rune-components/blob/76f03286c2d715700f2954274367765aee7808b2/Cargo.toml)
  仍引用 R0 的 Rune SHA。两产品尚未实现统一固定版本。R0 使用现有锁继续验收；R1
  以小型联合兼容候选确定双方共同的 Rune、Rune Kit Core、Rune Components 和契约版本，
  在双产品干净构建及相应真实平台验收后同步升级，不擅自替换任一已锁定依赖。
- [PR #13](https://github.com/bruceblink/roamsend/pull/13) 提出了正式 sendmer 0.14.1
  与旧 GTK 选择器修复，目前是候选而非已合并产品事实。sendmer 的正式版本、单文件和目录
  manifest、无覆盖导出及接收恢复能力对新客户端仍有价值；新 Rune UI 不继承老选择器驱动。
  固定 sendmer 版本前检查公开 API、跨进程真实传输及三平台证据。
- [PR #9](https://github.com/bruceblink/roamsend/pull/9) 的 R0–R14 架构研究和分层思路可参考，
  其旧工程基线不能作为当前依赖验收结果，但已批准原型的视觉参考仍有效。
  PR #8、#9、#10、#12、#13 原分支和历史记录不因本文而删除。
- **当前视觉参考**：[native-transfer-workspace](https://github.com/bruceblink/roamsend/tree/b709a351e7d07ab29747d1e54df5f1ca18de5aea/prototypes/native-transfer-workspace)。
  2026-12-25 13:34 核查 main `b709a351e7d07ab29747d1e54df5f1ca18de5aea`；
  最新原型目录提交为 `1dec58ead8fe869051480956e1f75be2f5098017`（独立滚动修复），
  当前原型树 `6948e6781113b2362464352446f0ba721c968261`，和已批准参考的文件 SHA-256 一致。
  [PR #15](https://github.com/bruceblink/roamsend/pull/15) 的蓝色单任务原型未获维护者认可；
  保留为被否定的实验，不合并、不作为视觉基线。其已验证的独立语义测试可作为研究参考，
  不能据此判定产品设计被批准。
- 旧客户端不再增加 NSH/GPUI 专属能力或视觉修补。适用门禁继续有效；
  独立 Rune CI 只有覆盖并验证相应要求后，才制定并审查门禁迁移，而不是跳过旧测试取得绿色结果。
- **2026-12-26 PR 整合**：以实际 main `80033e337c7e3c66ebcafd291ddf316d0efb6fa3` 为基线，统一
  合入 #13 的 sendmer 0.14.1 和 GTK chooser 修复（覆盖 #8 的四个脚本与原验收记录）、
  #12 的 R0 生命周期及严格原生证据核验、#17 的下载证据完整性核验。#9 的早期路线及 #10 的
  旧 R0 实验已由本节、已批准原型与当前锁定 workspace 替代，不回退较新的源码或依赖。
  所有旧 PR 及分支保留至当前整合候选完成适用 CI 与复验；不合并过时内容、不绕过旧门禁。
  移动端仍保留 iOS 和 Android 各三页面、两主题的 390 × 844 原型对照，涵盖原 640/900 断点；
  记录原生安全区、字体与系统渲染差异。完整 R0 合成证据不等于后续真实传输或产品验收。


### 0.2 产品定位、核心体验与功能优先级

**RoamSend 是面向个人跨设备场景的原生、加密、点对点文件传输工具。**
重点是用户能快速、安全地完成发送、接收和恢复，不是成为另一个网盘、远程控制器或聊天应用。

- 默认无需账号，不托管用户文件；直接连接优先，必要时允许加密 relay 回退。
  不将 relay 的可达性等同于完整传输或端到端授权。
- 初次使用无需配置网络、理解协议或进入设置。手动 ticket 是可复现的基础交付方式。
  发现附近设备和短邀请码是后续便捷入口，而非首个交付闭环的依赖。
- 用户任务的顺序为选择来源或接收目标、验证、明确授权、传输、校验/导出、结算。
  所有可见状态都源于真实事件和业务结果。
- V1 核心范围：真实文件/目录发送和接收，ticket 粘贴、复制、导入与保存；
  进度和速率、停止和可重试失败、完整性校验、目标冲突不覆盖、持久缓存、历史与诊断。
  这是旧已实现能力的迁移；视觉遵循最新已批准原型，功能语义按真实能力重新核验。
- 后续能力：附近设备发现与显式接收授权；移动端系统分享/文件权限；
  有证据的弱网恢复；短邀请码或二维码；批量来源/多任务调度。
  多任务功能需要独立资源预算、队列和取消契约，不以虚假占位按钮交付。
- 排除范围：公共文件托管、账号体系、跨设备同步、后台常驻服务器、媒体播放、
  内置聊天、远程控制、后台自动接受未知来源。确有产品价值时另立决策。
- 默认本地优先保存偏好、会话摘要和历史，不保存完整 ticket 到诊断或遥测。
  本地存储与协议版本分别管理；保留旧数据，只通过可验证的显式迁移读取，禁止破坏性覆盖。

### 0.3 重新打磨 UI：为任务而不是为技术展示设计

设计语言的目标是克制、明确、可信。先从上述最新已批准原型的实际界面和源文件出发，
保留有辨识度的薄荷绿/深绿色、深浅主题、视觉层级、工作区结构和自适应行为，
再逐项解决真实使用中的可读性、布局、状态反馈和功能问题。
不得把蓝色单模式设计或另建移动导航作为默认替代。外观有意改变应先展示同状态原始尺寸对照，
说明具体问题、影响和改进效果，经维护者评审后才形成新的视觉基线；避免再次推倒重来。

**工作区与信息架构**

- 桌面首先继承原型顶部品牌、就绪状态、主题入口、左侧工作区/活动记录/传输设置导航，
  以及工作区的标题、发送/接收双面板与下方活动传输列表。侧栏独立固定、主内容滚动。
  发送和接收各有明确主操作，按真实能力启用或禁用；不重复隐藏入口或将其改为单模式切换。
  原型标题可按小窗和长翻译做有限几何调整；不应只为了压缩空间而失去产品辨识度。
- 发送模式：空闲可直接选择文件、目录或拖放；选择后展示名称、数量、总大小与来源摘要；
  共享建立后将可复用 ticket 放在专用分享区，提供复制、保存、停止，等待接收方时显示真实等待状态。
- 接收模式：简洁的票据输入与导入入口，明确长度/格式错误；显示目标目录和接收确认；
  真正的发送者或文件元信息只能在协议返回后展示，不伪造设备名称、来源信任或文件预览。
- 活动：活动任务在上，历史按日期分组；详情展示已验证结果、失败阶段、错误说明、
  可重试条件、本地打开/揭示及清除操作。完成、取消、失败、拒绝、过期必须有不同语义。
- 设置：优先普通用户需要的主题、语言、接收目录、网络策略和恢复选项；
  高级速率、资源上限、重试/分块仅在 Advanced 区域；诊断和更新置于独立 About 区域。
  每个开关/设置必须实际生效，保存失败时恢复上个有效值并提示。不暴露尚不支持的功能。
- 移动：沿用原型在 900 逻辑单位以下将侧栏切换为顶部横向导航、640 以下将发送/接收和
  历史分组改为单列的响应式结构；活动和设置入口可达。不默认引入底部导航。
  尊重安全区域、系统分享、软件键盘、系统返回、Dynamic Type 和触控习惯，
  文件权限和系统分享由平台桥接；必要的原生差异单独记录并评审，不裁剪关键信息。

**视觉参考基线（原型复核，R4 用真实 Rune 窗口实现）**

- 默认桌面 1024 × 720，最小 760 × 560，宽屏检查 1440 × 1024；移动参考 390 × 844，
  额外检查窄屏、横屏、增大字号、Retina/混合 DPI。尺寸均为逻辑尺寸，截图需记录真实像素。
- 色值从原型 CSS 实际提取：深色 canvas `#0D1117`、surface `#121923`、text `#EEF4F8`、
  accent `#83E2BF`；浅色 canvas `#F2F7F5`、surface `#FFFFFF`、text `#13221E`、
  accent `#087B56`。保留发送面板的绿色视觉重点及浅/深色家族，不采用 PR #15 蓝色方案。
  原型分隔线是视觉元素，不假定满足交互边框对比度；以 Rune Components 的语义 token
  验证文字、边框和焦点，再以最小差异修订不合格角色，单独提供证据。
- 保留原型的紧凑按钮、面板圆角、标题和间距层级，映射到 Rune 逻辑单位。
  发现原型 1024 × 720 标题孤字换行、接收按钮换行、760 × 560 首屏需滚动、
  390 × 844 接收操作位于滚动区等问题，可围绕真实可读性逐项改善而非替换整个设计。
  重要名称、文件名、错误状态完整显示；长 ticket 在可控输入区域内滚动或折行，
  不截断真实值。移动重要触控区域至少 44 × 44 逻辑单位。
- 优先复用 Rune Components 的 Button、TextInput、Progress、Notice 和主题语义（实际 API
  以共同固定版本核验）；产品层实现 TransferComposer、SessionCard、TicketPanel、
  TransferTimeline、HistoryDetail、SettingsGroup。通用组件进入独立组件库需有明确复用证据。
- 进度未知显示活动状态，不是假百分比；100% 仅代表数据传输到达测量边界，
  待校验/导出/清理仍有独立提示。只有实际结果确认可用才标记 Verified/完成。
  不能以绿色进度条替代完整性证据。
- 键盘 Tab 顺序、默认动作、Escape/返回、CJK IME、长翻译、焦点恢复、可访问名称/角色/状态公告、
  高对比选择和减少动效均纳入验收。无障碍信息不依赖颜色或动画。

### 0.4 Rust / Rune 架构及工程边界

一个业务状态所有者、一个受监督的 Tokio runtime、一个 Rune UI 体系。Rune 只渲染状态及发出
类型化 Command，不直接读写底层文件、网络或进程句柄。

- 领域/应用层 `roamsend-core`：SessionId、Generation、Direction、Lifecycle、Capability、
  Command、Event、ViewState、错误分类、偏好语义及持久化端口。纯 Rust 确定性测试，
  不引用 Rune、NSH、GPUI 或平台 UI API。
- 传输适配层 `roamsend-transfer`：迁移实际
  [transfer.rs](https://github.com/bruceblink/roamsend/blob/58b59bbe8abe340c66ce6141474f56acee51e503/src/transfer.rs)
  的 sendmer 公开入口 `send_handle_with_events`、`receive_with_events_and_cancellation`、
  ReceiveOptions 与结构化 terminal event。不得访问 sendmer 私有模块或重复实现传输、限速与完整性协议。
  旧适配器使用 unbounded channel 并通过 try_send 交付事件；新模型需测量过载，使用有界队列和可靠终态，
  不把丢弃事件当作正常。如果合并进度，必须保留事件序列/业务语义且禁止跨 generation。
- 应用协调：从
  [app.rs](https://github.com/bruceblink/roamsend/blob/58b59bbe8abe340c66ce6141474f56acee51e503/src/app.rs)、
  [app_model.rs](https://github.com/bruceblink/roamsend/blob/58b59bbe8abe340c66ce6141474f56acee51e503/src/app_model.rs)、
  app_event_order、app_transfer、app_send_lifecycle、app_persistence 迁移业务约束而非旧视图。
  旧 AlterSendmeApp 持有界面、传输和持久化状态；新模型拆除这一耦合，保留事件次序、取消与终态不变量。
- 平台层 `roamsend-platform`：原生窗口、授权文件/目录、拖放、剪贴板、系统分享/回调、持久化、
  通知和生命周期契约。iOS security-scoped URL、Android Storage Access Framework/content URI
  不直接假定可转换为持久普通路径；权限失效须显式反馈。禁止权限绕行和无授权访问。
- UI 层 `roamsend-ui`：Rune 共享组件、语义主题、Keyed ViewState 投影与导航。
  UI 线程不执行阻塞 I/O、哈希、DB 或等待 worker；窗口关闭、后台、前台各有明确的宿主策略。
- 初期只建立必要独立 crate 和桌面组合入口；出现真实平台依赖后再分离 iOS/Android host，
  不为形式预建大量空 crate。可先在独立 workspace 验证，正式产品候选采用唯一生产 workspace。
- 按[后台任务生命周期工程规范](background-task-lifecycle.md)：
  每个任务保存所有权与可 join 句柄，取消和退出有明确有界策略；迟到事件 fencing 不等于真实 I/O 取消，
  终态先结算再回收，退出超时不宣称成功。关闭窗口时验证 worker 真实停止及资源回收。
- 依赖应固定真实 release 或经验证 Git SHA；不能同时运行两套 UI 框架作为最终产品。
  许可证和 notices 沿用实际各 crate 条款，发布前复核组合；不修改现有 RoamSend 许可证。

### 0.5 研发路线与阶段退出条件

按 R0 至 R14 顺序推进独立、可审查 PR。可先设计后依赖实验，但不得把下游实施写为已验收。
每个阶段的功能、适用 CI、普通代码审查和真实证据通过才开始依赖该阶段的后续正式实施。
此文档候选仅确定方向；未执行新的 Rune 构建、原生 UI 设计稿或移动端测试。

1. **R0：基线与生命周期。** 完成固定依赖和 native/headless 验证，处理 #12 实际退出与回收缺口。
   记录各平台能力限制；未通过不得标记 R0 完成。
2. **R1：产品契约与高保真设计。** 从已批准原型固定视觉、响应式布局与工作流参考；
   针对空闲、等待、传输、校验、成功、失败、取消和主题/语言完善状态合同。
   仅制作基于参考的有限差异设计，提交审查后才更新视觉基线；同步 Siftivra 与 Rune Components
   共同版本候选。被否定的 PR #15 不纳入阶段通过证据。
3. **R2：五平台最小宿主与权限探针。** macOS 先行；Windows/Linux 真窗口、输入法、文件选择；
   iOS/Android 模拟器、真机权限及生命周期验证按实际环境分别记录。无后端证据不承诺可发布。
4. **R3：UI 无关核心与生命周期迁移。** 会话、命令、事件、状态、错误、恢复端口；
   sendmer 真实公开 API 适配、bounded queue/cancel/join、跨进程文件测试。
5. **R4：Rune 设计系统与工作区。** 复用统一组件版本，真实窗口实现 R1 原型；
   稳定导航、长 ticket、拖放、IME、滚动与无障碍。合成数据只用于明确隔离的视觉验收。
6. **R5：真实桌面纵向闭环。** 双独立进程真实文件/目录传输，校验文件字节/SHA-256、冲突拒绝、
   进度及 terminal event，真实取消、失败重试；native UI 完成实际交互。
7. **R6：三桌面平台功能和恢复。** 旧核心工作流重新映射到新 UI 的行为用例；
   真实持久化偏好、历史、缓存、应用重启、诊断和资源回收；逐平台 CI/原生截图。
8. **R7：iOS 客户端。** 文件授权、系统分享、前后台、取消和可恢复策略；
   模拟器与真机证据分开，按系统约束实现。
9. **R8：Android 客户端。** SAF/URI、系统分享、生命周期和后台约束；
   模拟器与真机证据分开。
10. **R9：新体验。** 附近发现、显式授权、可选短邀请码/二维码；
    预防误收、过期、错误身份及重放。只在 sendmer 能力及真实安全/协议证据充分时实施。
11. **R10：五平台互操作与弱网。** 确定性网络故障、断连与恢复，核验接收内容与业务可完成性；
    版本/平台矩阵明确，连接成功不等于交付完成。
12. **R11：性能与稳定性。** 数量/大小上限、大目录、长任务、资源峰值、UI 响应、worker 退出、
    bounded queues，按固定设备、数据集和采样报告 P50/P95/P99，先建立基线再定预算。
13. **R12：无障碍、国际化和质量打磨。** 双语先行，逐项迁移现有 21 locale；
    真输入法、键盘、读屏、RTL、窄窗口、动态字号与触摸验收。
14. **R13：发行及升级演练。** 真平台构建、签名、安装/卸载、升级、回退与数据迁移；
    Android/iOS 商店或分发渠道另行决定，不自动发布。
15. **R14：正式切换。** 所有适用证据通过后单独评审生产默认入口、CI 迁移与旧依赖退役；
    保留历史、旧安装包、可恢复数据和明确回退路径。不删除未合并分支、不强制推送。

### 0.6 验收与执行准则

- 每个候选固定 source SHA、base、配置、lockfile、toolchain、CI run、运行环境和原始证据。
  纯文档只执行适用文档检查；含测试、代码、配置、依赖或资产改动则完整执行适用门禁。
- UI 证据分三个层级：模型/状态机、headless 树和截图、真实 OS 窗口及用户操作。
  真实系统选择器、权限、IME、窗口关闭和设备互操作只能以相应原生证据验收。
- 以已核验的最新原型为开始参考；R1 经维护者审查确认任何必要视觉差异后，R4 逐图比较同状态、
  同主题、同 locale、同原始尺寸。
  必须保留历史 22 组桌面状态和 12 项行为的覆盖映射；允许已审查设计改变像素，
  不允许通过缩放/遮罩、隐藏功能、伪造传输、删减失败用例取得通过。
- 旧失败 CI 与 Rune 候选不是同一层级证据，但原有适用门禁不可绕过。处理必须先识别当前故障、
  复现并提供修复或明确的独立门禁迁移 PR。runner 取消只证明未执行，不能记为通过。
- 先在独立分支实施，按 exact-head 审查和 CI 合并，合并后复验主线。
  禁止创建平行的旧 UI 维护路线、修改历史 tag 或未经授权发布。用户已有的新项目优先级与版本固定
  要求继续适用；不使用 Codex 云环境作为 Dot 自动维护的替代。

**当前执行位置：R0 尚未全部验收，R1 产品设计已开始。**
下一步先按 `native-transfer-workspace` 真实源文件与桌面/移动预览建立 Rune 实现映射，
继承 #12 的生命周期约束；其他视觉改动先逐项说明。原型中的 AlterSendmer 名称、一次性
ticket、虚构头像、暂停/恢复及进度历史仅为历史演示，不等于真实业务。
正式 UI 使用 RoamSend 名称，复制成功以平台操作返回结果为准，100% 测量不等于已验证，
取消、失败和未授权操作按实际状态表达。R0 原生验收和双产品版本对齐继续推进。


### 0.7 R1 产品状态与原生验收映射（待审查设计，2026-12-26）

本切片只确定 R1 设计及验收覆盖关系，不实现依赖 R0 的生产功能。
固定源码为 [main 7113595c978ca6b14d7588fc995506eceeb27470](https://github.com/bruceblink/roamsend/tree/7113595c978ca6b14d7588fc995506eceeb27470)，
已批准原型树为 `6948e6781113b2362464352446f0ba721c968261`。
原型 `index.html`、`styles.css`、`app.js` 不做任何修改。
原型的静态记录和演示动作不构成真实文件交付证据。

#### 产品组件和状态

- `WorkspaceNav`：继承顶部品牌、左侧导航和独立滚动正文。三个目的地
  为传输工作区、活动记录、传输设置。窗口小于 900 逻辑单位使用顶部横向导航；
  小于 640 逻辑单位使用单列双面板。切换页面时保留活动任务和未提交的票据文本。
- `TransferComposer`：继承发送、接收同时可见的双面板。选择文件或目录的
  按钮由平台选择器返回授权来源；取消选择不改变之前的来源。真实文件数量和大小
  只由已授权文件元数据产生。拖放未通过平台验收前不能宣称可用。
- `TicketPanel`：接收输入、导入、选择目标、确认接收和错误说明。原型只判断
  trim 后至少 8 字符，不是协议校验。生产入口检查实际票据字节边界及 sendmer
  公开解析结果；没有成功验证不得发起接收。复制、保存按钮只在票据真实存在时可用。
- `SessionCard`、`TransferTimeline`：每个可见记录绑定 SessionId、Direction
  和 Generation。原型的 3 个活动任务、速率、头像和暂停按钮仅属演示。
  V1 不承诺多任务调度或暂停/继续；控制按钮按真实能力产生。请求取消后显示正在停止，
  待 worker 实际终态和回收后结算；退出超时单独失败，不能标记已退出。
- `HistoryDetail`：真实终态和持久化摘要；成功、取消、失败、拒绝、过期等
  结果分开显示。清除已完成历史先确认，不删除来源、已接收文件或其他活动任务。
- `SettingsGroup`：保留自动复制票据、可恢复缓存、Relay 等真实偏好；编辑值
  与上次持久化成功的值分开。保存未完成不显示成功，失败保留有效配置并提示。
  独立的主题入口及语言设置保留，不按框架更换视觉方案。

状态来源以实际 `src/app_model.rs` 的 TransferPhase、`src/app_event_order.rs` 的
终态和重试判断以及 `src/app_send_lifecycle.rs` 的分享与回收逻辑为迁移参考，而非复用旧 UI。
新状态表达至少区分以下语义：

- 空闲 → 正在准备 → 发送端真实共享就绪，或接收端连接与元信息确认。
  未得到真实分享句柄不生成票据，不显示等待接收者。
- 传输中：真实完成字节及已知总字节产生比率；未知总量为不确定进度。
  原型固定的速率和演示进度不进入生产应用。
- 传输数据到达 100% → 等待校验、导出和结算；实际业务终态成功并确认导出
  才显示完成。发送方的分享生命周期与接收文件落盘不是同一个状态。
- 取消请求与已经发生的成功存在竞争；继承 `apply_receive_result_after_stop`
  的原子导出结果优先、实际失败不被取消覆盖的语义。迟到事件只能补充对应的安全历史摘要，
  不修改新的 generation 或重复结算。重试仅根据真实可重试条件创建新 generation。

#### 12 项行为覆盖与目标阶段

以下标识逐项来自固定源码 [scripts/test-desktop-native.py](../scripts/test-desktop-native.py)
的 `Acceptance.run` 及 `REQUIRED_SCREENSHOTS`。这是旧行为到 Rune 目标验收的映射，
不是已经通过的测试，也不要求将旧自动化驱动移植到 Rune。

1. `native-startup-and-client-sizes`：R2 真窗口启动、客户区几何；R4 工作区默认、
   最小及宽屏完整可操作；保持原始像素记录。
2. `settings-and-restart-persistence`：R6 真设置保存及重启回读、法语和浅色主题。
3. `file-send-receive-and-error-recovery`：R5 两独立真实进程、来源错误可恢复、
   文件选择权限、真实接收落盘与摘要。
4. `tm1-directory-and-ticket-file-import`：R5 目录和票据导入、真实跨进程数据一致性。
5. `real-progress-cancel-and-retry`：R5 实际进度、明确取消、回收和重试，保留旧结果。
6. `target-conflict-and-terminal-edit`：R5 目标冲突不覆盖、恢复、终态票据编辑和新任务零进度。
7. `new-transfer-reset`：R5 收发双方重置旧任务字段，隔离 generation。
8. `unicode-ticket-byte-boundaries`：R4 长票据、Unicode 输入和字节边界；R5 验证
   真实协议入口拒绝超限，不能用字符数代替字节数。
9. `history-restart-and-confirmed-clear`：R6 真重启、历史保留、清除确认和取消。
10. `diagnostics-and-native-export`：R6 真实导出、敏感字段脱敏、依赖版本与锁文件一致。
11. `actual-update-check-and-recovery`：R13 在受控测试配置内验证实际升级检查、失败恢复
    及旧版本回退；不执行真实发布。
12. `native-graceful-shutdown`：R0 合成探针收尾只证明该探针生命周期；R2 验证真关闭操作；
    R5/R6 验证活动传输取消、实际资源回收、重复关闭及退出超时。

旧 [scripts/capture-native-pages.py](../scripts/capture-native-pages.py) 的 22 组对照覆盖
必须保留：工作区、活动记录、传输设置三个页面 × 浅/深色两个主题 ×
1024 × 720、760 × 560、1440 × 1024 三个逻辑尺寸，共 18 组；
760 × 560 设置保存页脚及 1024 × 720 无效票据错误各两个主题，再加 4 组。
R4 使用 Rune 真窗口按同状态、同主题和实际客户区像素复验，不把旧截图作为 Rune 实测。
移动端另验 390 × 844、窄屏、横屏和字体缩放，不替代桌面矩阵。

#### R0 阻塞与质量检查迁移顺序

事实：[#12 原生作业](https://github.com/bruceblink/roamsend/actions/runs/51873205275)
对实际 checkout `7aac5a94bc0b900a3c5dcf04181643a85348cb69`
的正常退出、程序取消、早期关闭请求通过；早期关闭日志的 window-ready 在 shutdown 后迟到，
不证明实际零物理帧。真实系统关闭按钮不在该托管作业内。
[#17 Rune 作业](https://github.com/bruceblink/roamsend/actions/runs/51934049855)
通过，但其 [旧客户端 CI](https://github.com/bruceblink/roamsend/actions/runs/51934049837)
仍失败：Linux 原生文件选择器确认按钮不可用或禁用，影响文件闭环、诊断导出；
Windows 文件闭环等待真实完成结果超时。不能认定是 Rune 缺陷，也不能以 Rune 合成样例通过
替代这两项真实业务验证。

建议的迁移顺序（未执行）：

1. 当前保留全部旧检查，不修改现有 PR 的验收规则，不因运行持续失败就取消检查。
   #12、#13、#17 的未合并候选及证据继续独立保留。旧发布包冻结，不增加旧 UI 功能。
2. 对旧失败进行有界的根因识别，若只涉及驱动的真实行为校验，单独修复并验证原有断言。
   若涉及旧框架产品行为，不扩展旧产品路线；记录具体缺失的业务语义和替代验收入口。
3. R0 首先补实际系统关闭及回收证据，固定三产品兼容性候选；R1 可先完成产品设计，
   但依赖 R0 的正式实施仍受当前阶段验收限制。不能凭本节直接修改 workflow。
4. 待 Rune 按 R2–R13 的具体阶段补齐相应业务和平台证据，为每个旧用例记录原名称、
   替代测试、提交、真实运行及结果。尚未覆盖的旧用例不标记已替代。
5. 只有已通过完整替代验收的范围才能在独立 PR 中提出规则迁移，经维护者评审后再生效。
   迁移必须保留失败可见性、相同业务语义与真实平台证据；历史发布质量检查保留原始边界。
   不为让 #12/#17 成为绿色而追溯性调整条件，不跳过 Linux/Windows，不以素材或模拟替代真机。
   未达到阶段退出要求前不发布或切换默认生产客户端。



## 后台任务生命周期工程规范

新增及修改后台任务必须遵循 [后台任务生命周期工程规范 V1.0](background-task-lifecycle.md)。该规范不改变当前 P0 或 R0 的阶段状态、既有门禁及生产代码范围。

## Rune R0 隔离实验记录（2026-12-24）

提交 `c31c9e8` 的初始隔离实验只验证 Rune Components Notice、真实 Tokio worker 唤醒和合成结果展示。
后续主线切片增加了合成 TextInput 和 Progress 的组件探针。它们不修改现有 NSH 客户端、已批准原型、生产 manifest 或当前 P0 生产范围，也不连接 sendmer。
PR #9 是设计讨论参考，PR #10 只记录此前的开发来源；本实验不依赖这两个分支，也不引入 PR #9 的其他计划。

独立的 Progress 后续切片用共享组件展示 Unknown、已测 0/100、37/100、100/100 待验证、显式 Verified 和重置为 Unknown。
操作者通过固定按钮推进本地合成状态。该按钮不连接 Tokio worker、传输、网络、ticket 或授权流程。
`ROAMSEND_R0_LOCALE=zh-Hans` 只切换 Progress 的简体中文名称、值、按钮说明和语言标记；默认显示英文。
其他现有 R0 控件仍使用原英文。R0 headless 验证器分别检查两种语言的完整状态序列、可访问性角色、数值、范围和 560 × 360 边界。
headless 结果不能替代双语真实窗口验收；真实窗口记录应链接具体二进制和交互证据。

该实验先在 macOS ARM64、Rust/Cargo 1.99.1 的干净检出中通过 fmt、锁定 metadata/tree、check、4 项测试、
严格 Clippy、build、headless 和 Metal native 检查；恢复到 `main` 后，本地复跑结果和锁、二进制及验收日志哈希
一致。临时 Cargo wrapper 的回归检查确认，stderr 锁等待诊断会保留在日志中，metadata stdout 仍可解析。
此前 Notice 和 TextInput 切片的本地检查已通过。Progress 后续切片通过本地 Cargo 与双语 headless 检查，也通过 macOS 双语真实窗口交互和两个本机 native smoke 运行。
本次未核验托管 workflow 结果。生产客户端接入、其他平台与设备验收也未完成。因此整体 R0 和产品迁移仍未完成。详情见
[R0 实验记录](../experiments/rune-r0/README.md)。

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
2026-12-06 起，第 9 节 P0–P6 是唯一线性开发计划。未完成的 A10/A13 工作按职责归入对应阶段。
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

### A13.1.5 2026-12-03 原型一致性与完整桌面流程复验（历史记录；剩余工作归入 P0）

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

## 2. 产品边界与当前基线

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

## 3. 总体架构与依赖方向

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

## 4. 应用状态与并发模型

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

## 6. 交互与视觉规范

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

## 7. 平台、更新与发布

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
未完成的桌面质量改进归入 P0，恢复与传输证据归入 P1。后台 daemon、跨设备同步、
账号、云端托管和多租户控制面仍须独立产品设计，不进入当前一次性文件传输主线。

## 9. 历史 NSH 线性开发计划（2026-12-06 对齐；不再执行）

本节记录原有 P0 → P6 阶段与门禁的历史范围；现行阶段以第 0 节 R0–R14 为准。
历史执行方式如下，每次只推进一个未完成切片；
每个切片直接在 `main` 开发。上一切片的适用检查、普通代码审查和已明确授权的安全审查通过后，再开始下一切片。
不把历史合并、历史截图、低层测试或原型演示当成最新候选的完整验收。
A10/A13 仅用于历史追踪，不再作为并行队列。保留既有 sendmer 公开 API 和恢复安全语义。

### 9.1 当前基线与执行位置

对齐基线：main `ed1d17cbab51b40ff2bfc601aaf767eb7df69a86`，tree `067a064423c3db9ebee95cac3fcfa3db52c3ff9a`。
[CI 47623440794](https://github.com/bruceblink/roamsend/actions/runs/47623440794) 三平台
source size、fmt、check、strict Clippy、111 项 Rust 测试和原生 build 通过，
但三平台整体 job 均失败。Windows 原生功能 4/12 passed、2 failed、6 blocked，
截图比较 6/22；Linux 原生功能 2/12 passed、4 failed、6 blocked，截图比较 22/22
仍需逐图复核；macOS 客户区尺寸检查失败，完整功能未验收。详见
[桌面验收台账](desktop-acceptance.md) 与 [视觉验收记录](../design-qa.md)。

PR #6 已于 2026-12-04 合并为维护者授权的阶段性集成，不等于完整验收。
2026-12-06 维护者批准当时配色和样式；该原型仅是历史参考，最新方向允许重设计。
当时执行位置：**P0-S1**。下文切片均为待执行计划，不声明已经通过或已发布。

### P0 桌面功能闭环与质量验收

| 切片 | 工作范围 | 退出条件 |
| --- | --- | --- |
| P0-S1 | Windows 剪贴板 UnicodeText 恢复、原生文件/目录选择器确认与截图采集空对象失败定位 | 真实原生操作、旧内容恢复、选择结果和错误路径断言通过；回归测试与当前 head 证据可复核 |
| P0-S2 | Linux 原生选择器、诊断导出、窗口激活、退出与资源清理 | 确认真实 modal 消失、选定路径/报告存在、窗口可交互、正常退出；不关闭 GTK 沙箱或放宽既定时限 |
| P0-S3 | Windows/Linux 完整功能矩阵与原型对比 | 各 12 项原生用例通过；各 22 组同平台、同状态、原始像素截图比较完成并逐图复核 |
| P0-S4 | macOS 客户区几何、原生功能与 Retina 对比 | 真实客户区和显示倍率可测；完整 12 项功能与对应原型状态比较；无固定窗框补偿或缩放 |
| P0-S5 | 真实拖放、键盘与辅助技术、IME、21 locale、最小窗口、高 DPI 与多屏 | 独立记录实际组合输入、候选窗、焦点、路径、字体/显示倍率及异常场景；解决裁切与交互缺陷 |
| P0-S6 | 安装、首次启动、卸载、升级、签名与配置迁移 | Windows x64/ARM64、Linux amd64/ARM64、macOS ARM64 实际适用安装形式和更新/回滚证据；合法签名、失败不替换、数据保留 |
| P0-S7 | 三平台最终回归和稳定桌面基线冻结 | 所有 P0 适用原生功能、视觉、平台及质量门禁在最终候选通过，原始工件和审查绑定实际 head/tree |

保留单一宿主状态机、独立模型/持久化/输入/渲染/测试模块；补齐路径不存在、权限不足、
非 ASCII 路径、网络盘和目标占用等异常；保留长票据字节边界、帮助、诊断隐私、偏好迁移、
历史兼容与退出清理。若切片过程中发现下一切片依赖的既有缺陷，先修复当前切片必要前置，
不要提前实施无关功能。P0 内安装与更新是当前桌面功能验收；P6 不重复基础实现。

### P1 可恢复传输与文件一致性

依赖：P0 退出。按独立切片补齐大文件、海量小文件、目录/TM1、持久恢复缓存和跨进程恢复，
再覆盖断网、网络切换、relay fallback、重试、取消、资源释放与长时间传输的资源消耗。
稳定 manifest、chunk 校验、缺失范围/幂等重传、路径安全、最终摘要与原子导出由 sendmer Core
负责；客户端仅使用已发布的公开 API，不读取其私有缓存布局或另建第二套恢复协议。
`recovery.json`、manifest 摘要、chunk size/count、已验证字节、恢复次数和恢复状态属于已有
客户端展示基础，按真实事件和最终输出验证，补齐恢复状态、剩余字节、速率、连接路径和预计时间。
兼容历史与退出清理，核对实际导出文件大小、每文件及目录摘要、源文件未变和冲突目标保护。
使用 [弱网验收说明](weak-network-acceptance.md) 和 `scripts/weaknet-baseline.sh`，
记录 150 ms RTT、抖动、限速、丢包、短时断网及组合场景下的恢复结果、耗时和最终 SHA-256；
不把旧 sendmer 版本报告或同机 relay-disabled 流程当成最新弱网证据。
需要核心变更时，先由 sendmer 独立完成契约、验证和正式 crate 发布，再适配 RoamSend。

### P2 设备发现与连接管理

依赖：P1 退出。先冻结 Discovery Adapter 字段、权限、威胁边界、过期/拒绝/重复邀请规则和回退，
再实现附近设备列表、接收前确认、网络变化重新发现、IPv4/IPv6 回退、relay 健康及连接路径诊断。
优先评估受控 UDP multicast；不可用时评估同网段 register fallback 与手工地址。设备别名、
类型、系统、端口、协议版本和指纹等发现数据仅为候选信息，不视为可信身份或下载权限。
保留现有手工 ticket 入口。参考 [LocalSend 协议](https://github.com/localsend/protocol/blob/main/README.md)
与 [LocalSend README](https://github.com/localsend/localsend/blob/main/README.md)，不混入其 REST 协议。

### P3 设备身份与安全授权

依赖：P2 退出。先完成威胁模型、身份/密钥生命周期、授权字段及协议边界审查；再评估设备公钥
或证书指纹、首次确认、指纹变化检测、可信设备管理、短 PIN/二维码邀请与 PAKE、票据有效期、
下载次数、撤销和会话范围。密钥派生必须绑定双方身份、会话与协议版本；分享票据与下载会话
分别认证。安全回归覆盖未经认证的发现、路径遍历、文件名渲染、超长消息、压缩炸弹、
临时文件清理和日志隐私；日志排除票据、密钥、绝对路径和文件内容。
参考 [LocalSend 安全记录](https://github.com/localsend/localsend/security) 与
[croc](https://github.com/schollz/croc/blob/main/README.md)，不复制内部传输实现。
核心 ticket/PAKE 等协议能力需要 sendmer 正式发布后再接入，不能仅在 UI 宣称支持。

### P4 文件传输与用户体验增强

依赖：P3 退出。按独立切片推进多文件、混合目录、空目录和目录根策略、跨平台路径显示，
目标冲突策略（覆盖/改名/跳过/逐项确认）、发送前摘要、文件数和总大小、可用磁盘空间、
真实任务管理、短文本与剪贴板发送、QR 展示/扫描和完成摘要。取消/暂停/继续/重试按钮必须
对应实际会话能力；原型演示不代表暂停/继续已实现。已有核心能力不重复实现，不弱化冲突
保护、原子导出或最终校验。

### P5 移动端与生态接入

依赖：P4 退出。依次验证 iOS 原生、Android 原生、NSH 组件复用及各平台权限、分享菜单、
后台传输、二维码、通知、取消和恢复。随后评估 CLI/headless（历史候选名 `alter-sendmer-cli`；
公开名称待进入本阶段确定），复用同一 Transfer Adapter、ticket、manifest 和更新签名契约，
覆盖标准输入输出、退出码、JSON 事件和脚本化冲突策略。Web 接收与异步云端存储暂不进入主线；
若新增，先设计端到端加密、授权范围、有效期、撤销、下载次数、校验和服务端清理。

### P6 正式发布与长期维护

依赖：P5 退出。完善五目标发行矩阵、安装包签名、minisign、Sigstore、SBOM、provenance、
SHA-256、升级回滚与长期稳定性。包名、内部二进制、应用标识及更新清单保持兼容并可核对。
relay 的握手/首帧期限、每源并发、消息大小、配额与回收属于核心或 relay 维护边界，
客户端不重复实现；诊断只记录必要连接摘要、资源计数和不含内容/票据的统计。
不擅自发布版本或修改保护配置。

## 9.5 版本安排与进入条件

历史版本号不变。以下仅为目标版本系列，不承诺发布日期或授权发布；P0–P6 的顺序优先于版本号。
每个独立版本候选只推进一个当前阶段；同一版本系列可包含按顺序验收的多个候选。

| 目标系列 | 顺序 | 进入下一阶段的条件 |
| --- | --- | --- |
| `v0.8.x` | P0 后 P1 | 完整桌面验收后才能推进恢复；弱网、最终摘要和恢复证据通过后进入 P2 |
| `v0.9.x` | P2 | 发现边界、真实局域网和 relay 回退验收通过 |
| `v0.10.x` | P3 | 威胁模型、安全回归和密钥迁移通过审查 |
| `v0.11.x` | P4 | 三平台真实窗口及新增功能通过 |
| `v1.0.x` | P5 后 P6 | 移动端/CLI 适用验收后完成发行稳定性、兼容矩阵、升级回滚与长期传输验证 |

跨阶段功能先冻结接口、状态迁移、错误码、日志字段和回退边界。核心新能力仅在 sendmer
正式版本可从 crates.io 解析后升级依赖。

## 10. 质量门禁与发布顺序

每个独立功能提交前至少执行：

```text
cargo fmt --all -- --check
cargo check --workspace --all-targets --locked
cargo clippy --workspace --all-targets --all-features --locked -- -D warnings
cargo test --workspace --all-features --locked
```

受影响界面必须增加 Windows 默认/最小窗口截图验收；打包变更还需运行 portable 与相应原生
packager rehearsal。版本 tag 只能指向全部门禁通过的提交。

历史主线开发与验收顺序（旧授权；当前独立 PR 及门禁见第 0 节）：

- 每个独立变更直接在 `main` 完成；先通过适用的本地检查和验收，再单独提交并推送。当前授权不要求创建独立分支或 PR。
- 普通 Codex Code Review 和已明确授权的 Codex Security Review 保持原有适用范围。直接在 `main` 开发不取消这些审查，也不扩大审查范围。
- 每次提交后核对 `main` 的提交 SHA、tree 和验证记录。普通开发不主动轮询 GitHub Actions；用户明确要求或发布时再核对 CI 结果。CI 轮询规则不替代阶段规定的本地、原生和产品验收。
- 对涉及 UI 的变更，必须检查真实原生交互、对应原始尺寸截图和视觉差异，不能以静态截图或编译通过代替验收。保留 Windows/Linux 各 12 项原生用例和各 22 组截图的完整覆盖；macOS 与其他平台缺口按 P0 补齐。
- 适用检查、必需审查或验收证据未完成时，不标记该切片通过，也不开始依赖它的下一切片。不得绕过检查、伪造验收、强制推送或未经授权发布版本。
- 对验收和后续进展提供可核验的提交、审查及截图证据。此授权不改变协议、恢复安全或版本发布边界。

跨项目发布顺序固定为：

1. sendmer 完成功能、契约、测试、文档和版本提交。
2. sendmer 发布 crate 与 GitHub Release，并确认 crates.io 可解析。
3. AlterSendmer 使用正式版本号升级，完成适配、contract tests、三平台 CI 和视觉验收。
4. 发布 AlterSendmer；不得使用本地 path 或 Git revision 绕过顺序。

## 11. 文档维护规则

- 本文件第 0 节是 RoamSend Rune 架构、UI 规范和现行开发计划的唯一主线来源；旧章节作为历史参考。
- README 只保留用户能力、安装、开发入口和公开边界；`MIGRATION.md` 只记录旧 Tauri 客户端迁移。 `design-qa.md` 只记录原型与视觉验收证据；`desktop-acceptance.md` 是真实原生功能验收台账；`weak-network-acceptance.md` 是弱网与恢复证据；CHANGELOG 仅记录版本变更。
- 每次 sendmer 或 AlterSendmer 发布后同步更新第 2、8、9 节，并核对 sendmer 依赖版本。
- 不再新增按单个功能拆分的长期设计文档；复杂功能先在本文件中冻结边界，再在代码/PR 中记录
  实施细节，避免形成多个互相漂移的“当前计划”。
