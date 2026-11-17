export const chartContextEn = {
  noInstrument: 'No instrument selected', spot: 'Spot', perpetual: 'Perpetual',
  market: 'Market view', replay: 'Historical replay', dataTime: 'Candle time',
  state: { loading: 'Loading', failed: 'Data request or feed failed', noCoverage: 'No coverage', stale: 'Stale data', ready: 'Data available', idle: 'Waiting for data' },
  gaps: '{count} missing bars',
  details: 'Evidence and data', close: 'Close sidebar', data: 'Chart data', instrument: 'Instrument ID',
  candles: 'Candles shown', window: 'Candle time range', lastCandle: 'Latest candle', closed: 'Closed',
  observation: 'Observation time', missing: 'Missing bars', noEvidence: 'No evidence in the enabled layers at this point.',
}

export const chartContextZh: typeof chartContextEn = {
  noInstrument: '未选择品种', spot: '现货', perpetual: '永续',
  market: '行情观察', replay: '历史回放', dataTime: 'K 线时间',
  state: { loading: '加载中', failed: '数据请求或采集失败', noCoverage: '无数据覆盖', stale: '数据陈旧', ready: '数据可用', idle: '等待数据' },
  gaps: '缺失 {count} 根',
  details: '证据与数据', close: '关闭侧栏', data: '图表数据', instrument: '完整品种 ID',
  candles: '已显示 K 线', window: 'K 线时间范围', lastCandle: '最后一根 K 线', closed: '已收盘',
  observation: '观测时间', missing: '缺失根数', noEvidence: '当前位置的已启用图层暂无证据。',
}
