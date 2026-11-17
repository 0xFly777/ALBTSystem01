<script setup lang="ts">
import { ref, watch } from 'vue'
import { Button, Tag } from 'ant-design-vue'
import ProLayout from '@ant-design-vue/pro-layout'
import { Menu } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { modules, type Module } from './routes'

const props = defineProps<{ active: Module; dark: boolean; connection: string; healthy: boolean; paper: boolean }>()
const { t } = useI18n()
const collapsed = ref(false)
const groups = [
  { name: 'markets', pages: ['dashboard', 'market', 'trading'] },
  { name: 'research', pages: ['priceAction', 'strategies', 'backtests', 'cases', 'lab', 'intelligence'] },
  { name: 'system', pages: ['risk', 'settings', 'usage'] },
] satisfies { name: string; pages: Module[] }[]

function openPage() {
  if (window.matchMedia('(max-width: 767px)').matches) collapsed.value = true
}

function navigate(event: MouseEvent, page: Module) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
  event.preventDefault()
  window.location.hash = page === 'settings' ? '/settings/language' : '/' + page
  openPage()
}

watch(() => props.active, openPage, { immediate: true })
</script>

<template>
  <div class="terminal-shell">
  <ProLayout
    layout="side" content-width="Fluid" :sider-width="200" :header-height="52"
    :nav-theme="dark ? 'dark' : 'light'" :header-theme="dark ? 'dark' : 'light'"
    :disable-content-margin="true" :collapsed-button-render="false" :collapsed="collapsed" :menu-data="[]"
    @collapse="collapsed = Boolean($event)"
  >
    <template #menuHeaderRender>
      <a class="terminal-brand" href="#/dashboard" :aria-label="t('modules.dashboard')" @click="navigate($event, 'dashboard')">
        <img src="/brand/logo.png" width="30" height="30" alt="" />
        <span>{{ t('app') }}</span>
      </a>
    </template>
    <template #menuContentRender>
      <nav class="terminal-nav" :aria-label="t('modulesLabel')">
        <div v-for="group in groups" :key="group.name" class="terminal-nav-group">
          <p>{{ t('workspace.group.' + group.name) }}</p>
          <a v-for="page in group.pages" :key="page" :href="page === 'settings' ? '#/settings/language' : '#/' + page"
            :class="{ selected: active === page }" :aria-label="t('modules.' + page)" :title="t('modules.' + page)"
            :aria-current="active === page ? 'page' : undefined" @click="navigate($event, page)">
            <component :is="modules[page]" aria-hidden="true" />
            <span>{{ t('modules.' + page) }}</span>
          </a>
        </div>
      </nav>
    </template>
    <template #headerRender>
      <header class="terminal-header">
        <Button type="text" class="header-nav-button" :aria-label="t('workspace.toggleNav')" @click="collapsed = !collapsed">
          <template #icon><Menu :size="18" aria-hidden="true" /></template>
        </Button>
        <strong class="header-page">{{ t('modules.' + active) }}</strong>
        <div class="header-status">
          <Tag :color="paper ? 'cyan' : undefined" v-if="paper">{{ t('paper') }}</Tag>
          <span class="terminal-status" role="status" :title="connection">
            <i :class="{ good: healthy }" aria-hidden="true"></i><span>{{ connection }}</span>
          </span>
        </div>
      </header>
    </template>
    <div class="workspace" :class="{ 'market-workspace': active === 'market' }">
      <h1>{{ t('modules.' + active) }}</h1>
      <slot />
    </div>
  </ProLayout>
  </div>
</template>
