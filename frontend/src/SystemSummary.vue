<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { SystemInfo, SystemStatus } from './api'

defineProps<{
  info?: SystemInfo
  status?: SystemStatus
  health?: 'loading' | 'ok' | 'unavailable'
  modesOnly?: boolean
}>()
const { t, n } = useI18n()
</script>

<template>
  <dl class="summary">
    <div v-if="!modesOnly">
      <dt>{{ t('backend') }}</dt>
      <dd>{{ t(health === 'ok' ? 'healthy' : health === 'loading' ? 'connecting' : 'unavailable') }}</dd>
    </div>
    <div v-if="!modesOnly && info">
      <dt>{{ t('version') }}</dt><dd>{{ info.version }}</dd>
    </div>
    <template v-if="status">
      <template v-if="!modesOnly">
        <div><dt>{{ t('database') }}</dt><dd>{{ t(status.database === 'ok' ? 'healthy' : 'unavailable') }}</dd></div>
        <div><dt>{{ t('migration') }}</dt><dd>{{ n(status.migration_version) }}</dd></div>
        <div><dt>{{ t('providers') }}</dt><dd>{{ t('notConfigured') }}</dd></div>
        <div><dt>{{ t('credentials') }}</dt><dd>{{ t('notConfigured') }}</dd></div>
        <div><dt>{{ t('exchanges') }}</dt><dd>{{ n(status.exchange_connections.length) }}</dd></div>
      </template>
      <div><dt>{{ t('mode') }}</dt><dd>{{ t('paper') }}</dd></div>
      <div><dt>{{ t('live') }}</dt><dd>{{ t(status.live_enabled ? 'enabled' : 'disabled') }}</dd></div>
      <div><dt>{{ t('auto') }}</dt><dd>{{ t(status.auto_execution_enabled ? 'enabled' : 'disabled') }}</dd></div>
    </template>
    <div v-else-if="modesOnly"><dt>{{ t('mode') }}</dt><dd>{{ t('unavailable') }}</dd></div>
  </dl>
</template>
