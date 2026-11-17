export const researchLabEn = {
  title: 'Offline experiment',
  instructions: 'Use a case archive backup and its experiment configuration JSON. Both files are processed in this browser.',
  archive: 'Frozen archive backup', configuration: 'Experiment configuration',
  run: 'Run experiment', running: 'Checking inputs and calculating period statistics…',
  invalid: 'Could not run the experiment. Check both JSON formats, UTC bounds and file sizes.',
  archiveHash: 'Archive SHA-256', configHash: 'Configuration SHA-256',
  counts: '{total} archived snapshots · {filtered} match the filters',
  download: 'Export experiment report JSON', samples: 'Included snapshot IDs',
}

export const researchLabZh: typeof researchLabEn = {
  title: '离线实验台',
  instructions: '请选择案例归档备份及其对应的实验配置 JSON。两份文件都在当前浏览器内处理。',
  archive: '冻结归档备份', configuration: '实验配置',
  run: '运行实验', running: '正在验证输入并计算分期统计…',
  invalid: '实验运行失败，请检查两份 JSON 的格式、UTC 边界和文件大小。',
  archiveHash: '归档 SHA-256', configHash: '配置 SHA-256',
  counts: '归档 {total} 条快照 · {filtered} 条符合筛选',
  download: '导出实验报告 JSON', samples: '纳入统计的快照标识',
}
