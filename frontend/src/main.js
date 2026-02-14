/**
 * Duix Avatar SaaS — Vue 3 Frontend Entry Point
 * Migrated from Electron renderer: src/renderer/src/main.js
 * Removed Electron dependencies, added standard web setup.
 */

import './assets/main.css'
import TDesign from 'tdesign-vue-next'
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import i18n from './i18n/index.js'

// TDesign global styles
import 'tdesign-vue-next/es/style/index.css'

createApp(App).use(router).use(createPinia()).use(TDesign).use(i18n).mount('#app')
