# 桌面功能验收记录

## 1. 记录用途与当前结论

**当前归档结论：`pending`。本文尚未声明本轮桌面功能全部通过。**

本文是现有桌面功能的验收台账，不是新的开发计划。[MAINLINE.md](MAINLINE.md) 仍是唯一主线设计与开发计划。视觉细节、原型截图和差异处理记录在 [design-qa.md](../design-qa.md)。本表把功能、测试入口和运行证据对应起来，供执行后逐项回填。

本轮范围包括发送、接收、票据、停止与重试、配置、缓存、历史、诊断、系统集成、桌面外观、安装和更新。附近设备发现、PAKE、浏览器接收及移动端属于主线后续范围，不列为本轮缺陷。原型中的暂停/继续演示也不构成 sendmer 当前公开接口已经提供该能力的证据。

### 候选与环境

| 字段 | 本轮记录 |
| --- | --- |
| 关联 PR | [PR #4](https://github.com/bruceblink/alter-sendmer/pull/4) |
| PR 初始提交 | `1e3697586c6bba2af21ed99f1f270eace0ad0465`；仅用于识别本轮起点 |
| 最终验收提交 | `pending`：填写实际执行的完整 SHA；后续补丁不得沿用初始提交的结论 |
| 源码树与未提交改动 | `pending`：记录 tree SHA、`source_changes`，必要时保存补丁及 SHA-256 |
| 二进制与依赖 | `pending`：各平台二进制 SHA-256、`Cargo.lock` SHA-256、Rust 版本、编译目标、features |
| 操作系统与显示环境 | `pending`：OS/runner 版本、架构、GPU/软件渲染器、窗口系统、像素倍率、字体倍率、可用字体 |
| 测试配置 | 独立 sender/receiver profile；实际 locale、theme、relay 与缓存设置由报告回填 |
| 执行时间与复核人 | `pending`：机器时间保留 UTC；人工记录注明时区 |
| CI run / attempt / job | `pending`：各平台分别填写链接，保留失败和重跑记录 |

初始提交、工作树补丁、最终提交是不同证据对象。历史 PR #3 的截图、83 项测试及旧弱网报告只作历史参照，不能直接填入本候选的通过栏。

### 2026-12-05 本地 macOS 验证

本轮使用 macOS 27.2.1（26B131）、Apple Silicon 和 Rust stable 1.100.1。测试应用使用独立配置目录。窗口启动参数为发送端 1024×720、接收端 760×560。这两个数值是逻辑尺寸，客户区像素仍待实测。

| 源码版本 | 已验证的场景 | 结果 |
| --- | --- | --- |
| `c7534f9` | 用真实窗口打开自动复制、保存设置、退出并重新启动 | 界面显示保存成功，配置文件中的 `auto_copy_ticket` 为 `true`，重启后开关仍为开启。回归测试确认保存时替换整个设置文件，并检查替换失败后的临时文件清理。 |
| `0b558cf` | 英文深色窗口的工作区、活动记录与设置导航 | 原先被省略的工作区和设置标签完整换行。三页可切换。 |
| `154096e` | 两个真实窗口通过系统文件选择器选择源文件、保存和导入票据，并在关闭 Relay 的条件下同机传输 | 源文件与接收文件各 524,288 字节，SHA-256 均为 `09e4f8bd5277ff8e9f7cbc0b4ed15ba068b75abd976b56cfe54cddefb2c13a5d`。两端均保存 `completed` 历史记录，记录的大小与文件一致。临时票据已清理。 |
| `e04e5de` | 真实窗口的工作区无障碍分组和活动页导航 | macOS 无障碍树可定位 `app-shell`，其内部控件仍可单独访问。Rust 格式、源文件大小、全目标检查、严格 Clippy、105 项测试及调试构建通过。 |

历史大小修复前，同机传输的输出为 262,144 字节，接收历史记录为 262,239 字节。修复后，完成记录使用导出的文件大小。`154096e` 对应本地二进制 SHA-256 为 `e8934af1579cf5b7a7ec1fd2e8c0b9605c9c3c114696b8a8b4d57c1c1c8f6f8a`。`e04e5de` 对应二进制 SHA-256 为 `47b831c6c7cdb2177aa7a4294759c0f2f16b59dd34e9e354ecfff49ea50589e9`。调试构建仍出现基线已有的 macOS `__eh_frame` 链接警告。

首次命令行探针在等待可见窗口时超时。后续复验发现，macOS 可能先公布窗框，再公布工作区的无障碍节点。探针现在在同一启动时限内重新读取工作区和同进程的窗口边界。使用同一二进制复验时，两个新实例的客户区分别实测为 1024×720 和 760×560 macOS 逻辑点，两个实例均正常退出。部分启动仍会在出现可见窗口前超时。

同一二进制的设置页生成了包含 `sendmer=0.13.0` 的诊断摘要。通过 macOS 系统选择器选定临时目录后，程序写入 420 字节的报告。报告内容与此前读取的界面摘要一致，SHA-256 为 `8e1eb9f217b074b32206309e2812205c94f7940fb5c10aeff05ef37f4ff61285`。选择目录后，操作工具回读窗口超时，保存成功提示尚待复验。

### 2026-12-06 本地 macOS 截图

基于 `7ff4d64` 和本轮桌面改动构建 macOS ARM64 调试版。使用独立配置启动两个真实窗口，
均为简体中文和深色主题。系统窗口标题和工作区标题均为 `RoamSend`。采集脚本用无障碍树中的
`app-shell` 边界和同进程窗口边界定位客户区，按 2× 显示倍率裁剪，两个实例均正常退出。

| 客户区逻辑尺寸 | 截图像素 | 截图 |
| --- | --- | --- |
| 1024 × 720 | 2048 × 1440 | [README 工作区截图](../assets/screenshots/workspace-macos-dark.png) |
| 760 × 560 | 1520 × 1120 | 本地采集报告和客户区 PNG |

原型逐像素比较、macOS 十二项完整流程、安装包和应用内更新仍待验收。

### 2026-12-06 主线 CI 基线核对（历史证据，不是最终候选）

[CI 47623440794](https://github.com/bruceblink/roamsend/actions/runs/47623440794) 对应 main
`ed1d17cbab51b40ff2bfc601aaf767eb7df69a86`，tree `067a064423c3db9ebee95cac3fcfa3db52c3ff9a`。Windows、Linux、macOS 均通过 Rust
source size、fmt、check、strict Clippy、111 项 Rust 测试和 native build，但三个 job 均失败。
核对原始验收 ZIP 的 SHA-256 与 GitHub artifact metadata 一致，并读取其中原始功能、
截图及比较报告，报告 source SHA 与该 main 一致。

- [Windows job](https://github.com/bruceblink/roamsend/actions/runs/47623440794/job/145999462045)：
  [native-ui-Windows](https://github.com/bruceblink/roamsend/actions/runs/47623440794/artifacts/15977291536)，
  4/12 passed、2 failed、6 blocked；UnicodeText 恢复、诊断选择器确认失败；
  空对象异常导致截图采集和比较仅完成 6/22。
- [Linux job](https://github.com/bruceblink/roamsend/actions/runs/47623440794/job/145999462324)：
  [native-ui-Linux](https://github.com/bruceblink/roamsend/actions/runs/47623440794/artifacts/15977007113)，
  2/12 passed、4 failed、6 blocked；真实 chooser 未关闭、诊断确认按钮不可用，
  后续窗口激活与退出超时；22/22 比较完成，但仍需逐图复核。
- [macOS job](https://github.com/bruceblink/roamsend/actions/runs/47623440794/job/145999462298)：
  [native-ui-macOS](https://github.com/bruceblink/roamsend/actions/runs/47623440794/artifacts/15976836718)，
  原生窗口客户区未达到请求尺寸，完整 12 项功能和原型矩阵未执行；独立 AX/显示探针成功
  不代表功能或截图通过。

三个 ZIP 的实测 SHA-256 分别为：

- Windows: `cbbafe5a5d81d7cc2481eed57ffdd1913be066d616671f600586f45a2f901bd5`
- Linux: `6f764a3d3547095a80b80f2d37dbb714e4f23532aa9fbc957db92c2dcd7aaa17`
- macOS: `9114b29e936e8bb329ac217e1e017fa75db062b3dea2649b69f33b73e900ccae`

后续执行顺序和门禁仅由 [MAINLINE.md 第 9 节](MAINLINE.md#9-唯一线性开发计划2026-12-06-对齐)
确定。当前 P0-S1；本台账仅记录已执行证据，最终候选结论仍为 pending。

### 状态含义

| 状态 | 使用条件 |
| --- | --- |
| `pending` | 当前台账尚未归档该候选的执行结论；可能仍排队、运行中，或等待核对原始报告 |
| `not_executed` | 本候选尚未实际执行该项；当前脚本没有覆盖时也使用此状态，并注明缺口 |
| `passed` | 对应平台、候选和场景实际执行，断言通过，原始证据已核对 |
| `failed` | 实际执行出现失败断言、错误退出、缺失必要证据或不可接受的结果 |
| `blocked` | 前置条件未满足，场景未能执行；写明具体前置失败或环境限制 |

源码中存在测试、静态审查无发现、成功编译、截图非空白和 CI job 绿色，分别只证明其明确范围。取消、超时、中断和缺失报告不能填写 `passed`。本骨架中的 `pending` 是待回填标记，不是对远端 CI 最新状态的推断。

## 2. 宿主、组件与适配器证据索引

下表列出现有测试入口。**本候选的执行状态均为 `pending`，应从第 5 节对应平台的 Tests 日志回填。** 测试数量以完整日志为准，不固定沿用历史数量。

| 编号 | 现有入口与关键测试 | 可证明的范围；不能替代的范围 |
| --- | --- | --- |
| U01 | [nsh_ui_tests.rs](../src/nsh_ui_tests.rs)：`real_component_mount_requests_state_and_delivers_host_actions`、`busy_controls_block_new_work_but_stop_targets_the_active_role`、`structured_transfer_result_and_history_replace_idle_and_stale_progress` | 真实 NSH engine 组件挂载、命令、忙碌守卫、角色与结构化状态；不证明 OS 控件、原生像素或真实传输 |
| U02 | [nsh_ui_helpers.rs](../src/nsh_ui_helpers.rs)、[nsh_bridge.rs](../src/nsh_bridge.rs)、[nsh_ui_tests.rs](../src/nsh_ui_tests.rs)：输入请求确认、旧快照不覆盖新编辑、拒绝输入恢复、发送票据与接收输入分离 | 桥接和草稿状态；不证明 IME、系统剪贴板或平台编辑控件的完整行为 |
| U03 | [app_nsh_tests.rs](../src/app_nsh_tests.rs)、[app_event_order.rs](../src/app_event_order.rs)：`either_active_role_and_pending_cleanup_lock_resource_changes`、`editing_a_finished_receive_clears_the_next_attempts_visible_progress`、`a_new_attempt_clears_stale_progress_before_preflight_can_fail`、`receive_result_before_queued_events_keeps_the_settled_phase`、`sender_ready_before_started_keeps_the_ready_control_state` | 资源守卫、进度重置与乱序事件终态屏障；不证明真实准备中退出及 OS 资源释放 |
| U04 | [app_tests.rs](../src/app_tests.rs)、[app_ticket_file.rs](../src/app_ticket_file.rs)：字节上限、非 BMP UTF-16 范围、`import_limit_counts_utf8_bytes_instead_of_characters`、BOM/UTF-8/空文件/超限/非普通文件拒绝 | 输入与文件读取规则；不证明原生文件选择器、异步导入期间的真实编辑交错 |
| U05 | [app_nsh_preferences.rs](../src/app_nsh_preferences.rs)、[app_persistence.rs](../src/app_persistence.rs)、[app_profile.rs](../src/app_profile.rs)、[startup_options.rs](../src/startup_options.rs) | 枚举校验、旧配置兼容、auto-copy 默认关闭和持久化、显式保存错误、profile 隔离、窗口尺寸边界；不证明平台控件和运行中的内核限额效果 |
| U06 | [app_tests.rs](../src/app_tests.rs)、[app_nsh_tests.rs](../src/app_nsh_tests.rs)：历史脱敏/迁移、UTC 时间、取消不宣称成功、诊断安全字段和不覆盖导出 | 数据与显示投影规则；不证明文件管理器或真实导出对话框 |
| U07 | [transfer_tests.rs](../src/transfer_tests.rs)：`adapter_transfers_a_file_and_forwards_transfer_events`、`adapter_transfers_manifest_directory_with_empty_child`、`adapter_forwards_pre_cancelled_receive_and_cleans_staging`、三个配置映射测试 | 独立进程中的真实 adapter/core 传输、事件、预取消与选项映射；不经过原生桌面操作，不证明中途取消后跨进程缓存复用 |
| U08 | [updater_tests.rs](../src/updater_tests.rs)：当前/旧版/空响应、平台选择、坏 manifest、检查超时后重试、下载超时、篡改 payload/签名拒绝 | 测试专用 loopback 服务与公钥；验签拒绝必须是 `Minisign` 错误。检查阶段网络断开不能算验签通过。合法测试 payload 只下载验签，不安装当前程序 |
| U09 | [locale.rs](../src/locale.rs)、[nsh_ui_tests.rs](../src/nsh_ui_tests.rs)：21 locale 文案与最小宽度组件布局 | catalog 和近似文字引擎布局；不证明 21 种语言的系统输入、真实字体、RTL、搜索和原生重启路径 |

## 3. 原生功能脚本的十二个用例

入口：[test-desktop-native.py](../scripts/test-desktop-native.py)。Windows 使用 UI Automation，Linux 使用 AT-SPI。脚本启动两个独立 GUI 进程，通过系统选择器和真实剪贴板操作，不向宿主注入传输状态。Linux 包装器把结果放在指定目录的 `results/` 下。

| 编号 / report case 名称 | 脚本实际断言 | Windows | Linux | macOS |
| --- | --- | --- | --- | --- |
| N01 `native-startup-and-client-sizes` | 两个独立进程；1024×720、760×560 实测客户区及截图 | `pending` | `pending` | `not_executed` |
| N02 `settings-and-restart-persistence` | 原生修改开关/枚举/上传值并保存；英语→法语、深色→浅色；配置落盘及同 profile 重启恢复部分关键控件 | `pending` | `pending` | `not_executed` |
| N03 `file-send-receive-and-error-recovery` | 文件选择器；真实缺失源错误后恢复并重新选择；auto-copy 开启、手动复制、保存票据、接收目录选择、粘贴、真实单文件传输及 SHA-256 | `pending` | `pending` | `not_executed` |
| N04 `tm1-directory-and-ticket-file-import` | 关闭 auto-copy 后剪贴板保持；真实目录和票据文件选择器；TM1 接收；文件全集、空文件、空子目录、各文件大小/SHA-256 和时间戳 | `pending` | `pending` | `not_executed` |
| N05 `real-progress-cancel-and-retry` | 观测 0%～100% 之间的真实进度后停止；停止收尾后不存在成功导出；显示 stopped 并启用 Try again；同进程重试后 SHA-256 | `pending` | `pending` | `not_executed` |
| N06 `history-restart-and-confirmed-clear` | 真实完成/取消记录、无完整 ticket/测试绝对路径；重启后记录可见；取消清理不删除；确认后持久历史和 UI 均为空 | `pending` | `pending` | `not_executed` |
| N07 `diagnostics-and-native-export` | 显示真实 sendmer 版本诊断；原生目录选择；导出内容与界面一致、SHA-256、无完整 ticket/测试绝对路径 | `pending` | `pending` | `not_executed` |
| N08 `actual-update-check-and-recovery` | 真实生产更新入口；观测本次请求及终态；遇到错误时再次检查并记录按钮恢复 | `pending` | `pending` | `not_executed` |
| N09 `native-graceful-shutdown` | 原生关闭窗口，进程按时正常退出；finally 清理结果也必须合格 | `pending` | `pending` | `not_executed` |
| N10 `target-conflict-and-terminal-edit` | 同名目标旧文件 SHA 不变；唯一新增 target_conflict 失败记录；原生换目录成功；从实际完成态改无效票据；关闭发送端后用有效旧票据发起真实连接并观测 0%，再以新票据完成 | `pending` | `pending` | `not_executed` |
| N11 `new-transfer-reset` | 两个进程通过 New Transfer 清除源、票据、旧结果和旧进度；整个滚动区负断言；空票据与禁用接收动作 | `pending` | `pending` | `not_executed` |
| N12 `unicode-ticket-byte-boundaries` | 含非 BMP 字符的 16,384 / 16,385 UTF-8 字节输入；原生编辑和明确粘贴分别验证；拒绝后完整保留旧值 | `pending` | `pending` | `not_executed` |

macOS 当前只有单独窗口截图脚本，没有上述十二项功能 runner。不得把 macOS 的编译或窗口出现填成十二项通过。

以下断言边界必须跟随报告保留：

- N03 的缺失源错误由核心判为不可重试输入错误。该用例验证“恢复源并重新选择”，真正的 Try again 来自 N05。
- N05 是同一接收进程内重试。最终文件正确不单独证明缓存被复用，也不证明接收进程退出后的恢复。
- N02 的配置文件正确不证明共享上传限速、接收方上限、会话寿命和 TTL 的实际运行效果。
- N08 必须分别记录 `up_to_date`、`available` 或 `error`。请求失败后控件恢复可以证明错误处理路径，但不能称为成功联网检查。`checking_disabled_observed=false` 必须原样保留。
- Linux 锁定的 [AccessKit AT-SPI 0.19.1](https://github.com/AccessKit/accesskit/blob/accesskit_atspi_common-v0.19.1/platforms/atspi-common/src/node.rs) 会给部分已禁用按钮保留 `Enabled` 位。验收报告同时保留 `raw_enabled`、真实 `action_count` 和可操作性判定，不宣称 OS 状态位已修复。N08 的前后状态都要求真实 Action 可用；若观测到稳定的 Checking，则检查当时按钮不可操作，并保留 Action 数量。没有采样到瞬态时记录 `not_observed`。当前正式依赖约束没有包含修复的兼容补丁版本，本轮不替换依赖来源或跨级迁移渲染器。
- fixture 的 expected inventory 在传输前冻结。验收比较完整输出与该清单，并核对源未变化、没有源/目标别名。实际 SHA 结果需要随报告保留，不能只写“文件相同”。
- N10～N12 在 N05 后、N06 前执行，具体顺序以 runner 的 `planned_cases` 为准。
- Linux 当前锁定依赖没有给输入框提供 AT-SPI TextRun。非空内容通过真实聚焦、全选、复制读取，并恢复原剪贴板。空输入不能由剪贴板未变化推定。Linux 的 N11/N12 使用独立的可逆键盘探针：先检查旧状态确已清除，再在末尾粘贴唯一标记、复制并确认应用取得剪贴板所有权、推导原始内容、Undo 并恢复剪贴板。该探针会触发真实编辑事件，报告必须注明；不能把它当作只读接口或输入法验收。Windows 通过 UI Automation ValuePattern/TextPattern 只读检查空值。该检查不执行编辑、Undo 或剪贴板复制恢复。对应字段为 `null`，未执行操作列入 `not_exercised`。
- 只有十二项完整执行、没有 `blocked/failed`、无异常中断、进程退出与清理合格，runner 总体才可为 `passed`。该结果仍不覆盖第 4 节明确列出的未执行项。

## 4. 现有桌面功能覆盖矩阵

“可用入口”说明证据应从哪里取得，不表示已经执行。原生功能与视觉状态按平台分别回填；只完成较低层测试时，不能把整行改成 `passed`。

| 功能 / 场景 | 当前可用入口 | 本候选状态与仍需记录的边界 |
| --- | --- | --- |
| 启动、三页面导航、两种必需窗口尺寸 | U01、U09、N01、V01～V04 | `pending`；实际客户区与可见控件分别检查 |
| 文件、文件夹、保存目录系统选择器 | N03、N04、N07 | Windows/Linux `pending`；macOS `not_executed`；对话框取消路径另行记录 |
| 文件和文件夹真实拖放 | 宿主已有 drop 入口；当前 runner 未触发 OS 拖放 | `not_executed`；包括传输中拖放被拒绝 |
| 票据键入、复制、粘贴、保存与导入 | U02、U04、N03、N04、V01 | `pending`；正常导入不自动接收；导入期间新编辑/新会话优先的原生交错场景 `not_executed` |
| 16,384 / 16,385 UTF-8 字节边界 | U04、V01 的 ASCII 原生边界、N12 | `pending`；N12 含非 BMP 字符，并分别验证原生编辑和明确粘贴动作 |
| auto-copy 开关、默认不覆盖剪贴板、显式保存 | U05、N02、N03、N04 | `pending`；真实系统剪贴板与重启值分别留证 |
| 单文件真实发送/接收及 Unicode 文件名 | U07、N03 | `pending`；需要完整大小和 SHA-256 |
| TM1 目录、嵌套文件、空文件/空子目录与时间戳 | U07、N04 | `pending`；N04 的非空根目录不能代表“根目录完全为空” |
| legacy Collection V0 目录及完全空的源目录 | 当前十二项没有独立原生场景 | `not_executed`；分别记录核心支持结果和 UI 错误/完成语义 |
| 活动角色、文件计数、进度上限与完成摘要 | U01、U03、U06、N03～N05 | `pending`；文件计数有宿主投影测试，原生计数正确性需单独核对 |
| 迟到 Started/Progress/Completed 不回退终态 | U03 | 单测执行 `pending`；确定性队列测试不等同于所有真实调度路径 |
| 接收完成/失败后改票据或保存路径；新尝试进度归零 | U03、U04、N10 | `pending`；N10 必须在真实新连接活动卡上观测 0%，不能由 Failed/Idle 不渲染卡片推定 |
| 同名目标冲突与原文件保护 | N10 | `pending`；冻结原文件 SHA，检查唯一新增 target_conflict 失败记录，再通过原生选择器换目录并验证成功输出 |
| 接收非零进度停止、清理与 Try again | U03、U07、N05 | `pending`；预取消 adapter 测试不能代替中途取消 |
| 发送 Sharing 阶段停止；忙碌动作不可启动新任务 | U01、U03、N03～N05 | `pending`；准备阶段停止/关闭窗口、清理期间重复启动的原生路径 `not_executed` |
| New transfer 清除输入/结果并开始下一项 | U02、N04、N05、N11 | `pending`；N11 对两个真实进程检查输入、源、结果和进度清除；Linux 空输入检查机制和短期观测边界随报告保留 |
| 持久接收缓存：取消后退出，重启同 profile 并复用 | U05/U07 仅覆盖路径与选项映射；N05 不重启接收进程 | `not_executed`；需核心公开证据证明复用和成功导出后的条目清理，不能修改私有缓存 schema 制造状态 |
| cache 开关、TTL、prune 空缓存/在途禁用及统计语义 | U03、U05、U07；N02 配置落盘 | 配置层 `pending`；原生 prune 与 expired/active/unknown/retained 的实际行为 `not_executed` |
| relay、重试、分块、上传限速、接收方上限、会话寿命 | U05、U07、N02 | 输入与映射 `pending`；真实限额/过期/共享速率效果及 relay fallback `not_executed` |
| 历史结果、UTC 日期、详情、重启、确认清理与隐私 | U06、N06 | `pending`；详情选择和不同结果状态色需原生截图复核 |
| 诊断显示、导出、不覆盖已有文件与权限错误 | U06、N07 | 正常原生导出 `pending`；IO 错误有单测入口，真实拒绝权限/重名导出 `not_executed` |
| 打开共享目录、打开接收目录、赞助链接 | 已有宿主动作；runner 未验证外部目标 | `not_executed`；记录 OS 文件管理器/浏览器实际打开的路径或 URL |
| 深色/浅色及重启恢复 | U05、N02、V04 | `pending`；不得由主题参数存在推断像素正确 |
| System 随真实 OS 明暗变化；顶栏快捷切换 | 当前 runner 未切换系统外观 | `not_executed`；OS 切换与应用切换分别留证 |
| 21 locale、搜索浮层、长译文、RTL 与重启 | U09；N02 只操作英语/法语；V01/V04 捕获指定语言 | 低层和已设场景 `pending`；全部语言的原生选择/搜索/长译文与 RTL `not_executed` |
| Tab/Shift+Tab、焦点、键盘选择与编辑 | V01；U02 仅覆盖草稿和输入事件 | Windows 指定路径 `pending`；Linux/macOS 完整键盘路径 `not_executed` |
| IME 组合、候选窗、组合中快照回写、非 BMP 编辑 | U04 仅覆盖字符串范围；当前 runner 不操作 IME | `not_executed`；记录输入法、组合开始/提交/取消和光标位置 |
| 高 DPI、系统字体缩放、多屏迁移、连续缩放 | 当前主要截图为固定倍率；U09 是近似布局 | `not_executed`；窗口逻辑尺寸、客户区像素、倍率和屏幕切换分别记录 |
| 更新检查、异常 manifest、超时与可重试状态 | U08、N08 | `pending`；loopback 测试与真实生产检查分别填写结论 |
| 篡改包/签名不安装且原程序不变 | U08 测试专用 key、payload 与临时 sentinel | 低层执行 `pending`；已安装应用的真实失败不替换路径 `not_executed` |
| 合法签名包下载、安装、重启、版本与数据保留 | 当前 runner 不安装更新 | `not_executed`；合法 payload 验签成功不等于安装成功 |
| 安装、首次启动、升级、卸载及各发布架构 | [release.yml](../.github/workflows/release.yml)、打包脚本仅提供构建入口 | `not_executed`；NSIS/ZIP、AppImage/DEB、macOS DMG/App 与签名、Gatekeeper/公证结果分开记录 |
| 跨机器、NAT/relay、断网、延迟、抖动、丢包与恢复 | [弱网验收说明](weak-network-acceptance.md) | `not_executed`；同机 relay-disabled 流程不覆盖此项；旧 sendmer 0.11 报告不转移到本候选 |
| 退出、进程清理、临时文件与剪贴板恢复 | U03、N09、所有 runner 的清理报告 | 空闲退出 `pending`；Preparing/接收在途退出和异常 OS 终止场景 `not_executed` |

未执行项是验收边界，不自动等于已发现的产品缺陷。发现确定缺陷时，在第 8 节记录具体路径、影响与复现证据。

## 5. 三平台 CI 与原始证据

流程定义：[ci.yml](../.github/workflows/ci.yml)。当前矩阵为 `windows-latest`、`ubuntu-24.04`、`macos-26`。实际 runner 架构必须从日志填写，不能把一个 runner 的通过扩展到该 OS 的所有发布架构。

| 平台 | Source size / fmt / check / strict Clippy / all-features tests / build | 基础原生窗口 | 十二项原生功能 | 原型页面捕获 | run / attempt / job / 证据 |
| --- | --- | --- | --- | --- | --- |
| Windows | `pending`，逐 gate 回填 | V01 `pending` | N01～N12 `pending` | V04 `pending` | `pending`；artifact `native-ui-Windows` |
| Linux | `pending`，逐 gate 回填 | V02 `pending` | N01～N12 `pending` | V04 `pending` | `pending`；artifact `native-ui-Linux` |
| macOS | `pending`，逐 gate 回填 | V03 `pending` | `not_executed` | `not_executed` | `pending`；artifact `native-ui-macOS` |

每次重跑保留原失败链接，并写明修复提交。只重跑一个 job 时，该 job 的结论必须绑定其实际 source SHA；其他平台的旧结论不能自动升级到新 SHA。上游 steps 失败导致未执行的 build/capture 应写 `blocked`，不能写通过。

### 已执行轮次（保留失败证据）

| 候选 / CI run | 已核对的结果 | 尚未通过的具体检查 |
| --- | --- | --- |
| `1e3697586c6bba2af21ed99f1f270eace0ad0465` / [46982154421](https://github.com/bruceblink/alter-sendmer/actions/runs/46982154421) | 三平台 size、fmt、check 和 strict Clippy 通过 | 760 px 长译文导航越界；Windows 更新签名测试的 HTTP fixture 提前断连。后续原生步骤因测试失败未执行 |
| `11aebd9dbf5bd0889dcd6559fe7a5510410a50fa` / [46984351355](https://github.com/bruceblink/alter-sendmer/actions/runs/46984351355) | 三平台 size、fmt、check、strict Clippy、102 项测试和真实程序 build 均通过；Windows/Linux 基础原生截图通过 | Linux 设置状态及主题选项读取失败，诊断内容断言失败，完整流程被阻塞，18 页对照捕获未完成；Windows 完整流程与对照捕获在实际屏幕范围检查处失败；macOS 截图 helper 编译失败 |
| `ce1ffd15fb0a3b2415fd073561f121cc2610e85a` / [46990023104](https://github.com/bruceblink/alter-sendmer/actions/runs/46990023104) | 格式检查定位到圆形状态指示器的一行排版 | fmt 失败；后续检查未执行。`9339ee2` 只修正该 rustfmt 排版 |
| `9339ee2c3dd9025f8ef97b454d87abb0ba27833a` / [46990482557](https://github.com/bruceblink/alter-sendmer/actions/runs/46990482557) | 三平台 size、fmt、check、strict Clippy、102 项测试和 build 通过；Windows/Linux 各生成 18 张真实页面图；Linux 完成同平台 18 对无缩放比较 | 两平台 N02 在不可见 Français 选项处失败，依赖用例 blocked；N07 原生选择器识别失败；Linux N08 的 AT-SPI Enabled 位断言失败；Windows N09 关闭超时。Windows 基准原文 hash 因 CRLF 检出失败；macOS helper 首次 inspect 返回 SIGTRAP，未生成截图 |
| `021e28462c2cc371bad5c93aa9f5bdb56bfd5ba7` / [46993671378](https://github.com/bruceblink/alter-sendmer/actions/runs/46993671378) | fmt 定位到新增组件测试辅助函数 `find_id` 的方法链排版 | 格式门禁失败；原生交互、字体元数据和修正后截图未执行，不能沿用上一轮结论 |
| `d1eb9f172209de473b7e793ce14a147ed9c34376` / [46994416197](https://github.com/bruceblink/alter-sendmer/actions/runs/46994416197) | 三平台 103 项测试和代码质量门禁通过；Windows 完成基础窗口、18 页客户区截图及同平台原型比较；Linux 基础两尺寸客户区截图通过；macOS 两种窗口均取得稳定截图并正常退出 | Windows N02 的缓存保留下拉框贴近视口底部，目标选项不可见；N07 未识别主窗口下的原生目录对话框；依赖用例 blocked。Linux 首次可访问性查询阻塞，功能步骤达到既定 840 秒上限，18 页步骤也达到其 5 分钟上限；未形成用例结果或完整页面索引。macOS 尚无客户区像素验证或完整功能结果 |

第二轮 CI 实际 checkout 为 PR merge commit `0b9c1b580b96ae26d780ceb34a2a5291f82b5bf9`。
GitHub Git 数据确认该提交与候选 `11aebd9` 的 tree 均为
`74fccd76e7fa3d7d2f09c01c520e17c5923289e4`。原始报告保留 merge commit，不改写为候选 SHA。
Linux 实际二进制 SHA-256 为 `669de8f4bfe83f1600ac830c3c21be74d0e36f7d125849771e124f2b41fbd35e`。
该轮 Linux N01、N08、N09 通过；N08 结果为 `up_to_date`，但
`checking_disabled_observed=false`。其他原生用例不能由此推定通过。

`9339ee2` 一轮实际 checkout 为 `eb3439e1c8b38effcd8f2674b0bee77d075ac83b`。
GitHub Git 数据确认其 tree 与候选同为 `0f3953e8f826e2eea7c39016c9aa020eb118c793`。
Linux 功能与 18 页截图使用同一个已剥离调试段的二进制，SHA-256 为
`ce57204f47d78c50caf5ac0c85d57275a393f26b2b25a2f32a8b63e159683386`；Windows 对应 SHA-256 为
`89ee0ad560419aebab4af589e3f26989a5280972f6bf5993bdabd87937b9ebfd`。
Linux N01/N09、Windows N01/N08 通过，其余状态按该轮原始报告保留。
macOS 的旧 helper 未保留失败 stderr，所以“进程尚未完成应用注册”只是有代码依据的候选原因。
后续修改允许在 30 秒启动等待内观测未注册状态，并保留 helper 错误详情；尚需新一轮原生执行证明。

`d1eb9f1` 一轮实际 checkout 为 `459c9b0d6d47ce781a31a8ccb33a97d54886fa32`。
GitHub Git 数据确认其 tree 与候选同为 `94680d87923bbe1cb213a904410446b948a1d3df`。
Windows 实际二进制 SHA-256 为 `92448e69d3567082ca678affd24bb25a4cd7028aeebdc96fed39c43fe2602525`；
macOS 对应 SHA-256 为 `1bbcdce46f09f9da90ebe0cf833b4ac6f634cb8ba599bca23dd65414fa8f3ca3`。
Linux 两尺寸基础截图记录的二进制 SHA-256 为 `e313c8826d1abc9497e5a16c043a27e004447873aeef4e52c49f23a547aa97e9`。
Linux 功能目录只留下发送进程日志，接收进程尚未启动；没有完整的逐进程退出证据。
因此这轮既不能判定真实传输失败，也不能记为功能或清理通过。后续报告增加原子落盘的
用例开始/错误/中断状态和不含输入内容的原生请求日志，保留原有总时限。
全桌面 `Cache.NONE` 与递归清缓存是有代码依据的候选原因，旧包没有 C 栈，不能确定
具体死等函数。后续修正保留桌面注册缓存，仅在应用内部保留 `PARENT|CHILDREN` 结构缓存；
名称、角色、状态和接口仍从真实节点读取。候选控件先按身份筛选，再读取实时状态与 Action。
每个原生请求另有 20 秒 Python 栈记录和 25 秒调度截止；若 C 调用不返回，Python 信号
不能硬中断它，因此外层总时限仍保留。
Windows N01/N08/N09 通过。macOS 实际记录 `AXIsProcessTrusted=true` 与屏幕捕获能力可用。
两张窗口图分别为 1024×674 和 760×593，包含原生窗框，不能把它们当作请求的
1024×720 与 760×560 客户区图。新增 AX/显示模式探针用于采集真实控件和几何信息，
不修改显示模式、不推定标题栏高度，其 `collected` 也不等于功能或视觉通过。

自动审查指出普通输入不能在回读超时后返回成功。Windows/Linux 的 `set_text` 现要求
真实焦点、完整原生值回读一致以及剪贴板恢复。仅 N12 的预期拒绝与清空步骤使用
`attempt_text`；该操作返回 `accepted=null`，由后续的新错误、保留值或真实空值断言判定。
两次超限拒绝之前都先检查不存在旧错误。新的驱动行为仍须通过后续原生执行复验。

这些已完成轮次不替代最终候选表。后续产品或验收脚本修改需要各自的复验记录。

| 证据编号 | 文件与范围 | 不能据此认定的事项 |
| --- | --- | --- |
| V01 | Windows `capture-report.json`、`environment.json`、`native-exit.json`、`nsh-*.png`、stdout/stderr 和 step 日志；两尺寸页面、语言浮层、焦点、剪贴板、ASCII 字节边界 | 该 `capture-report.json` 没有通用 `status` 字段，须同时核对脚本退出、observations 与清理。不能推定真实传输/IME/高 DPI 通过 |
| V02 | Linux `capture-report.json`、`capture-launch.log`、`vulkan-summary.log` 和两尺寸窗口 PNG | 非空白稳定帧只证明窗口渲染；不证明输入或传输 |
| V03 | macOS `capture-report.json`、辅助程序编译日志、窗框和客户区 PNG；记录逻辑尺寸、实际像素、显示倍率和退出结果 | 等尺寸比较须使用 `client_geometry_verified=true` 的客户区图；选择器、设置和传输需要单独执行 |
| V04 | `capture-native-pages.py` 的 `native-index.json`、页面 PNG、进程日志；三页面×深浅色×1024×720/760×560/1440×1024 | 捕获成功不自动等于视觉通过；空闲真实 profile 不含原型的演示任务。当前 Windows/Linux 入口不代替 macOS |
| V05 | 原型 `reference-index.json`；逐对 `comparison.json`、`side-by-side.png`、`overlay.png`、`difference-x4.png`；人工审阅记录见 design-qa | 像素相似度不自动判通过；必须同尺寸，不缩放、不遮盖差异，并注明真实/演示内容差异 |
| N-REPORT | `native-functional-report.json`、case evidence、screenshots、失败栈、可访问性树、进程日志、cleanup 和 artifact_cleanup；Linux 另有 `acceptance-exit.txt` | 不能省略 failed/blocked case；不能把清理后的 fixture 文件缺失当传输失败，也不能在未保存 SHA 结果时只依赖截图 |

CI 上传的 evidence 目录会排除 fixture、received、cache、downloads 和票据文件。归档应保留报告中的冻结清单、实际 SHA、运行环境和错误摘要。不得为了补证把完整 bearer ticket、文件内容或无关用户路径写进公开报告。

### 2026-12-07 PR #7 原生回归与剩余阻塞

- 候选 head：`25dda52d0b1d8941680406fde82170f34b485bec`；CI 合并检出
  `9baab1b42fe825e7c1c4084457cd0eb162405a86`，两者代码树均为
  `9e73465f050b4454e796c6241c4ef8a9d1ab3242`。
  [CI 47729399979](https://github.com/bruceblink/roamsend/actions/runs/47729399979) 整体失败。
- 三平台 Rust 测试各 111 项通过；Windows 真正执行 UnicodeText、RTF 和空剪贴板恢复回归，
  该独立回归通过。Windows 原生功能 4/12 通过、2 失败、6 受阻；文件发送源选择与源文件恢复
  已进入后续步骤，但接收目录选择未发现对话框，诊断导出也未发现对话框。不能判定完整传输通过。
- Windows 比较 10/22，短票据拒绝后的 `receive-primary` 虚拟按钮焦点设置失败。
  Linux 比较 22/22、原生功能 2/12 通过、4 失败、6 受阻；两平台原图、哈希与实际像素尺寸已核对，
  比较结果仍需逐图审阅。macOS runner 实际显示器 1024×768 点、可用高度 674 点，
  请求 1024×720 点时客户区实测 1024×642 点，不能认定通过。
- 原始 ZIP SHA-256 均与 GitHub metadata 匹配：
  [Windows 16021776763](https://github.com/bruceblink/roamsend/actions/runs/47729399979/artifacts/16021776763)
  `7c298c078f14ddd55055da2b78d5b1c995a6c1f59dd4d30798014adfde337e4e`；
  [Linux 16020788351](https://github.com/bruceblink/roamsend/actions/runs/47729399979/artifacts/16020788351)
  `b17ba76bee50ed069d6d928e3108bf846735a82c336923d97835dbd0441496bb`；
  [macOS 16021367350](https://github.com/bruceblink/roamsend/actions/runs/47729399979/artifacts/16021367350)
  `5d3d5286b900d8fc95bd54d1c595eb1902971e69d248747ddbf2fed286423fce`。
- P0-S1 后续候选：保留已通过的发送源选择路径和剪贴板恢复修复；目录选择操作增加真实鼠标命中、
  Win32/UIA 双重窗口发现与脱敏诊断。拒绝票据截图使用真实提交和实际键盘焦点转移，
  不屏蔽光标、不缩放截图、不跳过 22 组门禁。此为待复验改动，不代表原生通过。
  Linux、macOS 后续切片仍未通过，不改变既有验收标准。

### 2026-12-07 PR #7 三平台原生阻塞复核与环境修复

- 候选 head：`092919d64fcdba7d00a0e5b6017f98c8808c0bb0`；CI 合并检出
  `0a29418ad4024494193789707b5f079defcbbc67`，代码树均为
  `a585a4c11b5290dfb7230c429b55874967210a08`。
  [CI 47784105565](https://github.com/bruceblink/roamsend/actions/runs/47784105565) 整体失败。
- 三平台 Rust 测试各 111 项通过；Windows 原生剪贴板回归通过，功能 4/12、截图 7/22；
  Linux 功能 2/12、截图 22/22，尚需逐图复核；macOS 原生客户区尺寸不符。
  Windows 接收目录按钮命中检查在鼠标操作前拒绝，后续诊断导出被旧 pending 标记阻塞。
  窄窗口截图恢复设置时保存确认超时；Windows 原始报告中按钮中心纵坐标 726、屏幕高 768，
  工作区遮挡为待验证假设，不是已证实根因。Linux 仍未完成文件选择及诊断导出，
  不将后续窗口激活与退出失败归类为独立产品缺陷。
- 原始 ZIP SHA-256 已核对 GitHub metadata：
  [Windows 16045040831](https://github.com/bruceblink/roamsend/actions/runs/47784105565/artifacts/16045040831)
  `e96d1fce3ebea2669a02ca09c43921deef42c0f378a85cee0ac9bb877e3af71d`；
  [Linux 16045470591](https://github.com/bruceblink/roamsend/actions/runs/47784105565/artifacts/16045470591)
  `69f7d047c2f90ac9c3b6304302111f80fa5ac190449ef4bcf9c0e18abcd73b22`；
  [macOS 16044660007](https://github.com/bruceblink/roamsend/actions/runs/47784105565/artifacts/16044660007)
  `22752addcd7bdb07f7500209e56ce1480d6772b9d0e649e067cc7a80d10481ff`。
- 后续候选：Windows 以实际工作区和实测窗框尺寸安置完整客户区，不使用固定装饰尺寸；
  命中拒绝时记录脱敏窗口身份，仅在实际点击前登记 pending，保存确认仍需真实状态和持久化一致。
  macOS 仅在显式启用的 GitHub Actions 捕获步骤选择已枚举的同倍率显示模式，使用会话配置，
  记录并验证恢复原显示模式；客户区仍须实测精确匹配，不重采样。
  Linux 使用真实 GTK 键盘粘贴、路径回读、原剪贴板恢复；仅在确认模态窗口消失后恢复主窗口焦点，
  窗口枚举错误不得视为已关闭，失败时取消经身份核验的原模态。
- 隔离环境：Linux 驱动回归 22/22、Windows 响应回归 4/4、Python 编译、PowerShell 语法、
  Rust 文件大小检查和 Git 差异检查通过。独立 GTK 实窗夹具因 glycin SVG 加载器在
  bubblewrap 沙箱中退出而未通过，不关闭沙箱，不计为 RoamSend 原生验收。
  macOS CoreGraphics 真实编译与显示配置、Windows 原生操作及 Linux 完整功能需新 head 的 CI。
  不改变 12 项功能与 22 组比较门禁，不授权发布或提前合并。

### 2026-12-07 GTK 沙箱与原生验收复核

- 候选 head：`5ca4ba596c40fe4f1c10887937b8eface769501b`；CI 合并检出
  `92ee1549c81d9743198a2889a3e78bb1da26496f`，
  [CI 47791324782](https://github.com/bruceblink/roamsend/actions/runs/47791324782) 整体失败。
- Windows 原生功能 5/12 通过、1 失败、6 受阻。接收目录选择与诊断导出已不再阻塞；
  原型比较 22/22 完成。真实文件传输失败于 sendmer `Filesystem / Exporting`，
  可见错误为 `unable to export transfer manifest`。不以延长等待时间或关闭 manifest 模式绕过。
- Linux 原生功能 4/12 通过、2 失败、6 受阻。文件选择提交后未确认关闭，诊断目录路径回读失败；
  选择器清理后更新检查、正常退出均通过。原型比较 22/22 完成，两平台仍须逐图复核。
- macOS CI 通过。实测显示模式 1024×768 → 1280×960，精确客户区 1024×720 和 760×560，
  backing scale 1，原始模式已恢复；不代表完整 12 项原生功能或 Retina 验收。
- 原始 ZIP SHA-256 已实测并匹配 GitHub metadata：
  [Windows 16046714377](https://github.com/bruceblink/roamsend/actions/runs/47791324782/artifacts/16046714377)
  `df3a5b96f5d555bf804db6a035a6feccc2ea4939635421a386cb32031f6c0361`；
  [Linux 16047851954](https://github.com/bruceblink/roamsend/actions/runs/47791324782/artifacts/16047851954)
  `aa50e6331f51afa427328575367d815b0e30db1510f30344a34bb53277a65555`；
  [macOS 16047275891](https://github.com/bruceblink/roamsend/actions/runs/47791324782/artifacts/16047275891)
  `0c92a4c2a13ca41adbc8bd41dd172ba510dbcf16ec746266884f82ab42476b49`。
- Sprites Ubuntu 26.04.1 / GTK 3.24 / Glycin 2.1.5 / Bubblewrap 0.11.1：原 UID 1001 的
  CapInh、CapPrm、CapEff、CapAmb 均为 `00000000a82435fb`；bwrap 拒绝启动，
  报 `Unexpected capabilities but not setuid, old file caps config?`。非 root 测试进程使用
  `setpriv --inh-caps=-all --ambient-caps=-all --no-new-privs` 后四组实际权限均为零。
  默认 Glycin SVG 图标解码 128×128 成功，未禁用 loader sandbox、修改 sysctl、文件权限或宿主安全策略。
  额外的通用 bwrap 挂载 /proc 探针仍受隔离环境限制；实际 Glycin 启动不需要该额外挂载。
- 统一两个 Linux 原生启动入口，新增独立 GTK 回归（不计为 RoamSend 功能验收）。
  最终脚本在 Sprites 连续三轮通过，每轮解码 16×16 SVG、真实粘贴并选择含中文的文件和目录、
  确认选定路径和原模态消失；三轮报告 SHA-256 均为
  `69b49e60f44170786332d022542298fd5f45616373f9a9fb00d74e12dc3018ec`。
  Linux 驱动回归 23/23、Windows 响应回归 4/4、Python 编译、shell 语法及差异检查通过。
  修复真实观察到的 GTK 目录补全尾部斜杠，要求稳定路径回读，在选择/取消结束后恢复原剪贴板。
  独立 GTK 测试不替代使用 portal 的 RoamSend 原生功能；完整新 head CI 尚待验收。
- 核心库阻塞：从 crates.io 下载且 SHA-256 与 Cargo.lock 一致的 sendmer 0.13.0
  (`b254ddbdc1c40e33e91d339e90b73c139a30864db5580b625612d91a70791a5c`) 中，
  `src/core/filesystem/export.rs` 的 `export_manifest_atomically` 调用
  `commit_staged_export_path`，后者无条件要求 `staged_metadata.is_dir()`。
  manifest 校验允许普通文件根节点，而该导出提交条件确定性拒绝普通文件根节点。
  Windows CI 只暴露通用导出错误，具体内层错误未记录；源码缺陷与实测失败相符。
  [sendmer main b73fafde](https://github.com/bruceblink/sendmer/blob/b73fafde27660ea4c3330da9c718572f304a2604/src/core/filesystem/export.rs)
  仍有相同检查，最新正式发行仍为 v0.13.0。需在核心库独立修复根类型校验，
  保留拒绝符号链接、禁止覆盖、原子导出和失败清理，验收后正式发布再升级客户端。
  本 PR 不修改核心仓库或引入非发行依赖；不削减任何门禁。

### 2026-12-07 GTK CI、核心导出与审查修复

- [CI 47795983109](https://github.com/bruceblink/roamsend/actions/runs/47795983109)，
  head `c8a30f7b441d1086fe44cb352669de3e3c6dba7c`，合并检出 `bd74700ae601db33689d3d2d3ef3353810934259`，
  两者代码树 `faabdf681128db227258b0b5c1e8bdd071148cd9`。整体失败；macOS job 通过。
- Linux 新增 GTK 沙箱实窗回归在 CI 通过；真实原生功能 4/12 通过、2 失败、6 受阻。
  两次发送源文件选择均完成，接收目录和诊断目录在路径回读、Return 后未找到可用确认按钮。
  原模态清理均经日志确认；22/22 原型比较完成，仍需逐图复核。
- Windows 原生功能 5/12 通过、1 失败、6 受阻；文件传输完成等待超时，独立窗口输入
  smoke 的 paste 同步失败，比较脚本 `Summary` 的瞬态空对象错误使比较仅完成 6/22。
  剪贴板快照回归及 Rust 111 项测试通过。三个原始 ZIP SHA-256 已核对：
  [Windows 16049727424](https://github.com/bruceblink/roamsend/actions/runs/47795983109/artifacts/16049727424)
  `9b775f598b88ece294dd6b996250d726bfa4fa79e5ef26daa445c2557ed2d49d`；
  [Linux 16049017741](https://github.com/bruceblink/roamsend/actions/runs/47795983109/artifacts/16049017741)
  `cc6f3e5a6fc9cadba4dd1cf1d9e7e1a76fd6b09a1a8a89144b2102c38f8ffb57`；
  [macOS 16049292852](https://github.com/bruceblink/roamsend/actions/runs/47795983109/artifacts/16049292852)
  `55af14a9a66d3fd3fffd8f772f6ed236de7642718a36779541891001466e72c4`。
- 核心库 [sendmer PR #17](https://github.com/bruceblink/sendmer/pull/17) 已独立修复 TM1 根节点类型。
  新增真实 CLI/库传输回归在原 main 上复现 `staged export root is not a directory`，修复后通过。
  不修改本仓库依赖版本，不引入未发行核心库；仍需核心 PR 的 CI、审查与正式发行。
- 本次候选修复 [P1 审查意见](https://github.com/bruceblink/roamsend/pull/7#discussion_r4823757623)：
  先验证实时开关状态，再触发 Save，之后验证持久化和可见确认；新增延迟持久化回归。
  Windows Summary 只对失效节点做有界只读重查；两个 Windows 验收入口复用冻结剪贴板和验证恢复逻辑。
  基础输入 smoke 改为实际 clipboard 与完整 native value 的有界回读，保留 16384/16385 字节边界及拒绝断言。
  Linux 仅增加目录确认失败时的脱敏按钮状态证据，不宣称 portal 目录选择已经修复。
- 隔离环境本轮 Linux 驱动 23/23、便携 Windows/设置回归 5/5、Python 编译、PowerShell 语法、
  共用 clipboard P/Invoke 声明编译及差异检查通过。Windows 实际交互仍须 CI。
  不变更 12 项功能、22 组比较、原型及发布门禁。

### 2026-12-07 完整截图恢复、核心合并与选择器竞争修复

- [CI 47811068068](https://github.com/bruceblink/roamsend/actions/runs/47811068068)，
  head `047cbc107d38a8bd81c410a2c3a09b3531db91a0`。macOS job 通过，Windows/Linux
  均完成 22/22 原型比较；两个平台的原生功能仍分别为 4/12、4/12 通过，
  各 2 项失败、6 项受阻。Linux 独立 GTK 沙箱回归通过，Windows 基础输入 smoke 通过。
- Linux 发送源文件选择在提交后窗口枚举返回不确定结果；诊断目录的真实确认按钮存在但禁用。
  日志未保留旧窗口枚举 stderr，不能确定具体 X11 错误。新候选对失败、部分结果进行
  有界只读重查，持续失败时保留错误；不把枚举失败视为模态关闭。路径需在原 3 秒期限内
  连续稳定 300 ms，提交前再次验证唯一可见焦点编辑内容和实际窗口焦点。
  该修复仍需应用原生 CI 确认，不能宣称目录选择已经通过。
- Windows 接收端原生日志仍记录 `Filesystem / Exporting`；独立更新检查未观察到新状态。
  更新检查候选复用已有的真实鼠标命中校验，不重复触发操作，不降低原有忙碌/结果断言。
- 原始 ZIP SHA-256 已核对 GitHub metadata：
  [Windows 16057750038](https://github.com/bruceblink/roamsend/actions/runs/47811068068/artifacts/16057750038)
  `fe015d2d209204d9d794b8271d986ac02a63b5614fe7f97222c9e19faeb0c332`；
  [Linux 16056491625](https://github.com/bruceblink/roamsend/actions/runs/47811068068/artifacts/16056491625)
  `a7d44a633080a99184ba4522e03a5065a5af90ec2ef5e2faed6383a5c1b2246d`；
  [macOS 16056247213](https://github.com/bruceblink/roamsend/actions/runs/47811068068/artifacts/16056247213)
  `bb6091b18856d1b18e93295228966153ab5062f1c62bdf126a950525db72622a`。
- Sprites 独立真实 XDG FileChooser portal 实验：保持非 root 权限收敛及 Glycin 沙箱，
  使用真实 GTK portal 窗口、键盘和剪贴板选择 Unicode 目录；分别对带/不带尾部斜杠路径
  验证 portal 返回码 0 和准确的 file URI（3 次成功）。完整 AT-SPI 驱动复验两次超时，
  栈停在远端辅助功能遍历；同时记录隔离环境 /dev/fuse 拒绝。独立 portal 实验不替代
  RoamSend 应用验收，也不足以证明禁用确认按钮的具体原因。
- [sendmer PR #17](https://github.com/bruceblink/sendmer/pull/17) 已通过 20/20 CI 及当前提交
  代码、安全审查，以 rebase 合入 main `e8d8cdce50c9424f3900f6b7d6e7332947d7eef3`；
  主线 tree 与验收候选一致，五个发行目标的新增单文件回归通过。尚无包含该修复的新正式版本，
  本客户端继续使用已锁定的 0.13.0，未使用未经发行的 git 依赖或关闭 TM1。
- 本轮隔离环境 Linux 驱动 25/25、便携 Windows/设置回归 5/5、Python 编译、Rust 源码大小
  及 Git 差异检查通过；保留全部 12 项功能及 22 组比较门禁。

### 2026-12-07 主线核心验收与原生选择修订

- [CI 47816729138](https://github.com/bruceblink/roamsend/actions/runs/47816729138)，
  head `26d2adb935cbd186baea2bb72fff570aec28e1f8`，合并检出
  `94112bb28dab03f700088c7e96b525bcf9e1475a`。macOS job 通过；Windows/Linux
  均完成 22/22 原型比较，仍需逐图审阅。原生功能各 4/12 通过。
- Windows 设置失败工件中的 `download_limit_mb` 实际为 32，预期为 8；可访问性树
  记录 8 MiB ListItem selected=false、32 MiB selected=true，列表仍然存在。
  其他已保存偏好符合期望。新候选仅对该选择器使用精确、唯一、同 PID、真实客户区
  命中验证的物理点击，并等待选项退出可见树；最终磁盘值和重启验证仍由原用例执行。
- Linux 发送源与诊断选择器在稳定路径回读前失败，原始日志确认两次失败清理均关闭模态
  且恢复剪贴板；无法由旧日志确定是 SHOWING 标志、文本接口还是输入问题。
  新候选在 FOCUSED、可编辑及准确路径回读的前提下，用实际客户区内有效几何作为
  SHOWING 的独立可见性证据；多个可用候选仍拒绝。增加仅含状态与字节长度的诊断，
  不记录路径、票据或剪贴板值。保留 300 ms 稳定和原 3 秒期限、提交前复核、
  真实关闭及最终文件系统断言。此为待 CI 验证的候选修复，不宣称根因已证明。
- 三个原始 ZIP 摘要已核对 GitHub metadata：
  [Windows 16057998529](https://github.com/bruceblink/roamsend/actions/runs/47816729138/artifacts/16057998529)
  `7b2e2ce3cd85c509240c2ac0d0f798d871fcaf8d5d17003d53f93dc12dfc43dd`；
  [Linux 16059550944](https://github.com/bruceblink/roamsend/actions/runs/47816729138/artifacts/16059550944)
  `f6070930e52acef1c519920257710bb858d9f3d4d0ca1d5dba5b2dabf91af4ac`；
  [macOS 16059431959](https://github.com/bruceblink/roamsend/actions/runs/47816729138/artifacts/16059431959)
  `636b2bcf665e11c6e714e9d4ac2bd099401ac00c8400fa4344ec84a2f396fa9e`。
- sendmer 主线 `e8d8cdce50c9424f3900f6b7d6e7332947d7eef3` 的
  [合并后 CI 47815736576](https://github.com/bruceblink/sendmer/actions/runs/47815736576)
  20/20 通过。最新正式发行仍为 0.13.0；本候选不改变锁定依赖。
- 隔离环境 Linux 驱动 26/26、便携 Windows/设置回归 5/5、Python 编译、
  PowerShell 语法与 Git 差异检查通过；保留全部原生功能、原型和安全门禁。

### 2026-12-07 原生焦点身份与分块下拉框验收修订

- [CI 47823271742](https://github.com/bruceblink/roamsend/actions/runs/47823271742)，
  head `583e23679b7b2301c4e73d81692bd6f814ee8db9`，合并检出
  `4296aba431d5836f905bab4daa10097c13bed577`，代码树 `e684e8dc1cc5c1f52d61e9e764c965f364a18da1`。
  三平台 Rust 各 111 项通过；macOS job 通过；Windows/Linux 原生功能各 4/12 通过，
  22/22 原型比较均完成，仍需逐图审阅。独立 GTK 沙箱与 Windows 剪贴板回归通过。
- Linux 原始请求日志显示 file chooser 与诊断 chooser 的每次回读均有两个 FOCUSED、
  SHOWING、可读文本条目；发送源两者均为 95 UTF-8 字节，诊断目录两者均为 83 字节。
  现行唯一性检查拒绝两条观察。旧日志不含远端身份，不能断言二者是同一节点。
  新候选按 AT-SPI D-Bus 应用名称与对象路径去重；不同身份即使文本一致仍拒绝，
  同一身份读值冲突或无法确认身份的多个条目仍拒绝。原始路径稳定、前台焦点、
  模态关闭、最终文件系统断言保持不变；诊断只记录计数，不记录路径或节点标识。
- Windows 原生设置失败于打开 Download chunk 后未找到 8 MiB 选项；失败可访问性树
  显示唯一同 PID Download chunk ComboBox、空 AutomationId、ExpandCollapse 可用、
  当前 32 MiB 且无选项列表。NSH 0.7.2 的 select 实现定义实际 press 为展开/收起。
  新候选仅对该控件使用唯一精确名称、角色、PID 与实际屏幕命中验证的真实鼠标操作，
  验证展开状态后再点击目标 ListItem，随后验证弹窗关闭及 Collapsed。
  不把点击成功当作持久化通过，保留原有偏好及重启恢复检查。
- 原始 ZIP SHA-256 已实测核对：
  [Windows 16060689943](https://github.com/bruceblink/roamsend/actions/runs/47823271742/artifacts/16060689943)
  `fd42275ead165c28455e4e65a505135c9b8f93594873e68c09315dc8f7ff6c90`；
  [Linux 16061313647](https://github.com/bruceblink/roamsend/actions/runs/47823271742/artifacts/16061313647)
  `f35ed0b960d2472f0be801eb75b11427a5e20d755d8ce8925782b8ce512f8eb2`；
  [macOS 16062031676](https://github.com/bruceblink/roamsend/actions/runs/47823271742/artifacts/16062031676)
  `16916c8e7dc81e3dd71272b01c9cb7e3e1b695de524da4aa18de4e315f936230`。
- Linux 驱动回归 27/27、便携 Windows/设置回归 5/5、Python 编译、PowerShell 语法、
  Rust 源码大小与 Git 差异检查通过。Sprites 独立 GTK 全驱动复验仍受本地 AT-SPI 调用
  阻塞，22 秒外层截止退出 124，不计为原生通过，不关闭沙箱。
- sendmer 0.13.0 正式依赖尚未包含已合并的 TM1 单文件修复。未改变依赖、协议或验收门禁，
  新 head 的真实原生验收及代码、安全审查尚待完成。

### 2026-12-08 GTK Portal 目录浏览初始化与主线验收

- [PR #7](https://github.com/bruceblink/roamsend/pull/7) 已合并，main
  `2a050cf6dfde11746c296f049b369288ab31b37d` 的 tree 为
  `309b635f62a22e8bf6b1714c3eaf1bccfa0c42dc`，与候选 head `fd796fc662210aba8952395fd8d1a345ba028e83` 一致。
  [PR CI 47836165623](https://github.com/bruceblink/roamsend/actions/runs/47836165623) 和
  [main CI 47950931704](https://github.com/bruceblink/roamsend/actions/runs/47950931704) 均未通过：
  Windows 原生功能 5/12、Linux 4/12，macOS job 通过，Windows/Linux 各 22/22 比较完成但需逐图复核。
  合并不等于验收。继续保留 P0 原生门禁。
- PR CI 的原始 ZIP 摘要已实测并与 GitHub metadata 匹配：
  [Windows 16068287790](https://github.com/bruceblink/roamsend/actions/runs/47836165623/artifacts/16068287790)
  `8dc2f212053132da585edc5a3f6b097bb9b30e88b9b387725f326c52314d6248`；
  [Linux 16068251602](https://github.com/bruceblink/roamsend/actions/runs/47836165623/artifacts/16068251602)
  `6e4952f0457b4511d65ebbffbffa726e60dd0adc0210a5a96a10baad647880e6`；
  [macOS 16067401263](https://github.com/bruceblink/roamsend/actions/runs/47836165623/artifacts/16067401263)
  `9fd3abcac61cd98b990cb020e0643ef7bd0754444c8a44a229e5013dd073410a`。
- Linux 原始日志确认同一远端节点的重复观察去重成功，路径匹配及两个文件源选择通过。
  接收目录和诊断目录在 Return 后仍停留于 GTK chooser，真实自定义确认按钮 raw_enabled=false。
  Windows 分块大小设置和重启持久化通过，文件传输仍失败于 sendmer manifest 导出；
  已合并的 sendmer 核心修复尚未进入正式发行版本。
- 对照复现：锁定的 gpui-fast-linux 0.1.19 使用 XDG Portal OpenFile，目录请求不设置 current_folder。
  在 Sprites Ubuntu 26.04.1 上，以真实 GTK portal、同类自定义确认标签、无初始目录和 Unicode 目录执行。
  未初始化浏览时未收到成功响应；先按 GTK 的 Alt+Home 再输入并提交路径，实际返回码 0、URI 完全匹配。
  该实验支持先初始化浏览模式的修复，不推断所有 GTK 版本内部状态完全一致。
- 新候选：仅目录选择在已核验的前台模态内执行 Alt+Home，等待真实确认按钮启用后
  才进入原有 Ctrl+L、稳定路径回读、焦点复查、提交、模态关闭与结果校验流程。
  不强制点击禁用按钮、不关闭沙箱、不修改传输层或延长原有提交期限。
- 新增独立真实 XDG Portal 回归：不设置 current_folder，分别使用 Save to folder: 和
  Choose a folder for the diagnostic report 标签，验证真实返回码 0、精确 Unicode 目录 URI
  及原模态消失。隔离环境实测 GTK/portal 4/4，Linux 驱动 29/29、便携 Windows 回归 5/5，
  真实回归报告 SHA-256 `9ba776fe05cb9fe2295d1d65438d504244ca72e1d4daa97ae7e296a28a163013`。
  `/dev/fuse` 权限警告仍存在，但非沙箱化 fixture 请求实际成功；未放宽平台保护。
  独立 fixture 不代替 RoamSend 应用完整验收，CI 新 head 尚需验证。

## 6. 视觉与平台固有限制

最终截图按 [design-qa.md](../design-qa.md) 逐对复核。每个页面、尺寸、locale、theme 的结果单独填写。字体、布局、颜色、阴影和交互分别判断，不能以静态代码尺寸值代替原生像素。

NSH 0.7.2 的 GPUI 后端明确不绘制普通 `filter: blur()`、`backdropFilter` 和 `mixBlendMode`。因此顶栏 `.backdrop_blur(...)` 的 API 调用不是背景模糊已实现的证据。此项应保留为与浏览器原型的已知平台差异，不能在验收报告中省略。[官方 GPUI 边界](https://github.com/longbridge/nsh/blob/v0.7.2/docs/dev/gpui.md#not-implemented-or-different)

同一字体 stack 不保证各 OS 安装相同字体。GPUI 对可变字体字重也有已知限制。记录实际字体、系统字体倍率与像素倍率；标题的测量代码或近似文字引擎测试不能代替原生字形与折行检查。

## 7. 可重复执行命令与报告字段

以下命令从仓库根目录执行。每个输出目录必须是新的绝对路径。脚本本身不会使未执行项变成通过。

### 编译和测试

```sh
python3 scripts/check-rust-size.py
cargo fmt --all -- --check
cargo check --workspace --all-targets --locked
cargo clippy --workspace --all-targets --all-features --locked -- -D warnings
cargo test --workspace --all-features --locked
cargo build --locked --bin roamsend
```

### Windows 真实桌面

需要交互式桌面和可用的 Python。基础输入脚本使用 Windows PowerShell 的 STA 进程。以下路径仅为每次运行更换的示例：

```powershell
powershell -NoLogo -NoProfile -Sta -File scripts/test-windows-native-ui.ps1 -OutputDirectory C:\Temp\alter-sendmer-native-RUN_ID
python scripts/test-desktop-native.py C:\Temp\alter-sendmer-functional-RUN_ID --binary target/debug/roamsend.exe
python scripts/capture-native-pages.py C:\Temp\alter-sendmer-pages-RUN_ID --binary target/debug/roamsend.exe --locale zh-CN
```

### Linux 真实桌面

依赖见 CI 的 Linux 安装步骤：Xvfb/X11、D-Bus、AT-SPI Python bindings、GTK portal、窗口管理器、xclip、ImageMagick、Mesa Vulkan 等。包装器使用私有显示与桌面配置，不对用户现有桌面注入测试状态。

```sh
bash scripts/capture-ui-acceptance-linux.sh /tmp/alter-sendmer-native-RUN_ID target/debug/roamsend zh-CN dark
bash scripts/test-native-gtk-sandbox.sh /tmp/roamsend-gtk-sandbox-RUN_ID
bash scripts/test-desktop-native-linux.sh /tmp/alter-sendmer-functional-RUN_ID target/debug/roamsend
bash scripts/test-desktop-native-linux.sh /tmp/alter-sendmer-pages-RUN_ID target/debug/roamsend --capture-pages
```

### macOS 窗口及原型对比

macOS 需要实际桌面会话、Swift 编译器和系统允许的窗口捕获权限。权限阻止捕获时记录 `blocked` 及具体错误，不用其他平台截图替代。

```sh
python3 scripts/capture-ui-acceptance-macos.py /tmp/alter-sendmer-macos-RUN_ID --binary target/debug/roamsend --locale en --theme dark
python3 scripts/native_ui_macos.py /tmp/alter-sendmer-macos-probe-RUN_ID --binary target/debug/roamsend
python3 scripts/capture-prototype-reference.py --output /tmp/alter-sendmer-reference-RUN_ID --device-scale-factor 2
python3 scripts/compare-ui-screenshots.py <reference.png> <native.png> \
  --output /tmp/alter-sendmer-comparison-RUN_ID \
  --state-note '<平台、页面、locale、theme、尺寸、真实内容与演示内容差异>'
```

原型捕获需要 Playwright 和 Chromium，图片比较需要 Pillow。使用实测客户区 PNG，并根据采集报告中的
显示倍率设置原型的 `--device-scale-factor`。以上示例适用于 2× 显示器。
AX 探针保留实际控件树、可执行 Action、可写 Value、窗口边界及显示模式清单。
没有唯一可验证客户区时记录 `unavailable`，不使用固定窗框补偿。其正常退出只证明采集完成。

### 回填所需字段

| 分组 | 必填信息 |
| --- | --- |
| 候选 | 完整 commit/tree SHA、dirty 列表/补丁摘要、二进制 SHA-256、Cargo.lock SHA-256、编译选项 |
| 执行 | 命令、UTC 开始/结束时间、退出码、runner/OS/架构、run/job/attempt 链接 |
| 显示 | 窗口系统、GPU、逻辑尺寸、实测客户区像素、DPI/字体倍率、locale、theme、实际字体 |
| 功能 | 原始 case 名称、status、前置依赖、真实操作、断言与观察值、错误和失败截图 |
| 数据 | 冻结 expected inventory、实际输出 inventory、每文件 SHA-256/大小、空目录、时间戳容差、源未变/非别名验证 |
| 生命周期 | 开始/停止/终态、非零进度证据、重试是否同进程、清理完成、PID、正常/强制退出和残留 |
| 更新 | 检查实际 outcome、是否观测 checking disabled、HTTP/manifest/timeout/验签错误类别、安装前后版本与原程序摘要 |
| 证据 | artifact 链接、报告路径、图片 SHA-256、逐图复核结论、原始失败与重跑关系、明确 exclusions |

现有 runner 不能输出的字段由人工附录补充，并注明采集方式。不得把建议字段写成已经由脚本断言的事实。

## 8. 最终结论与缺陷回填区

| 项目 | 当前记录 |
| --- | --- |
| 最终候选及证据一致性 | `pending` |
| 三平台构建/测试门禁 | `pending` |
| Windows 原生功能 | `pending` |
| Linux 原生功能 | `pending` |
| macOS 原生完整功能 | `not_executed` |
| 原型视觉验收 | `pending`，详见 design-qa |
| 安装与真实签名更新闭环 | `not_executed` |
| 弱网、IME、真实拖放、多屏高 DPI | `not_executed` |
| 未解决 P0/P1/P2 | `pending`：填写具体缺陷链接与复现证据，空白不表示零缺陷 |
| 可声明完成的范围 | `pending`：按已执行的平台与场景填写，不能只写“桌面全部通过” |

缺陷记录使用以下字段：`编号 / 严重程度 / 候选 SHA / 平台 / 前置状态 / 实际操作 / 预期与实际 / 原始证据 / 修复 SHA / 复验结果`。失败用例、明确平台差异和未执行场景分别记录，不互相抵消。


### 2026-12-25 TM1 单文件导出修复候选

- 现有主线 `58b59bbe8abe340c66ce6141474f56acee51e503` 的
  [Windows CI](https://github.com/bruceblink/roamsend/actions/runs/51521615050/job/159226527041)
  与 R0 候选
  [Windows CI](https://github.com/bruceblink/roamsend/actions/runs/51719949763/job/159883952908)
  均记录 `Filesystem / Exporting` 与 `unable to export transfer manifest`。
  实际接收失败，不只是 UI 等待超时。
- 当前 crates.io 正式版本 [sendmer 0.14.1](https://crates.io/crates/sendmer/0.14.1) 已发布，
  包 SHA-256 为 `fda5aa20c522eb5e5321f24e92f7a7d1ffcdf085b45a7da6a33480b033a1f01e`。
  对比已锁定的 0.13.0，0.14.1 的 `commit_staged_export_path` 按 manifest 的明确根类型
  验证普通文件或目录，继续拒绝符号链接和覆盖。锁定依赖只更新 sendmer 本身。
  新增独立进程 TM1 单文件传输回归，检查真实输出字节、SHA-256 和终态事件；
  原有 legacy 双接收和 TM1 目录回归保留。
- Linux portal 目录确认按钮禁用与 TM1 导出是两个独立阻塞。复核此前
  [PR #8](https://github.com/bruceblink/roamsend/pull/8) 固定 head
  `79a128b4b8caf65c8466d72d45136df57625ab8f` 的
  [实际 Linux CI](https://github.com/bruceblink/roamsend/actions/runs/47954362179/job/147100395721)
  及 native-ui-Linux artifact 16120452881：两次真实目录 chooser 初始化后确认按钮已启用，
  路径回读和提交完成；诊断导出通过。文件接收随后因同一 Filesystem / Exporting 错误失败。
  将该候选的 GTK 初始化、真实 portal 夹具和确定性回归完整并入当前修复候选。
  当前本地缺 AT-SPI typelib；Python 编译和 shell 语法正常，不冒充原生验收。
- 此候选不改变 Rune R0、TM1 协议或任何既有 CI 门禁。完整原生功能、跨平台构建与
  依赖升级验收以当前候选 CI 为准，不预先声明通过。PR #8 与 #12 原分支未修改。

### 2026-12-26 集中整合与实际失败修复

- #13 的 Windows/Linux 原始 job 159904322916 与 159904323190 显示单文件/目录选择和导出已
  跨过早期故障，但部分用例在显式复制真实票据及诊断版本断言失败。诊断检查此前硬编码 0.13.0；
  改为从当前 `Cargo.lock` 唯一 sendmer 记录并按完整 `sendmer=` 字段精确比较，不接受缺失、
  重复或部分匹配，不放宽诊断断言。
- 原生 Copy 动作为异步事件，不以驱动返回值证明完成。自动复制启用时有界等待精确票据；
  禁用时仍检查初始标记未被改写。显式复制前写入并回读第二个唯一标记，再点击一次、在 5 秒内
  观察真实剪贴板精确等于 sender ticket；禁止重试点击、写入票据作为测试补偿或接受其他内容。
  此修复针对实际失败点，是否解决全部平台原生问题以新一轮 CI 为准。
- 新增便携正负回归，以合成延迟和始终未复制模拟真实驱动异步边界；不能替代真实 Windows/Linux。
  原有 NSH/GPUI 截图、真实传输、焦点、沙箱、剪贴板恢复、结果和错误恢复检查全部保留。
