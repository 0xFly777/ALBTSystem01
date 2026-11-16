<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, onUnmounted, ref, watchEffect } from 'vue'
import { Layers, Menu, Monitor, X } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { createSystemApi, type Appearance, type Config, type SystemInfo, type SystemStatus } from './api'
import { modules, readRoute } from './routes'
import SettingsPanel from './SettingsPanel.vue'
import SystemSummary from './SystemSummary.vue'
import { detachedChartHash, readDetachedChart, type ChartSelection } from './chartRoute'

const MarketTerminal = defineAsyncComponent(() => import('./MarketTerminal.vue'))
const StructurePanel = defineAsyncComponent(() => import('./StructurePanel.vue'))
const { t, locale } = useI18n()
const api = createSystemApi()
const route = ref(readRoute(window.location.hash))
const detached = ref(readDetachedChart(window.location.hash))
const active = computed(() => route.value ?? { module: 'settings', section: 'language' } as const)
const menuOpen = ref(false)
const config = ref<Config>()
const info = ref<SystemInfo>()
const status = ref<SystemStatus>()
const health = ref<'loading' | 'ok' | 'unavailable'>('loading')
const connectionLabel = computed(() => {
  const keys = { ok: 'connected', loading: 'connecting', unavailable: 'disconnected' } as const
  return t(keys[health.value])
})
const loading = ref(true)
const theme = ref<Appearance>('dark')
const systemDark = window.matchMedia('(prefers-color-scheme: dark)')

function applyTheme() {
  document.documentElement.dataset.theme = theme.value === 'system'
    ? (systemDark.matches ? 'dark' : 'light')
    : theme.value
}

watchEffect(applyTheme)
watchEffect(() => { document.documentElement.lang = locale.value })

function syncRoute() {
  route.value = readRoute(window.location.hash)
  detached.value = readDetachedChart(window.location.hash)
  menuOpen.value = false
}

function changeDetached(selection: ChartSelection) {
  detached.value = selection
  window.history.replaceState(null, '', detachedChartHash(selection))
}

async function refresh() {
  loading.value = true
  await Promise.all([
    api.health().then(() => { health.value = 'ok' }, () => { health.value = 'unavailable' }),
    api.config().then((result) => {
      config.value = result
      if (result.language) {
        locale.value = result.language
        if (!route.value) route.value = { module: 'dashboard', section: 'language' }
      }
      theme.value = result.appearance
    }, () => { config.value = undefined }),
    api.info().then((result) => { info.value = result }, () => { info.value = undefined }),
    api.status().then((result) => { status.value = result }, () => { status.value = undefined }),
  ])
  loading.value = false
}

async function save(values: Partial<Config>) {
  const result = await api.save(values)
  config.value = result
  theme.value = result.appearance
}

onMounted(() => {
  window.addEventListener('hashchange', syncRoute)
  systemDark.addEventListener('change', applyTheme)
  void refresh()
})
onUnmounted(() => {
  window.removeEventListener('hashchange', syncRoute)
  systemDark.removeEventListener('change', applyTheme)
})
</script>

<template>
  <MarketTerminal v-if="detached" :detached="detached" @selection="changeDetached" />
  <div v-else class="shell">
    <header class="topbar">
      <div class="brand">
        <button class="menu-toggle" type="button" :aria-label="t('modulesLabel')" :aria-expanded="menuOpen" @click="menuOpen = !menuOpen">
          <component :is="menuOpen ? X : Menu" aria-hidden="true" />
        </button>
        <img src="/brand/logo.png" width="36" height="36" alt="" />
        <span>{{ t('app') }}</span>
      </div>
      <div class="toolbar">
        <Monitor class="connection-icon" aria-hidden="true" />
        <span class="connection" :class="{ offline: health !== 'ok' }" :title="connectionLabel" role="status">
          <span class="dot" aria-hidden="true" />
          <span class="connection-label">{{ connectionLabel }}</span>
        </span>
        <span v-if="status?.mode === 'PAPER'" class="mode-badge"><Layers aria-hidden="true" />{{ t('paper') }}</span>
      </div>
    </header>

    <aside class="sidebar" :class="{ open: menuOpen }">
      <nav :aria-label="t('modulesLabel')">
        <a
          v-for="(icon, key) in modules" :key="key"
          :href="key === 'settings' ? '#/settings/language' : '#/' + key"
          :class="{ selected: active.module === key }"
          :aria-current="active.module === key ? 'page' : undefined"
          @click="menuOpen = false"
        >
          <component :is="icon" aria-hidden="true" />
          {{ t('modules.' + key) }}
        </a>
      </nav>
    </aside>

    <main class="workspace">
      <h1>{{ t('modules.' + active.module) }}</h1>
      <SettingsPanel
        v-if="active.module === 'settings'"
        :section="active.section" :config="config" :info="info" :status="status"
        :health="health" :loading="loading" :save="save" @refresh="refresh" @preview-theme="theme = $event"
      />
      <MarketTerminal v-else-if="active.module === 'market'" />
      <StructurePanel v-else-if="active.module === 'priceAction'" />
      <section v-else class="panel module-panel">
        <SystemSummary v-if="active.module === 'dashboard'" :status="status" :info="info" :health="health" />
        <p v-else>{{ t('moduleEmpty.' + active.module) }}</p>
      </section>
    </main>
  </div>
</template>
