<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import CaseRuleTable from './CaseRuleTable.vue'
import type { compareCaseRules } from './caseRuleComparison'

defineProps<{
  ready: boolean
  versions: ReturnType<typeof compareCaseRules>
  unitLabel: string
}>()
defineEmits<{ download: [] }>()
const { t } = useI18n()
</script>

<template>
  <details class="rule-comparison">
    <summary>{{ t('cases.comparison.title') }} · {{ unitLabel }}</summary>
    <p v-if="!ready">{{ t('cases.comparison.scope') }}</p>
    <p v-else-if="versions.length < 2">{{ t('cases.comparison.needVersions') }}</p>
    <template v-else>
      <button type="button" @click="$emit('download')">{{ t('cases.comparison.download') }}</button>
      <CaseRuleTable :versions="versions" />
    </template>
  </details>
</template>

<style scoped>
.rule-comparison { margin-bottom: 14px; }
summary { cursor: pointer; font-weight: 600; }
p, button { margin: 8px 0; }
</style>
