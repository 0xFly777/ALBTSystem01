import { createApp } from 'vue'
import App from './App.vue'
import { i18n } from './i18n'
import 'ant-design-vue/dist/reset.css'
import '@ant-design-vue/pro-layout/dist/style.css'
import './styles.css'

createApp(App).use(i18n).mount('#app')
