export const replayEn = {
  pickCandle: 'Choose replay candle', anchorTime: 'Closed candle (UTC)', openAnchor: 'Replay from selected candle',
  anchorMissing: 'The selected candle is no longer available in the closed cache. Return to the chart and select again.',
  exportCase: 'Export candidate JSON',
  title: 'Historical replay', live: 'Market charts', start: 'Start new replay', previous: 'Previous bar',
  next: 'Next bar', play: 'Play', pause: 'Pause', speed: 'Playback speed', seek: 'Seek replay',
  progress: '{step} of {total} bars', clock: 'Simulated observation time',
  expired: 'Replay session expired. Start a new replay.', error: 'Could not load this replay step.',
  initial: 'Start with up to 500 closed candles from the local cache.',
  ready: 'Ready. Step or play to reveal the first bar.', empty: 'No closed candles available for this selection.',
}
export const replayZh: typeof replayEn = {
  pickCandle: '选择回放 K 线', anchorTime: '已收盘 K 线（UTC）', openAnchor: '从所选 K 线回放',
  anchorMissing: '所选 K 线已不在收盘缓存中，请返回行情图重新选择。',
  exportCase: '导出候选 JSON',
  title: '历史回放', live: '行情图表', start: '开始新回放', previous: '上一根',
  next: '下一根', play: '播放', pause: '暂停', speed: '播放速度', seek: '跳转回放进度',
  progress: '第 {step} / {total} 根', clock: '模拟观测时间',
  expired: '回放会话已过期，请开始新回放。', error: '读取回放进度失败。',
  initial: '从本机缓存的最多 500 根已收盘 K 线开始。',
  ready: '已就绪。单步或播放以显示第一根。', empty: '该品种和周期暂无已收盘 K 线。',
}
