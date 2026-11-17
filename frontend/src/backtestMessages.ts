export const entryBacktestEn = {
  title: 'Offline H2/L2 backtest',
  entryPolicy: 'Enter at the first later candle open at or after candidate availability. Entry notice follows the entry candle observation.',
  exitPolicy: 'Exit at the close of the tenth held candle in the same continuous segment. Exit notice waits for both fill observations. Skip candidates with an incomplete window.',
  costPolicy: 'Each candidate is an independent one-unit trade. Each fill applies 5 bps in fees and 2 bps of adverse slippage. Totals are in quote currency.',
  run: 'Run offline backtest', running: 'Calculating both backtests…',
  invalid: 'Could not run the backtest. Check the closed-candle replay case.',
  unavailable: 'Restart the local service to load the backtest endpoint.',
  download: 'Export backtest JSON', counts: '{candidates} candidates · {completed} completed · {skipped} skipped · {positive} with positive net P&L',
  pnl: 'Gross {gross} · fees {fees} · slippage {slippage} · net {net}',
  trades: 'Trade log', skipped: 'Skipped candidates', entry: 'Entry fill', exit: 'Exit fill', notice: 'Notice',
  net: 'Net P&L', reason: { no_eligible_entry: 'No eligible opening after candidate availability', incomplete_exit_window: 'Fewer than 10 remaining candles in the continuous segment' },
}

export const entryBacktestZh: typeof entryBacktestEn = {
  title: 'H2/L2 离线回测',
  entryPolicy: '在开盘时间不早于候选可用时间的首根后续 K 线入场。入场成交通知按该 K 线的观测时间记录。',
  exitPolicy: '在同一连续段内第 10 根持有 K 线收盘退出。退出通知等到两笔成交均可观测。窗口不足的候选会跳过。',
  costPolicy: '每个候选独立模拟 1 单位，每次成交计 5 基点手续费和 2 基点不利滑点。汇总以报价币计。',
  run: '运行离线回测', running: '正在计算两版回测…',
  invalid: '回测运行失败，请检查回放案例中的已收盘 K 线。',
  unavailable: '请重启本地服务以加载回测接口。',
  download: '导出回测 JSON', counts: '{candidates} 个候选 · {completed} 笔完成 · {skipped} 个跳过 · {positive} 笔净收益为正',
  pnl: '毛损益 {gross} · 手续费 {fees} · 滑点成本 {slippage} · 净损益 {net}',
  trades: '逐笔轨迹', skipped: '跳过的候选', entry: '入场成交', exit: '退出成交', notice: '通知',
  net: '净损益', reason: { no_eligible_entry: '候选可用后没有合格开盘价', incomplete_exit_window: '同一连续段内剩余 K 线不足 10 根' },
}
