<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { usageGuides } from './usageGuides'

const { locale } = useI18n()
const content = computed(() => usageGuides[locale.value === 'zh-CN' ? 'zh-CN' : 'en'])
const restartCommands = [
  'Set-Location C:\\ALBTSystem-V1',
  '.\\scripts\\stop.ps1',
  '.\\scripts\\start.ps1 -MarketData',
].join('\n')
</script>

<template>
  <div class="usage-grid">
    <section v-for="guide in content.guides" :key="guide.title" class="panel usage-guide">
      <h2>{{ guide.title }}</h2>
      <ol>
        <li v-for="step in guide.steps" :key="step">{{ step }}</li>
      </ol>
      <a :href="guide.route">{{ content.open }}</a>
    </section>
    <section class="panel usage-guide">
      <h2>{{ content.restartTitle }}</h2>
      <p>{{ content.restartIntro }}</p>
      <pre><code>{{ restartCommands }}</code></pre>
      <p>{{ content.restartDone }}</p>
    </section>
  </div>
</template>

<style scoped>
.usage-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 360px), 1fr));
  align-items: start;
  gap: 12px;
}
.usage-guide { padding: 16px; line-height: 1.6; }
.usage-guide h2 { margin: 0 0 8px; font-size: 16px; }
.usage-guide ol { margin: 8px 0; padding-inline-start: 1.4rem; }
.usage-guide li + li { margin-top: 6px; }
.usage-guide a { color: var(--accent); text-decoration: underline; }
.usage-guide pre { overflow-x: auto; margin: 10px 0; padding: 10px; border-radius: 6px; background: var(--surface-control); }
</style>
