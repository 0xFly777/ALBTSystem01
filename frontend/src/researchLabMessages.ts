export const researchLabEn = {
  title: 'Offline experiment',
  instructions: 'Use a case archive backup and its experiment configuration JSON. Both files are processed in this browser.',
  archive: 'Frozen archive backup', configuration: 'Experiment configuration',
  run: 'Run experiment', running: 'Checking inputs and calculating period statistics…',
  invalid: 'Could not run the experiment. Check both JSON formats, UTC bounds and file sizes.',
  archiveHash: 'Archive SHA-256', configHash: 'Configuration SHA-256',
  counts: '{total} archived snapshots · {filtered} match the filters',
  download: 'Export experiment report JSON', samples: 'Included snapshot IDs',
  registry: {
    title: 'Local run registry', import: 'Import an experiment report JSON', empty: 'No registered runs yet.',
    imported: 'Report registered in this browser.', duplicate: 'This report is already registered.',
    conflict: 'A different file has the same report version and input fingerprints. The registered report and conclusion were kept.',
    saved: 'Research conclusion saved.', invalid: 'Invalid or unsupported experiment report.',
    storage: 'Could not read or save the local run registry.', samples: '{count} samples',
    viewOriginal: 'View original report JSON', exportOriginal: 'Export original report',
    conclusion: 'Research conclusion', save: 'Save conclusion',
  },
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
  registry: {
    title: '本地运行登记', import: '导入实验报告 JSON', empty: '暂无已登记的运行。',
    imported: '报告已登记到当前浏览器。', duplicate: '此报告已登记。',
    conflict: '报告版本和输入指纹相同，但文件内容不同。已保留登记的原报告和研究结论。',
    saved: '研究结论已保存。', invalid: '实验报告无效或版本不受支持。',
    storage: '无法读取或保存本地运行登记。', samples: '{count} 条样本',
    viewOriginal: '查看原始报告 JSON', exportOriginal: '原样导出报告',
    conclusion: '研究结论', save: '保存结论',
  },
}
