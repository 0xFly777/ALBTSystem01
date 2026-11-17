export const casesEn = {
  import: 'Import case or backup JSON', instrument: 'Instrument', interval: 'Interval', pattern: 'Pattern', result: 'Result',
  open: 'Candidate candle', all: 'All', empty: 'Import a replay case to start the archive.',
  noMatches: 'No cases match the filters.', storageError: 'Could not read or save the local case archive.',
  importReport: '{added} new cases · {rejected} rejected files · {conflicts} local annotations kept after conflicts.',
  backup: 'Export archive backup', tagFilter: 'Match all selected tags ({count})', clearTags: 'Clear tag filters',
  statistics: {
    title: 'Sample statistics', counts: '{count} cases · {pending} without an outcome',
    scope: 'Counts use the currently filtered replay snapshots. Two snapshots of the same candidate count separately.',
    download: 'Export statistics JSON', group: 'Pattern and result', metric: 'Score', mean: 'Mean', total: 'All filtered cases',
    signal_bar_quality: 'Signal bar quality', context_score: 'Context score',
  },
  details: 'Case details', close: 'Close details', evidence: 'Full structure evidence',
  outcomeCandle: 'Outcome candle and close', outcomeAvailable: 'Outcome available at',
  notes: 'Research notes', tags: 'Tags', tagsHint: 'Separate tags with commas',
  save: 'Save annotation', saved: 'Annotation saved.', annotationError: 'Could not read or save the annotation.',
  results: { pending: 'No result at this step', confirmed: 'Confirmed', invalidated: 'Invalidated', expired: 'Expired', failed_breakout: 'Failed breakout' },
  patterns: { breakout: 'Breakout', failed_breakout: 'Failed breakout', double_top: 'Double top', double_bottom: 'Double bottom', rising_wedge: 'Rising wedge', falling_wedge: 'Falling wedge', bull_flag: 'Bull flag', bear_flag: 'Bear flag' },
}

export const casesZh: typeof casesEn = {
  import: '导入案例或备份 JSON', instrument: '合约', interval: '周期', pattern: '形态', result: '结果',
  open: '候选 K 线', all: '全部', empty: '导入回放案例后即可查看归档。',
  noMatches: '没有符合筛选条件的案例。', storageError: '无法读取或保存本地案例。',
  importReport: '新增 {added} 条，拒绝 {rejected} 个文件，保留 {conflicts} 条有冲突的本地标注。',
  backup: '导出归档备份', tagFilter: '匹配全部所选标签（{count}）', clearTags: '清除标签筛选',
  statistics: {
    title: '样本统计', counts: '{count} 条样本 · {pending} 条无结果',
    scope: '统计当前筛选下的回放快照。同一候选在不同回放步归档时，各计一条。',
    download: '导出统计 JSON', group: '形态与结果', metric: '评分项', mean: '均值', total: '全部筛选样本',
    signal_bar_quality: '信号 K 线质量', context_score: '上下文评分',
  },
  details: '案例详情', close: '关闭详情', evidence: '完整结构证据',
  outcomeCandle: '结果 K 线与收盘价', outcomeAvailable: '结果首次可用时间',
  notes: '研究备注', tags: '标签', tagsHint: '用逗号分隔多个标签',
  save: '保存标注', saved: '标注已保存。', annotationError: '无法读取或保存标注。',
  results: { pending: '当前步无结果', confirmed: '已确认', invalidated: '已失效', expired: '已过期', failed_breakout: '失败突破' },
  patterns: { breakout: '突破', failed_breakout: '失败突破', double_top: '双顶', double_bottom: '双底', rising_wedge: '上升楔形', falling_wedge: '下降楔形', bull_flag: '多头旗形', bear_flag: '空头旗形' },
}
