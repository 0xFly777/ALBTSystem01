import { describe, expect, it } from 'vitest'
import { i18n, messages, preferredLanguage } from './i18n'
import { modules, readRoute, sections } from './routes'

function keys(value: Record<string, unknown>, prefix = ''): string[] {
  return Object.entries(value).flatMap(([name, child]) => {
    const key = prefix + name
    if (typeof child === 'string') {
      expect(child.trim(), key).not.toBe('')
      return [key]
    }
    return keys(child as Record<string, unknown>, key + '.')
  })
}

describe('bilingual UI', () => {
  it('has matching, nonempty locale keys and translations for every route', () => {
    expect(keys(messages.en).sort()).toEqual(keys(messages['zh-CN']).sort())
    expect(Object.keys(messages.en.modules)).toEqual(Object.keys(modules))
    expect(Object.keys(messages.en.sections)).toEqual(Object.keys(sections))
  })

  it('changes labels when locale is switched and detects Chinese system language', () => {
    expect(preferredLanguage('zh-Hans-CN')).toBe('zh-CN')
    expect(preferredLanguage('en-US')).toBe('en')
    i18n.global.locale.value = 'zh-CN'
    expect(i18n.global.t('modules.settings')).toBe('系统设置')
    i18n.global.locale.value = 'en'
    expect(i18n.global.t('modules.settings')).toBe('System Settings')
  })

  it('reads settings routes and rejects unknown modules', () => {
    expect(readRoute('#/settings/diagnostics')).toEqual({ module: 'settings', section: 'diagnostics' })
    expect(readRoute('#/settings/missing')).toEqual({ module: 'settings', section: 'language' })
    expect(readRoute('#/unknown')).toBeNull()
  })
})
