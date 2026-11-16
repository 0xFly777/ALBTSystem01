<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { Star } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { MarketInstrument } from './api'
import { favorites, searchInstruments, toggleFavorite } from './instrumentDirectory'

const props = defineProps<{ modelValue: string; instruments: readonly MarketInstrument[] }>()
const emit = defineEmits<{ 'update:modelValue': [string] }>()
const { t } = useI18n()
const query = ref('')
const onlyFavorites = ref(false)
const limit = ref(40)
const panel = ref<HTMLDetailsElement>()
const input = ref<HTMLInputElement>()
const summary = ref<HTMLElement>()
const selected = computed(() => props.instruments.find((row) => row.symbol === props.modelValue))
const matches = computed(() => searchInstruments(props.instruments, query.value, favorites.value, onlyFavorites.value))

function label(row: MarketInstrument) {
  return (row.market === 'spot' ? row.base + '/' + row.quote : row.base) + ' · ' + t('marketFeed.kind.' + row.market)
}

function close() {
  if (panel.value) panel.value.open = false
  summary.value?.focus()
}

function choose(symbol: string) {
  emit('update:modelValue', symbol)
  close()
}

async function focusSearch() {
  if (!panel.value?.open) return
  await nextTick()
  input.value?.focus()
}
</script>

<template>
  <details ref="panel" class="instrument-picker" @toggle="focusSearch" @keydown.esc.prevent="close">
    <summary ref="summary" :aria-label="t('directory.select')">
      {{ selected ? label(selected) : modelValue || t('chartPane.instrument') }}
    </summary>
    <div class="instrument-panel">
      <label class="search">
        <span>{{ t('directory.search') }}</span>
        <input ref="input" v-model="query" type="search" @input="limit = 40"
          @keydown.enter.prevent="matches.length && choose(matches[0].symbol)" />
      </label>
      <label><input v-model="onlyFavorites" type="checkbox" @change="limit = 40" /> {{ t('directory.favorites') }}</label>
      <p v-if="!matches.length" role="status">{{ t('directory.noResults') }}</p>
      <ul>
        <li v-for="row in matches.slice(0, limit)" :key="row.symbol">
          <button type="button" class="symbol" :aria-current="row.symbol === modelValue ? 'true' : undefined" @click="choose(row.symbol)">
            {{ label(row) }} <small>{{ t('marketFeed.instrumentState.' + row.state) }}</small>
          </button>
          <button type="button" class="star" :aria-pressed="favorites.includes(row.symbol)"
            :aria-label="t('directory.favoriteFor', { symbol: label(row) })" @click="toggleFavorite(row.symbol)">
            <Star aria-hidden="true" />
          </button>
        </li>
      </ul>
      <button v-if="matches.length > limit" type="button" @click="limit += 40">{{ t('directory.more') }}</button>
    </div>
  </details>
</template>

<style scoped>
.instrument-picker { min-width: 0; max-width: 100%; font-size: .88rem; }
summary { cursor: pointer; padding: 5px 9px; border: 1px solid var(--control-border); border-radius: 6px; background: var(--surface-control); overflow-wrap: anywhere; }
.instrument-panel { position: absolute; z-index: 5; width: min(335px, calc(100vw - 52px)); max-height: min(315px, 42vh); overflow: auto; padding: 8px; background: var(--surface); border: 1px solid var(--border); border-radius: 6px; box-shadow: 0 5px 15px #0003; }
.search { display: grid; gap: 3px; margin-bottom: 5px; }
input[type='search'] { width: 100%; color: inherit; font: inherit; background: var(--surface-control); border: 1px solid var(--control-border); border-radius: 4px; padding: 5px; }
ul { list-style: none; margin: 5px 0; padding: 0; }
li { display: flex; gap: 3px; }
button { text-align: left; background: var(--surface-control); border: 1px solid var(--border); border-radius: 5px; padding: 5px 7px; line-height: 1.25; }
button:hover, button[aria-current='true'] { background: var(--selected); }
.symbol { flex: 1; min-width: 0; overflow-wrap: anywhere; }
small { display: block; color: var(--muted); }
.star svg { width: 16px; height: 16px; }
.star[aria-pressed='true'] svg { fill: var(--accent); stroke: var(--accent); }
</style>
