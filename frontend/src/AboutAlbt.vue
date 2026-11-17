<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { aboutAlbt, aboutUpdated } from './aboutAlbt'

defineProps<{ version?: string }>()
const { locale } = useI18n()
const content = computed(() => aboutAlbt[locale.value === 'zh-CN' ? 'zh-CN' : 'en'])
</script>

<template>
  <section class="panel about-albt" aria-labelledby="about-albt-title">
    <header>
      <h2 id="about-albt-title">{{ content.title }}</h2>
      <span>{{ version ? content.release.replace('{version}', version) + ' · ' : '' }}{{ content.updated.replace('{date}', aboutUpdated) }}</span>
    </header>
    <p><strong>{{ content.stage }}</strong></p>
    <p>{{ content.intro }}</p>
    <nav :aria-label="content.title">
      <a href="#/market">{{ content.start }}</a>
      <a href="#/cases">{{ content.archive }}</a>
    </nav>
    <details v-for="section in content.sections" :key="section.title">
      <summary>{{ section.title }}</summary>
      <ul>
        <li v-for="item in section.items" :key="item">{{ item }}</li>
      </ul>
    </details>
  </section>
</template>

<style scoped>
.about-albt { grid-column: 1 / -1; padding: 16px; line-height: 1.65; }
header, nav { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px 16px; }
header { justify-content: space-between; }
header span { color: var(--muted); font-size: .85rem; }
h2 { margin: 0; font-size: 18px; }
p, nav { margin: 8px 0; }
a { color: var(--accent); text-decoration: underline; }
details { border-top: 1px solid var(--border); padding: 8px 0; }
summary { cursor: pointer; font-weight: 600; }
ul { margin: 6px 0 0; padding-inline-start: 1.4rem; }
li + li { margin-top: 5px; }
</style>
