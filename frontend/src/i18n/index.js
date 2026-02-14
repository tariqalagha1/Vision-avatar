/**
 * i18n configuration — English and Arabic (RTL).
 * Default language: English.
 */

import { createI18n } from 'vue-i18n'
import en from './config/en'
import ar from './config/ar'

const messages = { en, ar }

const savedLanguage = localStorage.getItem('language')

const i18n = createI18n({
  legacy: false,
  globalInjection: true,
  locale: savedLanguage || 'en',
  fallbackLocale: 'en',
  messages,
})

export default i18n
