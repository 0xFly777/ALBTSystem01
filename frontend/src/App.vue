<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, onUnmounted, ref, watchEffect } from 'vue'
import { ConfigProvider, theme as antTheme } from 'ant-design-vue'
import { useI18n } from 'vue-i18n'
import { createSystemApi, type Appearance, type Config, type SystemInfo, type SystemStatus } from './api'
import { readRoute } from './routes'
import SettingsPanel from './SettingsPanel.vue'
import WorkspaceShell from './WorkspaceShell.vue'
import WorkspaceOverview from './WorkspaceOverview.vue'
import ModuleStatus from './ModuleStatus.vue'
import { detachedChartHash, readDetachedChart, type ChartSelection } from './chartRoute'

const MarketTerminal = defineAsyncComponent(() => import('./MarketTerminal.vue'))
const EntryBacktest = defineAsyncComponent(() => import('./EntryBacktest.vue'))
const ResearchLab = defineAsyncComponent(() => import('./ResearchLab.vue'))
const CaseArchive = defineAsyncComponent(() => import('./CaseArchive.vue'))
const UsageCenter = defineAsyncComponent(() => import('./UsageCenter.vue'))
const StructurePanel = defineAsyncComponent(() => import('./StructurePanel.vue'))
const { t, locale } = useI18n()
const api = createSystemApi()
const route = ref(readRoute(window.location.hash))
const detached = ref(readDetachedChart(window.location.hash))
const active = computed(() => route.value ?? { module: 'settings', section: 'language' } as const)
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

const systemPrefersDark = ref(systemDark.matches)
const dark = computed(() => theme.value === 'system' ? systemPrefersDark.value : theme.value === 'dark')
const componentTheme = computed(() => ({
  algorithm: dark.value ? antTheme.darkAlgorithm : antTheme.defaultAlgorithm,
  token: {
    colorPrimary: dark.value ? '#43c7a0' : '#087d66',
    colorBgLayout: dark.value ? '#0d131c' : '#eef2f6',
    colorBgContainer: dark.value ? '#151e2a' : '#ffffff',
    fontFamily: 'Inter, Segoe UI, Microsoft YaHei UI, system-ui, sans-serif',
    fontSize: 13,
    controlHeight: 32,
    borderRadius: 7,
  },
}))

function applyTheme() {
  systemPrefersDark.value = systemDark.matches
}

watchEffect(() => { document.documentElement.dataset.theme = dark.value ? 'dark' : 'light' })
watchEffect(() => { document.documentElement.lang = locale.value })

function syncRoute() {
  route.value = readRoute(window.location.hash)
  detached.value = readDetachedChart(window.location.hash)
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
  <ConfigProvider :theme="componentTheme" :wave="{ disabled: true }">
    <MarketTerminal v-if="detached" :detached="detached" @selection="changeDetached" />
    <WorkspaceShell v-else :active="active.module" :dark="dark" :connection="connectionLabel"
      :healthy="health === 'ok'" :paper="status?.mode === 'PAPER'">
      <SettingsPanel v-if="active.module === 'settings'"
        :section="active.section" :config="config" :info="info" :status="status"
        :health="health" :loading="loading" :save="save" @refresh="refresh" @preview-theme="theme = $event" />
      <MarketTerminal v-else-if="active.module === 'market'" />
      <EntryBacktest v-else-if="active.module === 'backtests'" />
      <ResearchLab v-else-if="active.module === 'lab'" />
      <CaseArchive v-else-if="active.module === 'cases'" />
      <UsageCenter v-else-if="active.module === 'usage'" :version="info?.version" />
      <StructurePanel v-else-if="active.module === 'priceAction'" />
      <WorkspaceOverview v-else-if="active.module === 'dashboard'" :status="status" :info="info" :health="health" />
      <ModuleStatus v-else :module="active.module" :status="status" />
    </WorkspaceShell>
  </ConfigProvider>
</template>
