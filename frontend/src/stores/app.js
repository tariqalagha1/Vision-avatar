/**
 * App store — simplified for web (no Electron login modal).
 * Replaces: src/renderer/src/stores/app.js
 */

import { defineStore } from 'pinia'

export const useAppStore = defineStore('app', {
  state: () => ({
    showAppLogin: false,
  }),
  actions: {
    setShowAppLogin(show) {
      this.showAppLogin = show
    },
  },
})
