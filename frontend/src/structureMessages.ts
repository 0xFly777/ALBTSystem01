export const structureEn = {
  overlay: 'Show confirmed swing markers', overlayCount: '{count} confirmed swings', highShort: 'H', lowShort: 'L',
  title: 'Market structure', closed: 'Closed candles only', error: 'Could not read market structure.',
  empty: 'No cached instruments available yet.', evidence: '{count} consecutive candles · {rule}',
  bounds: 'Range bounds: {low} to {high}', swings: 'Confirmed swings', kind: 'Type', price: 'Price',
  open: 'Pivot candle open', confirmed: 'Confirmation available', high: 'Swing high', low: 'Swing low',
  state: { uptrend: 'Uptrend', downtrend: 'Downtrend', range: 'Range', unclear: 'Unclear', insufficient: 'Insufficient evidence' },
  reason: { higher_highs_lows: 'Higher highs and higher lows', lower_highs_lows: 'Lower highs and lower lows',
    contained_swings: 'Latest swing pair stays inside the previous range', mixed_swings: 'Mixed or expanding swings',
    need_swings: 'Confirmation requires two highs and two lows' },
}
export const structureZh: typeof structureEn = {
  overlay: '标注已确认波段', overlayCount: '{count} 个已确认波段', highShort: '高', lowShort: '低',
  title: '市场结构', closed: '仅使用已收盘 K 线', error: '读取市场结构失败。',
  empty: '暂无可分析的缓存品种。', evidence: '{count} 根连续 K 线 · {rule}',
  bounds: '区间边界：{low} 至 {high}', swings: '已确认波段', kind: '类型', price: '价格',
  open: '拐点开盘时间', confirmed: '确认可用时间', high: '波段高点', low: '波段低点',
  state: { uptrend: '上升趋势', downtrend: '下降趋势', range: '区间', unclear: '结构未明', insufficient: '证据不足' },
  reason: { higher_highs_lows: '高点与低点均抬升', lower_highs_lows: '高点与低点均下移',
    contained_swings: '最新高低点仍在前一组边界内', mixed_swings: '高低点方向不一致或区间扩张',
    need_swings: '判定需要两个已确认高点和两个已确认低点' },
}
