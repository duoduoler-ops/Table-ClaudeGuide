# 第一次设置 VPN 和断线保护

断线保护的目标很简单：梯子暂时用不了，你用来访问 Claude 的程序也不能自行改走家里宽带或手机热点。从[首页](./README.md)选好使用经历后，Agent 再带你做以下步骤。

## 第一步，认出要保护的程序和正在用的梯子

比如你让 Codex 帮你配 Claude Code，断线时要测的是 **Claude Code 发出的新连接**。CLI 还没安装，可以先检查现有网络。确实要用时，经你同意再装，装后补测。

**为什么还会用到浏览器？** 日常浏览器用来打开 IPPure，读两个域名的出口、环境分、出口 IP 风险系数、DNS 和 WebRTC。用它测分不会自动把整个浏览器加入断线演练。以后 Claude Code 弹出网页让你登录，那一步由打开网页的浏览器联网。如果你也要求授权或使用网页版时不能直连，就把那个浏览器一起保护、单独验证。按应用设置通常也会影响它的其他标签页。[免登录检查表](./AGENT-GUIDE.md#network-check) · [Claude Code 登录说明](https://code.claude.com/docs/en/authentication#log-in-to-claude-code)

Agent 能看你的电脑就先只读识别系统、梯子名称和版本。装了好几款时，只问“你平时点哪个应用的连接按钮？”如果它只能在线聊天，由你在自己电脑上查看。找不到名称时，发一张平时连接页或“关于”页的截图，遮住账号、订阅地址、二维码和完整 IP。

| 你看到的情况 | 下一步 |
| --- | --- |
| 有独立梯子 | 已连接就记下当前模式和节点。需要连接时，点平时的“连接”按钮。Agent 接着核对你要使用的程序实际走了哪里。 |
| 只有浏览器扩展 | 先查它覆盖哪个浏览器。要用 Claude Code 或桌面端，再单独确认它有没有可用的代理入口。 |
| 不知道用的是哪款，或电脑由单位管理 | 在系统设置搜索“VPN”，记下连接名称。找不到就看平时用的应用。受单位管理的设置由管理员确认。确实没装梯子时仍可先盘点，选用产品和安装另行确认。 |

## 第二步，按这款梯子能做的事来设置

先查对应系统和版本的官方说明。**只想保护 Claude 和选定的浏览器时，其他软件仍要能联网。** 若某个开关会让整台电脑断网，Agent 要先解释影响、备份原设置并等你决定。已经说过的保护范围沿用。

| 你正在用的产品 | Agent 带你核对什么 |
| --- | --- |
| **Mac 上的 Clash Verge Rev** | 先按下面的三步核对 TUN 是否接管、Claude 程序经哪条路联网、故障时由什么拦住直连。 |
| **Windows 上的 Clash Verge Rev** | 核对本机端口、实际程序和防火墙规则，再检查代理自身会不会回退到直连。[Windows 实测配置](./AGENT-GUIDE.md#windows-example) |
| **Mac 上的 ExpressVPN** | 在支持的版本里，**Profile → Settings → Internet Kill Switch** 下的 `Enable when connected` 针对意外掉线，`Enable at all times` 会在手动断开后也拦整机。只保几个程序时，先查看该版的按应用分流设置能否选中目标和“只通过 VPN”。CLI 或其联网进程无法选中时，保留整机设置，继续检查 CLI 正常连接，只把缺少的断线保护列为待处理。[Mac 官方指南](https://www.expressvpn.com/support/vpn-setup/app-for-mac-os/) · [按应用分流](https://www.expressvpn.com/support/knowledge-hub/split-tunneling-desktop/) |
| **Mac 上的 Astrill** | 查看 **Privacy → Internet Kill switch**。官方将退出后仍按应用保护的 App Guard 列为 Windows 功能。Mac 的手动断开、退出和开机窗口要分别测，单开 OpenWeb 不能证明已阻断。[官方功能](https://www.astrill.com/features/kill-switch) · [平台差异](https://www.astrill.com/blog/vpn-kill-switch-vs-app-guard/) |
| **快连、飞鲤或其他客户端** | 先看“关于”和设置页。查不到该版本资料，可以问客服：“我用 ___ 系统、___ 版本。能只保护指定程序吗？意外掉线、手动断开、退出和开机首次连接前，分别会怎样？”等答复期间先做正常出口等检查。 |

<a name="mac-clash"></a>

### Mac 上使用 Clash Verge Rev

1. **先看 TUN 有没有接管这次请求。** 在当前模式和节点下发一个新的测试请求，Agent 核对运行中核心的 TUN 状态、路由和该请求的连接记录。Mac 上有过界面显示 TUN 已开、实际核心未启用的报告。如果只有通过本机代理的请求成功，就只记录这条代理路径。[Clash Verge Rev 用户实报](https://github.com/clash-verge-rev/clash-verge-rev/issues/8392)
2. **找到 Claude Code 真正使用的代理。** Agent 核对你平时怎样启动 CLI、本机 HTTP 代理实际监听的地址和端口、哪些目的地被配置为绕过代理，以及全局模式选中的是否为真实代理节点。需要设置 CLI 代理时，先说明改动和撤销办法，确认后仅对目标设置，重开 CLI 验证。它原先连接第三方服务时先保留现状。这一步也可在 TUN 待查时独立完成。[Claude Code 代理说明](https://code.claude.com/docs/en/network-config#proxy-configuration)
3. **再看掉线时由谁拦。** 如果已有 LuLu 等出站过滤器，先用它的连接记录找出实际发请求的程序。能准确识别时，再评估只允许该程序连接已核实的本机代理、阻断其余外连，并核对代理上游失效时也不会改走直连。LuLu 的全局本机连接放行可能优先于应用规则，修改前要说明对其他软件的影响。Safari 授权也在保护范围时，单独核对网页请求的归属。认不出 Safari 的联网进程，就把 Safari 标为待验，保留共享 WebKit 设置。如果你要求这次授权也受保护，先把授权留到 Safari 验证通过后；期间继续做 Claude Code 能独立完成的检查。[LuLu 说明](https://objective-see.org/products/lulu.html) · [本机连接开关](https://github.com/objective-see/LuLu/issues/809) · [WebKit 网络进程](https://docs.webkit.org/Deep%20Dive/Architecture/WebKit2.html)

Agent 没权限时，一次只带你做一个动作，说出在哪里点、看到什么、找不到怎么办。没有合适的出站过滤器时，先交付已确认的代理路径，说明哪些故障还没有阻断机制。需要安装扩展或管理员授权，先交代影响和回退；系统密码只在 Mac 自己的授权窗口输入。macOS 防火墙设置主要管入站。VPN 建立隧道所需的控制连接、DHCP、热点认证等有平台例外，不能把 VPN 自己也设成“必须先经自身隧道”。[Apple VPN 路由说明](https://developer.apple.com/documentation/networkextension/routing-your-vpn-network-traffic) · [Mac 防火墙说明](https://support.apple.com/guide/mac-help/block-connections-to-your-mac-with-a-firewall-mh34041/mac)

<a name="verify"></a>

## 第三步，先约好失联时怎么恢复，再测断线

1. **连着梯子先试一次。** 让要保护的程序发一个免登录的新请求，确认经过预期代理。测 Claude Code 就要能识别它自身的请求，只做终端或浏览器探测时分别记录。若目标程序在当前条件下必须先登录才能发请求，把该项列为待测。
2. **断线前留一张能离线看的恢复卡。** Agent 写清本轮目标和场景、谁在聊天断开时发请求并留记录、多久后重连、去哪里恢复原模式和节点。你先找到按钮并截图。使用独立本机任务时，连着网络先演练它能记录、能恢复。若提供帮助的 Agent 就是待测的 Claude Code，更要安排另一种本机执行方式。安排不了记录或恢复，只做正常联网检查。
3. **同意后，一次只测一个场景。** 意外掉线、切节点、换热点、手动断开、退出、重启分别记。用目标程序发新请求，同时确认宽带或热点仍能联网；按程序保护时可用未受保护的软件作对照。切换过程中走另一个已核实的代理也可以。发现目标经本地出口直连就立即停测、恢复。关 TUN 后核心可能仍在转发，关闭窗口后也可能还有后台服务。客户端重启和电脑冷启动分开测，普通倒计时无法覆盖开机窗口。[六场景验收表](./AGENT-GUIDE.md#six-scenarios)
4. **到点自行恢复。** 按截图恢复原模式和节点，由同一目标程序再次发请求，确认出口恢复后回到聊天说“已恢复”。只有聊天断线或网页报错、故障时没有目标程序的请求记录，就注明该场景尚未验证，下次只补这一项。

## 日常怎么用，怎样回退

使用 Claude 时，Clash 类客户端开 **TUN＋全局**，选验过的代理节点；规则模式可能把部分请求送去直连。要手动直连国内网站，先退出 Claude Code 和桌面端、关闭相关网页和自动化，再在客户端切“直连”。用完恢复原模式和节点，核对出口再打开 Claude。其他梯子由 Agent 按实际菜单写出相应步骤。[日常使用](./README.md#daily-use)

要撤销设置，先关受保护程序，按备份恢复本次改过的客户端选项、节点、目标应用代理和过滤规则。逐项核对受保护程序与其他应用均能按预期联网。[逐项回退顺序](./AGENT-GUIDE.md#rollback)
