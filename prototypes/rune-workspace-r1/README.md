# RoamSend R1：新工作区设计参考

本目录是 [RoamSend Rune 新主线](../../docs/MAINLINE.md) 的第一个 R1 独立高保真设计候选。
在设计审查前不作为生产视觉基线。它是可直接打开、离线交互的 HTML 参考，用来冻结
界面层级、状态语义、响应式布局与操作顺序，**不是 Web 产品、Rune 实现、真实文件传输或平台权限验收**。
没有网络请求、真实文件选择器、剪贴板调用、写盘、持久化、系统授权或第三方依赖。
所有传输数据和演示动作均为合成数据；请勿输入实际 ticket。

## 查看

打开 [index.html](index.html)。在工作区切换发送与接收；选择示例文件或使用示例票据，
再明确开始分享/接收。标题栏的“下一态”是仅在活动期间提供的**设计演示控制**，
并非正式产品操作。它按等待、已测量传输、等待验证、已验证推进合成状态。
模拟复制/保存只展示反馈，不操作真实剪贴板或文件。活动中停止会进入取消态；
验证与导出结算期间等待结果，不能假装安全取消。到达 100% 不意味着 Verified。

“设置”提供中英文、深浅色/跟随系统，以及独立的预览状态选择器。
其中主题和语言只改变当前页面；真实应用的持久化与安全设置留给 Rune 产品。
也可使用查询参数固定设计截图：

- `?lang=zh-Hans&theme=light&mode=send&state=idle`
- `?lang=en&theme=dark&mode=receive&state=verifying`
- `?lang=zh-Hans&theme=light&mode=receive&state=conflict`
- `?lang=en&theme=dark&view=settings`

原 NSH 原型 [native-transfer-workspace](../native-transfer-workspace/) 及截图均未修改。

## 设计决定

旧 1024 × 720 macOS 原型存在大标题、双操作卡片、侧栏占用和接收按钮拥挤的问题。
新设计采用固定轻量导航、紧凑页标题、单一发送/接收模式以及同一工作区中持续可见的当前任务。
桌面主要操作位于任务面板，手机使用底部导航和单列内容。没有营销长标题、虚构设备、账号头像、
统计仪表盘或未经实现的传输功能。活动页面从实际演示状态派生摘要，空闲时没有虚构历史。

蓝色强调仅是 R1 候选。中性色遵循主线设计的亮/暗表面，主要控件使用独立的高对比度边框，
分组线用于视觉分隔而非控件状态。任务状态同时使用明确文字、图标与语义，不只依靠颜色。
手机触控区域与桌面布局分别适配；所有文本允许换行，不对文件名或 ticket 施加省略号。
真实生产还需根据系统 Dynamic Type、IME、屏幕阅读器、原生选择器和安全区域逐平台校验。

## 业务状态合同

这里的状态是参考 ViewState（不是最终 sendmer 状态枚举）。生产 reducer 由真正的 session、
generation、能力、结构化终态和结果决定，不接受 UI 点击伪造的传输进度。

- **Idle**：没有活动任务。发送进入选择来源，接收进入 ticket 输入与目标验证。
  空 ticket 不允许提交；示例仅接受固定合成 ticket。
- **Prepared**：已选择来源并验证必要输入。只有可用的来源/授权和有效配置才可开始实际任务。
- **Waiting**：等待连接/初始传输，ProgressState::Unknown，不显示虚假百分比。
  发送侧可复制或保存有效共享票据；只有允许时才能停止。
- **Transferring**：ProgressState::Measured。示例使用 92 MiB / 248 MiB，派生 37%；
  速率标注为示例。生产只展示实际测量，保留任务 identity/generation，并处理过载。
- **AwaitingVerification**：已测量 248 MiB / 248 MiB，但完整性和原子导出尚未结算。
  不显示完成，不提供未经契约允许的取消动作。
- **Verified**：只有业务 result 与终态、完整性及安全导出凭证相符才出现。
  开启新的传输或查看活动；UI 本身不授予 Verified。
- **Failed (retryable sample)**：明确错误、可重试条件与保留状态；原始数据未验证。
- **Conflict (non-retryable sample)**：目标已存在，原文件不覆盖，不向原目标重试。
  生产处理冲突需要用户选择新的授权目的地或取消。
- **Cancelled**：取消不等于成功，不显示已验证进度；生产必须另行验证 worker join、
  导出清理和资源实际回收。

发送/接收模式不允许在活动任务中切换；在非活动状态切换会清空本原型的合成输入，
生产需按业务合同独立决定草稿保留策略。导航不改变会话状态；活动记录与当前视图分离。
重试示例只代表可重试失败，不代表所有错误可重试。真实权威证据来自 sendmer，
不能由页面或设计状态选择器生成。

## 与 Rune Components 实际公共契约映射

源码参考：
[rune-components main 76f03286](https://github.com/bruceblink/rune-components/tree/76f03286c2d715700f2954274367765aee7808b2)。
当前参考编译的是该提交的无依赖契约 crate，不把浏览器控件称为 Rune 组件渲染。

- Button：`ButtonState{enabled,busy,toggled}`、`Intent::{Primary,Secondary,Destructive}`；
  生产按钮使用组件 facade，host 同时校验实际 command。
- TextInput：`InputState` 的 Editable / ReadOnly / Disabled 与 validation；
  生产使用 `input_with_config` 或共同固定版本提供的 facade、稳定 key、label、description；
  Rune 拥有编辑与焦点，域状态拥有验证与授权。
- Progress：`Unknown`、`Measured{done,total}`、`Verified`。
  真实契约的 `message()` 区分完整测量和 AwaitingVerification。
- Notice：`NoticeTone` 与 `NoticeAnnouncement` 分离，成功、错误、警告带文本；
  重要终态采用 polite announcement，不持续播报速率和进度。
- Theme：应用拥有 `ThemeSpec`、`SemanticPalette`、`SemanticTheme` 的品牌值，
  Rune Kit 根据环境解析尺寸、对比度、触控与字体。使用候选 CSS 的 canvas、surface、ink、
  secondary、accent-bg / accent-ink、control-border、focus、success、warning、danger 和 subtle
  映射到真实契约；装饰性分隔线不作为组件可操作边框。候选按钮/输入高度 44、圆角 8、字号 14、
  焦点宽度 3、进度条高度 8。两个颜色方案在实际 Rust 1.99.1 的
  SemanticTheme.validate() 上执行，证据链接 [contracts.json](evidence/contracts.json)。

### 双产品统一依赖的下一道门禁

当前 R0 锁为 Rune `080b6271e3f0d3e15b2d7c0a718265217a6a8084`，
Rune Components / contracts `bc7a5291bcbfc8a2a7564adae6aaf68c41b417f2`。
[Siftivra main 的实际 manifest](https://github.com/bruceblink/Siftivra/blob/08224deeff12a51ee028ba9f5d123c44a2afcb7b/apps/desktop/Cargo.toml)
锁定 Rune `32ca207562f0f043d00773373f914f389ac7dc34`、Rust 1.100.1；
该 manifest 未直接声明 Rune Components 依赖。Rune Components main
`76f03286c2d715700f2954274367765aee7808b2` 仍引用旧 Rune SHA，不能声称版本已统一。

共同基线候选采用独立兼容实验，分别以两个已知 Rune SHA 构建真实组件库 API/feature graph；
验证 Button/TextInput/Progress/Notice、语义主题、headless 以及两个真实消费产品的固定 fixture。
仅在同一个 Rune、Rune Kit Core 和 Components SHA 通过双方 clean build、lock、Clippy、
真实平台检查及无重复不兼容类型后，提议两个仓库同步升级。不在本 PR 修改依赖锁文件；
R0 真实生命周期、原生窗口与平台 CI 仍未通过全部门禁。

## 复现与证据

- `python3 -m pip install playwright`（隔离工具环境）；设置 `CHROMIUM_PATH` 为已授权的
  Chromium/headless-shell 可执行文件，或使用已安装的 Playwright Chromium。
- `python3 verify.py` 运行 3 种 viewport、2 种语言、2 种主题、2 种方向、9 种状态
  的组合，验证无横向溢出、状态与进度语义、输入和导航、实际按钮交互及无网络访问；
  捕获原始尺寸 12 张浏览器参考图和 SHA-256。
- `python3 verify_contracts.py /path/to/rune-components --toolchain 1.99.1` 使用指定的
  干净组件库 checkout 校验实际 Rust 契约。两个脚本不修改生产依赖。
- 浏览器证据 [receipt.json](evidence/receipt.json) 包含实际版本、源码和截图哈希。
  本机 Playwright CDN 下载返回 403；采用 npm 上独立公开的
  `@sparticuz/chromium@158.0.1` 包并仅解压可执行文件到临时目录。
  输出浏览器版本 Chromium 158.0.8127.0。没有改变产品构建配置或系统安装。
- 此证据为真实浏览器截图，不是 Rune headless 或 native 平台截图，也不声明
  screen reader、操作系统文件选择器、网络传输、真实剪贴板或系统权限通过。
  原生验证和新的视觉批准仍待 R0、R1/R4 后续工作完成。

## 关键截图

- [桌面发送空闲 · 中文浅色](evidence/desktop-send-idle-zh-light.png)
- [桌面等待共享 · 英文浅色](evidence/desktop-send-waiting-en-light.png)
- [桌面传输中 · 中文深色](evidence/desktop-send-transferring-zh-dark.png)
- [桌面接收等待验证 · 英文深色](evidence/desktop-receive-verifying-en-dark.png)
- [桌面已验证](evidence/desktop-receive-verified-zh-light.png)
- [移动接收 · 中文浅色](evidence/mobile-receive-idle-zh-light.png)
- [移动传输中 · 中文深色](evidence/mobile-send-transferring-zh-dark.png)
- [活动记录](evidence/desktop-activity-zh-light.png) · [设置](evidence/desktop-settings-en-dark.png)

## Web 参考实现检查

参考 modern-web-guidance 的 responsive-design（容器查询和动态 viewport 单位）、
accessibility（原生按钮、标签、焦点轮廓、进度与 live region）及 dark-mode-toggle
（设置页三态、系统主题默认）。这里只应用于离线设计参考；不会增加 Web 生产依赖。
