export const usageGuides = {
  'zh-CN': {
    open: '打开功能',
    categories: { market: '行情与回放', research: '价格行为与案例研究', system: '系统设置与维护' },
    guides: [
      {
        category: 'market',
        title: '行情图表与技术指标',
        route: '#/market',
        steps: [
          '打开「行情终端 → 行情图表」，选择合约与周期。单图、双图和四图中的每张图都可以独立配置。',
          '在图表的「指标」中添加成交量、SMA、EMA、布林带、RSI 或 MACD。可分别调整参数、隐藏或移除指标。',
          '带轮廓的当前 K 线仍在形成。查看图表下方的数据状态，区分实时采集、历史缓存和数据缺口。',
        ],
      },
      {
        category: 'market',
        title: '候选图层与信号 K 线评分',
        route: '#/market',
        steps: [
          '打开所选图表的「候选图层」，可同时启用入场、区间突破、双顶双底、楔形和旗形。',
          '分数标在对应的已收盘 K 线旁。密集区域优先显示有空间的评分文字，其余候选仍保留符号。放大图表或打开「候选证据」查看。',
          '证据卡列出同向实体、同向收盘位置和反向拒绝影线三项分数，满分 100。H1/H2/L1/L2 评的是触发前一根 K 线。评分描述 K 线形态，候选仍按各自的规则确认。',
          '同一证据卡的「候选上下文评分」独立计算市场结构匹配、收盘在结构中的位置和到触发价的距离。回放中可核对候选首次出现时的分数。',
        ],
      },
      {
        category: 'market',
        title: '历史回放',
        route: '#/market',
        steps: [
          '打开「行情终端 → 历史回放」，选定品种与周期后点击「开始新回放」。',
          '暂停回放，在对应图层的证据卡选中候选后点击「导出候选 JSON」。可导出入场、区间突破与失败突破、双顶双底、楔形和旗形。文件包含当前步已揭示的 K 线、两项评分和已经可见的结果。',
          '用单步、播放或进度滑块控制回放。图表、指标与候选证据只使用当前进度已经揭示的 K 线。',
        ],
      },
      {
        category: 'research',
        title: '案例归档',
        route: '#/cases',
        steps: [
          '在「策略研究 → 案例归档」导入历史回放下载的 JSON，可一次选择多个文件。两种回放导出版本均受支持。',
          '点击「案例详情」查看两项评分、结构证据和回放结果。填写研究备注与逗号分隔的标签后，点击「保存标注」。',
          '按合约、周期、形态、结果、规则版本和标签筛选。勾选多个标签时，案例需同时包含全部所选标签。',
          '展开「样本统计」查看当前筛选下按形态和结果分组的数量、无结果数量与两项评分分布。可切换「按快照」或「按候选」。按候选先筛选再去重，选后续连续 K 线最多的快照。「导出统计 JSON」会包含筛选条件、统计口径和汇总数据。',
          '规则版本对照需要先固定一个合约、周期和形态，并将规则版本设为「全部」。至少两个版本匹配时，可按当前统计口径并列查看结果与两项评分、MFE/MAE，或导出对照 JSON。',
          '候选日期按 UTC 整日筛选。展开「研究期与验证期」，填写互不重叠且研究期在前的四个日期。两期沿用当前筛选与统计口径，排除揭示期末以后 K 线的快照。可下载包含时间边界与分版本指标的 JSON。',
          '在「实验配置」填写名称，保存或导出当前筛选、标签、规则版本、统计口径与两期 UTC 边界。可从已保存列表或配置 JSON 加载。同名保存会更新配置；复现实验时请一并恢复对应的归档备份。',
          'MFE/MAE 按信号方向计算，以候选 K 线收盘价为参考，只观察归档中之后连续 10 根已收盘 K 线。缺口或窗口不足时显示原因，统计仅对可计算案例取均值。',
          '点击「导出归档备份」下载所有案例和标注。用同一导入入口恢复备份；重复案例合并，遇到不同标注时保留本地版本。',
        ],
      },
      {
        category: 'research',
        title: '阿布价格行为',
        route: '#/priceAction',
        steps: [
          '选择合约和周期，查看已收盘 K 线对应的趋势、区间或结构未明状态。',
          '波段表显示拐点时间与确认时间。两者之间的 K 线用于确认拐点，阅读回放时以确认时间为准。',
        ],
      },
      {
        category: 'research',
        title: '研究实验室',
        route: '#/lab',
        steps: [
          '从案例归档导出归档备份和实验配置 JSON。在「策略研究 → 研究实验室」选择这两份文件，点击「运行实验」。',
          '核对输入 SHA-256、统计口径、两期纳入样本和规则版本。导出实验报告 JSON，与原输入一起保存。同一对文件复跑时，报告内容一致。',
          '运行 H2/L2 规则对照时，选择一个历史回放候选 JSON，使用其中已揭示的 K 线。严格版要求同一根收盘 K 线的高低点都向回调方向移动。展开新增、消失和证据变化，再下载专用对照报告。',
          '在「本地运行登记」导入实验报告，打开记录查看或原样下载报告，并填写研究结论后保存。相同报告版本与两份输入指纹只登记一次。结论单独保存在当前浏览器。',
        ],
      },
      {
        category: 'research',
        title: 'H2/L2 离线回测',
        route: '#/backtests',
        steps: [
          '从历史回放导出候选 JSON，在「回测中心」选择同一文件并运行。页面会在同一冻结样本上比较基线与严格版。',
          '日期全部留空会运行完整样本。填写研究期和验证期各两个 UTC 日期可分期回测，研究期须在前且两期不重叠。按期核对完成与跳过数量、每笔净期望与盈亏分布。',
          '填好两期后勾选「添加手续费与滑点情景」。可以编辑或增减成本组，每次成交按基点计。并列表保留默认成本作参照，JSON 包含各组两期的汇总和逐笔结果。',
          '核对入场、退出成交与通知时间、跳过原因以及扣除手续费和滑点后的净损益。报告记录固定 10 根持有窗、单笔 1 单位和逐笔轨迹。每个候选独立计算，可重叠。',
        ],
      },
      {
        category: 'system',
        title: '系统设置与运行注意事项',
        route: '#/settings/language',
        steps: [
          '在「系统设置」调整界面语言和外观，在诊断中查看本地连接和数据库状态。',
          '行情采集连接 Hyperliquid 测试网。当前系统为模拟模式，实盘与自动执行关闭。请勿在项目文件、日志或截图中保存账户密钥。',
        ],
      },
    ],
    restartTitle: '手动重启本地服务',
    restartIntro: '打开 PowerShell 7，进入安装目录。下面以 C:\\ALBTSystem-V1 为例。在原来的窗口前台运行时，也可以按 Ctrl+C 停止，然后重新执行启动命令。',
    restartDone: '看到监听 127.0.0.1:9058 后，在浏览器地址栏打开 http://127.0.0.1:9058。保持启动窗口打开。若刚更新源码且前端尚未构建，先运行 npm.cmd --prefix frontend run build。',
  },
  en: {
    open: 'Open workspace',
    categories: { market: 'Market charts and replay', research: 'Price action and case research', system: 'Settings and maintenance' },
    guides: [
      {
        category: 'market',
        title: 'Market charts and indicators',
        route: '#/market',
        steps: [
          'Open Market Terminal → Market Charts and choose an instrument and interval. Each pane in the single, double or quad layout has its own settings.',
          'Use Indicators to add volume, SMA, EMA, Bollinger Bands, RSI or MACD. Adjust, hide or remove each indicator independently.',
          'The outlined current candle is still forming. Check the status beneath the chart for collection, cached history and gaps.',
        ],
      },
      {
        category: 'market',
        title: 'Candidate layers and signal bar scores',
        route: '#/market',
        steps: [
          'Open Candidate layers to enable entries, range breakouts, double tops and bottoms, wedges or flags on this chart.',
          'Each score marks a closed candle. Crowded areas keep symbols and prioritize score labels that fit. Zoom in or open the evidence panel for details.',
          'Evidence lists directional body, close position and rejection wick points out of 100. H1/H2/L1/L2 score the preceding signal candle. Each candidate follows its own confirmation rules.',
          'The separate Candidate context score shows structure fit, the close within the reference bounds, and distance to the trigger. Replay shows the score from the step when the candidate first appeared.',
        ],
      },
      {
        category: 'market',
        title: 'Historical replay',
        route: '#/market',
        steps: [
          'Open Market Terminal → Historical Replay, choose an instrument and interval, and start a new replay.',
          'Pause replay and select a candidate in its evidence card, then choose Export candidate JSON. Entry, breakout, failed breakout, double turn, wedge and flag cases include revealed candles, both scores and any outcome visible at that step.',
          'Step, play or use the progress slider. Charts, indicators and candidate evidence use the candles revealed at the current step.',
        ],
      },
      {
        category: 'research',
        title: 'Case archive',
        route: '#/cases',
        steps: [
          'Open Research → Case Archive and import one or more JSON files downloaded from replay. Both export schemas are supported.',
          'Open Case details for both scores, structure evidence and the replay outcome. Enter research notes and comma-separated tags, then save the annotation.',
          'Combine instrument, interval, pattern, result, rule version and tag filters. Cases must match every selected tag.',
          'Open Sample statistics to see counts, cases without outcomes, and both score distributions grouped by pattern and result. Switch between By snapshot and By candidate. Candidate mode deduplicates after filtering and prefers the snapshot with the most consecutive follow-up bars. Export statistics JSON includes the filters, counting unit and aggregates.',
          'For Rule version comparison, select one instrument, interval and pattern and set Rule version to All. At least two matching versions are needed. The table and comparison JSON use the current counting unit.',
          'Filter candidate dates by UTC day. In Research and validation periods, enter four dates with the research period first and no overlap. Both periods apply the current filters and counting unit and exclude snapshots revealing candles beyond their cutoff. Export JSON to preserve the bounds and rule-version metrics.',
          'In Experiment configurations, name and save or export the active filters, tags, rule version, counting unit and UTC period bounds. Load a saved configuration or its JSON. Saving the same name updates it. Restore the matching archive backup to repeat the experiment.',
          'MFE/MAE use the signal direction, the candidate close and the next 10 consecutive closed candles in the archive. Gaps or short windows show an unavailable reason. Means include only computable cases.',
          'Export archive backup downloads all cases and annotations. Use the same import control to restore the backup. Duplicate cases merge and conflicting annotations keep the local version.',
        ],
      },
      {
        category: 'research',
        title: 'Price action structure',
        route: '#/priceAction',
        steps: [
          'Select an instrument and interval to inspect the market structure based on closed candles.',
          'The swing table records the pivot time and confirmation time. Use the confirmation time when reviewing a replay.',
        ],
      },
      {
        category: 'research',
        title: 'Research Lab',
        route: '#/lab',
        steps: [
          'Export an archive backup and experiment configuration from Case Archive. Select both files in Research Lab and run the offline experiment.',
          'Verify the SHA-256 inputs, counting unit, included snapshots and rule versions. Keep the report JSON with both inputs. The same files produce the same report.',
          'For H2/L2 rule comparison, import a replay candidate JSON. The strict variant requires both candle extremes to move in the pullback direction. Review added, removed and changed cases and download the comparison report.',
          'Import a report in Local run registry. Open a run to view or download its original JSON and save a separate research conclusion. The same version and two input fingerprints register once. Conclusions are stored in the current browser.',
        ],
      },
      {
        category: 'research',
        title: 'Offline H2/L2 backtest',
        route: '#/backtests',
        steps: [
          'Export a replay candidate JSON and select it in Backtest Center. The baseline and strict variant run on the same frozen candles.',
          'Leave all dates empty for a full-sample run, or enter non-overlapping UTC dates with research first. Review completed and skipped counts, mean net P&L and the win/flat/loss distribution for each period.',
          'Once both periods are set, enable fee and slippage scenarios. Edit or add cost pairs in basis points per fill. The table includes default costs; JSON includes each scenario’s period summaries and trade log.',
          'Check fill and notice times, skip reasons and net P&L after fees and slippage. The report records the fixed ten-candle holding horizon, one-unit sizing and each trade. Candidate trades are independent and may overlap.',
        ],
      },
      {
        category: 'system',
        title: 'System settings and operating notes',
        route: '#/settings/language',
        steps: [
          'Use System Settings to change the interface language and appearance or check connection and database health in Diagnostics.',
          'Market collection connects to Hyperliquid Testnet. The system runs in Paper mode with live and automatic execution disabled. Keep account keys out of project files, logs and screenshots.',
        ],
      },
    ],
    restartTitle: 'Restart the local service',
    restartIntro: 'Open PowerShell 7 and change to your installation directory. The example uses C:\\ALBTSystem-V1. You can also press Ctrl+C in the original server terminal and run the start command again.',
    restartDone: 'When the server listens on 127.0.0.1:9058, open http://127.0.0.1:9058 in the browser address bar and keep the server terminal open. If you updated the source and still need to build the frontend, first run npm.cmd --prefix frontend run build.',
  },
}
