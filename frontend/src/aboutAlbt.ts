export const aboutUpdated = '2026-11-17'

export const aboutAlbt = {
  'zh-CN': {
    title: '关于 ALBT',
    release: '开发版 {version}',
    stage: '当前阶段：价格行为研究与可复现离线实验',
    updated: '最近更新 {date}',
    intro: 'ALBTSystem 是本地运行的价格行为研究工作台。当前版本把 Hyperliquid Testnet 公共行情、收盘结构识别、逐根回放和可复查的案例放在同一套流程里。策略验证、AI 研究和交易执行是后续建设方向。',
    start: '打开行情终端',
    archive: '打开案例归档',
    sections: [
      {
        title: '设计思想与投资研究理念',
        items: [
          '先看市场背景，再看触发。用已确认波段判断趋势、区间或结构未明；再结合回调、关键价位和信号 K 线检查候选。成交量与技术指标用于补充观察。',
          '把发现候选、确认形态和评价结果分开。规则只使用当时可获得的已收盘数据。两项评分分别描述 K 线形态与候选上下文，单位是规则分数，不能用于推断胜率。',
          '同时保留成功、失败、无结果和不确定案例。先在一组样本里提出假设，再用不同时间段或未参与调参的样本检验。未来比较策略时，应明确手续费、滑点、资金费用与风险口径。',
          '优先使用可追溯的行情和规则证据。未来由确定性代码生成事实与计算结果，AI 用于解释和提出研究假设。策略、风控与执行分离，Paper、Testnet 与 Live 的账户、凭据和环境分别管理。',
        ],
      },
      {
        title: '板块能力与后续设想',
        items: [
          '交易总览与系统设置 · 查看本地连接、系统状态和安全模式，调整界面语言和外观。未来可加入研究任务与运行状态摘要。',
          '行情终端 · 提供测试网公开行情缓存、合约搜索、多图、指标、候选标注和逐根回放。行情收集由启动参数启用；回放使用会话开始时冻结的最多 500 根已收盘缓存，历史修订以本地留存为准。',
          '阿布价格行为 · 查看波段、趋势与区间证据。图表支持 H1/H2/L1/L2、突破与失败突破、双顶双底、楔形和旗形。形态与评分规则会按版本迭代。',
          '案例归档 · 导入回放 JSON，查看两项评分和已揭示结果，保存备注与标签、做筛选统计、备份与恢复。统计支持按快照和按候选计数、规则版本对照、UTC 日期筛选、研究期与验证期分组、可复现实验配置和固定窗口 MFE/MAE。',
          '研究实验室 · 用冻结的归档备份和实验配置运行离线分期统计，输出含输入 SHA-256、样本标识和规则版本的版本化报告。可在本地运行登记查看历史原报告并保存研究结论，也可用冻结行情并列运行 H2/L2 基线与严格变体。回测中心已支持冻结样本上的 H2/L2 双版本离线回测，支持研究期和验证期的费用后结果对照。策略中心仍提供状态入口。',
          'AI 智能分析、交易中心与风险中心 · 当前提供配置、状态或预留入口。未来 AI 可协助解释案例；模拟和实盘订单执行、自动交易及风控执行链仍待建设。',
        ],
      },
      {
        title: '当前版本最佳实践',
        items: [
          '在行情终端先固定合约与周期，检查数据来源、缓存和缺口。形成中的 K 线会变化，核对结构与评分时使用收盘后的证据。',
          '回放时从候选出现前开始逐根推进，记录首次可用时间、触发边界和规则版本。可分别在首次出现与结果揭示后导出快照，核对当时能知道什么。',
          '对照规则版本前，先固定合约、周期、形态和统计口径，核对两侧样本量、无结果数和可计算的 MFE/MAE 数量。给案例写下假设、失败条件和标签。比较不同候选时使用按候选统计，研究同一候选在不同回放步的变化时使用按快照统计。',
          'MFE/MAE 以候选 K 线收盘价为参考，使用之后连续 10 根已揭示的收盘 K 线。检查可计算样本数和窗口缺失原因；该指标描述价格路径。',
          '用整库备份保留案例、备注和标签，换浏览器或清理站点数据前先导出。数据与备份存放在项目仓库之外。',
        ],
      },
      {
        title: '改进方向与近期更新',
        items: [
          '下一步 · 对同一分期样本做手续费和滑点敏感性对照，核对两版结果在不同成本假设下的变化。',
          '2026-11-17 · 回测中心支持研究期和验证期，报告各版净期望和盈亏分布。',
          '2026-11-17 · 回测中心上线 H2/L2 最小离线回测，提供逐笔成交、通知和成本报告。',
          '2026-11-17 · 研究实验室新增 H2/L2 基线与严格重新准备变体的冻结行情对照。',
          '2026-11-17 · 研究实验室新增本地运行登记、人工结论及原样报告导出。',
          '2026-11-17 · 研究实验室上线离线实验台，可用冻结文件生成版本化分期报告。',
          '2026-11-17 · 完成案例归档阶段，可保存和交换实验配置，并在恢复同一归档后重算分期结果。',
          '2026-11-17 · 增加候选日期筛选和研究期、验证期对照。两期只纳入各自期末前已收盘的回放窗口。',
          '2026-11-17 · 案例归档新增规则版本筛选、并列对照和汇总 JSON。',
          '2026-11-17 · 案例统计支持按快照或按候选，按候选时优先选择后续连续 K 线最多的快照。',
          '后续 · 增加规则版本对照、样本外分组与可复现实验，之后逐步接入包含成本和执行假设的离线回测。',
          '2026-11-17 · 使用中心加入「关于 ALBT」，操作指南按分类展开。',
          '2026-11-17 · 案例归档支持备注、标签、备份恢复、分组汇总和固定 10 根 K 线的 MFE/MAE。',
          '2026-11-16 · 图表加入信号 K 线质量和候选上下文评分，使用中心上线，并修复外部链接打开本地首页时的 403。',
        ],
      },
    ],
  },
  en: {
    title: 'About ALBT',
    release: 'Development build {version}',
    stage: 'Current stage: price action research and reproducible offline experiments',
    updated: 'Updated {date}',
    intro: 'ALBTSystem is a local price action research workspace. The current build connects public Hyperliquid Testnet data, closed-candle structure, bar-by-bar replay and reviewable cases. Strategy validation, AI research and trade execution are planned.',
    start: 'Open Market Terminal',
    archive: 'Open Case Archive',
    sections: [
      {
        title: 'Design and investment research principles',
        items: [
          'Start with market context. Use confirmed swings to identify trend, range or unclear structure, then inspect the pullback, reference levels and signal candle. Volume and indicators supply supporting observations.',
          'Separate detection, confirmation and outcome review. Rules use closed data available at the time. Signal-bar and context scores describe their respective evidence and cannot establish win probability.',
          'Keep successful, failed, unresolved and uncertain cases. Form hypotheses on one sample and check them on another time period or held-out sample. Future comparisons should account for fees, slippage, funding and risk measures.',
          'Use traceable market data and rule evidence. Deterministic code supplies observations and calculations. Future AI research can explain evidence and propose hypotheses. Strategy, risk and execution have separate responsibilities, with isolated Paper, Testnet and Live environments.',
        ],
      },
      {
        title: 'Current modules and plans',
        items: [
          'Dashboard and System Settings show local connectivity, system and safety status, with language and appearance preferences. Future versions may summarize research and operational activity.',
          'Market Terminal provides public Testnet cache, instrument search, independent chart panes, indicators, candidate markers and bar-by-bar replay. Collection is opt-in and replay freezes up to 500 cached closed candles at session start using the revisions available locally.',
          'Price Action presents swings and trend or range evidence. Charts cover H1/H2/L1/L2, breakouts and failures, double turns, wedges and flags. Detection and scoring rules are versioned.',
          'Case Archive imports replay JSON and presents scores and visible outcomes. It supports notes, tags, filters, descriptive statistics, backup and restore. Statistics support two counting units, rule version comparison, UTC date filters, research and validation periods, reproducible experiment configurations, and fixed-window MFE/MAE.',
          'Research Lab runs offline period statistics from frozen archive and configuration files, producing reports with input SHA-256, included snapshot IDs and rule versions. The local registry keeps original reports and conclusions. Frozen candles can also be used to compare the H2/L2 baseline and strict variant. Backtest Center runs both H2/L2 versions on frozen samples and compares net results across research and validation periods. Strategy Center provides a status page.',
          'AI Intelligence, Trading Center and Risk Center expose configuration, status or reserved pages. AI case analysis, order execution, automation and execution risk controls are planned capabilities.',
        ],
      },
      {
        title: 'Best practices for this build',
        items: [
          'Fix the instrument and interval, then check the data source, cache and gaps. Use closed-candle evidence to verify structure and scores.',
          'In replay, start before the candidate and step through its first availability. Record the trigger boundary and rule version. Export at detection and after the outcome appears to compare what was knowable at each step.',
          'Fix the instrument, interval, pattern and counting unit before comparing rule versions. Check sample sizes, cases without outcomes and computable MFE/MAE counts. Record the hypothesis, failure conditions and tags. Use candidate counts to compare distinct candidates and snapshot counts to study how cases evolve across replay steps.',
          'MFE/MAE use the candidate close and the next 10 consecutive revealed closed candles. Check computable sample counts and missing-window reasons when comparing observed price paths.',
          'Export a full backup with cases, notes and tags before changing browsers or clearing site data. Store market data and backups outside the source repository.',
        ],
      },
      {
        title: 'Improvements and recent changes',
        items: [
          'Next: compare fee and slippage sensitivity across the same backtest periods.',
          '2026-11-17 · Added period backtests with net expectancy and win/flat/loss distributions.',
          '2026-11-17 · Added offline H2/L2 backtesting with fills, notices and costs.',
          '2026-11-17 · Added frozen-candle comparison for the H2/L2 baseline and strict rearm variant.',
          '2026-11-17 · Added a local run registry with research conclusions and original report export.',
          '2026-11-17 · Research Lab can generate a versioned period report from frozen input files.',
          '2026-11-17 · Completed the case archive milestone with portable experiment configurations and reproducible period summaries on the same archive.',
          '2026-11-17 · Added candidate date filters and research/validation comparisons with period-end candle cutoffs.',
          '2026-11-17 · Added rule version filters, side-by-side comparisons and comparison JSON.',
          '2026-11-17 · Added snapshot and candidate counting. Candidate mode prefers the most complete consecutive follow-up window.',
          'Later: compare rule versions, add held-out samples and reproducible experiments, and build offline backtests with explicit costs and execution assumptions.',
          '2026-11-17 · Added About ALBT and grouped guides in the Usage Center.',
          '2026-11-17 · Added case notes, tags, backup and restore, grouped statistics and 10-candle MFE/MAE.',
          '2026-11-16 · Added signal-bar and context scoring, launched the Usage Center and fixed the local home page opening from external links.',
        ],
      },
    ],
  },
}
