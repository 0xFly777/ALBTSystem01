<script setup lang="ts">
import { ref, watch } from 'vue'
import { Button } from 'ant-design-vue'
import { ChevronDown, RefreshCw, Save } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { type Appearance, type Config, type Language, type OutputLanguage, type SystemInfo, type SystemStatus } from './api'
import { preferredLanguage } from './i18n'
import { sections, type Section } from './routes'
import SystemSummary from './SystemSummary.vue'

const props = defineProps<{
  section: Section
  config?: Config
  info?: SystemInfo
  status?: SystemStatus
  health: 'loading' | 'ok' | 'unavailable'
  loading: boolean
  save: (values: Partial<Config>) => Promise<void>
}>()
const emit = defineEmits<{ refresh: []; previewTheme: [theme: Appearance] }>()
const { t, locale } = useI18n()
const interfaceLanguage = ref<Language>(preferredLanguage(locale.value))
const aiLanguage = ref<OutputLanguage>('follow')
const appearance = ref<Appearance>('dark')
const saving = ref(false)
const feedback = ref<'saved' | 'saveError'>()
const languages: Language[] = ['zh-CN', 'en']
const outputLanguages: OutputLanguage[] = ['follow', ...languages]
const themes: Appearance[] = ['system', 'light', 'dark']

watch(() => props.config, (config) => {
  if (!config) return
  interfaceLanguage.value = config.language ?? preferredLanguage(locale.value)
  aiLanguage.value = config.ai_output_language
  appearance.value = config.appearance
}, { immediate: true })
watch(() => props.section, () => { feedback.value = undefined })

async function submit() {
  if (saving.value || !props.config) return
  const section = props.section
  saving.value = true
  feedback.value = undefined
  try {
    const values = section === 'language'
      ? { language: interfaceLanguage.value, ai_output_language: aiLanguage.value }
      : { appearance: appearance.value }
    await props.save(values)
    if (props.section === section) feedback.value = 'saved'
  } catch {
    if (props.section === section) feedback.value = 'saveError'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="settings-layout">
    <nav class="panel settings-nav" :aria-label="t('settingsLabel')">
      <a
        v-for="(icon, key) in sections" :key="key" :href="'#/settings/' + key"
        :class="{ selected: section === key }" :aria-current="section === key ? 'page' : undefined"
      >
        <component :is="icon" aria-hidden="true" />
        {{ t('sections.' + key) }}
      </a>
    </nav>

    <section class="panel settings-panel" aria-labelledby="settings-heading">
      <div class="panel-heading">
        <h2 id="settings-heading"><component :is="sections[section]" aria-hidden="true" />{{ t('sections.' + section) }}</h2>
        <p v-if="section === 'language'">{{ t('languageDescription') }}</p>
        <p v-else-if="section === 'appearance'">{{ t('appearanceHelp') }}</p>
      </div>

      <template v-if="section === 'language' || section === 'appearance'">
        <p v-if="loading" role="status">{{ t('loading') }}</p>
        <div v-else-if="!config">
          <p role="alert">{{ t('loadError') }}</p>
          <Button class="secondary" @click="emit('refresh')">{{ t('retry') }}</Button>
        </div>
        <form v-else @submit.prevent="submit">
          <template v-if="section === 'language'">
            <div class="form-row">
              <div class="field-copy">
                <label for="interface-language">{{ t('languageLabel') }}</label>
                <p id="interface-language-help">{{ t('languageHelp') }}</p>
              </div>
              <div class="select-wrap">
                <select
                  id="interface-language" v-model="interfaceLanguage" :disabled="saving"
                  aria-describedby="interface-language-help" @change="locale = interfaceLanguage"
                >
                  <option v-for="language in languages" :key="language" :value="language" :lang="language">{{ t('locale.' + language) }}</option>
                </select>
                <ChevronDown aria-hidden="true" />
              </div>
            </div>
            <div class="form-row">
              <div class="field-copy">
                <label for="ai-language">{{ t('aiLanguageLabel') }}</label>
                <p id="ai-language-help">{{ t('aiLanguageHelp') }}</p>
              </div>
              <div class="select-wrap">
                <select id="ai-language" v-model="aiLanguage" :disabled="saving" aria-describedby="ai-language-help">
                  <option v-for="language in outputLanguages" :key="language" :value="language">{{ t('locale.' + language) }}</option>
                </select>
                <ChevronDown aria-hidden="true" />
              </div>
            </div>
          </template>
          <div v-else class="form-row">
            <div class="field-copy">
              <label for="appearance">{{ t('appearanceLabel') }}</label>
              <p id="appearance-help">{{ t('themeHelp') }}</p>
            </div>
            <div class="select-wrap">
              <select
                id="appearance" v-model="appearance" :disabled="saving"
                aria-describedby="appearance-help" @change="emit('previewTheme', appearance)"
              >
                <option v-for="choice in themes" :key="choice" :value="choice">{{ t('theme.' + choice) }}</option>
              </select>
              <ChevronDown aria-hidden="true" />
            </div>
          </div>
          <div class="form-actions">
            <span v-if="feedback" role="status" :class="{ error: feedback === 'saveError' }">{{ t(feedback) }}</span>
            <Button type="primary" html-type="submit" :loading="saving">
              <template #icon><Save aria-hidden="true" /></template>{{ t(saving ? 'saving' : 'save') }}
            </Button>
          </div>
        </form>
      </template>

      <template v-else-if="section === 'diagnostics' || section === 'modes'">
        <SystemSummary :status="status" :info="info" :health="health" :modes-only="section === 'modes'" />
        <Button v-if="section === 'diagnostics'" class="secondary" :loading="loading" @click="emit('refresh')">
          <template #icon><RefreshCw aria-hidden="true" /></template>{{ t('refresh') }}
        </Button>
      </template>

      <p v-else class="empty">{{ t('sectionEmpty.' + section) }}</p>
    </section>
  </div>
</template>
