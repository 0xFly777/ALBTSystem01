export function downloadJson(value: unknown, filename: string) {
  downloadJsonText(JSON.stringify(value, null, 2) + '\n', filename)
}

export function downloadJsonText(text: string, filename: string) {
  const blob = new Blob([text], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
