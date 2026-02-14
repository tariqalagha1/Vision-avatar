/**
 * User store — migrated from stub to full JWT auth.
 * Replaces: src/renderer/src/stores/user.js
 */

import { defineStore } from 'pinia'
import { login as loginApi, register as registerApi, getMe } from '@/api/index'

export const useUserStore = defineStore('user', {
  state: () => ({
    userInfo: JSON.parse(localStorage.getItem('userInfo') || '{}'),
    token: localStorage.getItem('token') || '',
    refreshToken: localStorage.getItem('refreshToken') || '',
  }),

  getters: {
    isLogined: (state) => !!state.token && !!state.userInfo?.id,
  },

  actions: {
    setToken(token, refreshToken) {
      this.token = token
      this.refreshToken = refreshToken
      localStorage.setItem('token', token)
      localStorage.setItem('refreshToken', refreshToken)
    },

    setUserInfo(userInfo) {
      this.userInfo = userInfo
      localStorage.setItem('userInfo', JSON.stringify(userInfo))
    },

    logout() {
      this.token = ''
      this.refreshToken = ''
      this.userInfo = {}
      localStorage.removeItem('token')
      localStorage.removeItem('refreshToken')
      localStorage.removeItem('userInfo')
    },

    async login(email, password) {
      const res = await loginApi(email, password)
      this.setToken(res.access_token, res.refresh_token)

      // Fetch user profile
      const user = await getMe()
      this.setUserInfo(user)
      return user
    },

    async register(email, username, password) {
      const user = await registerApi(email, username, password)
      // Auto-login after registration
      await this.login(email, password)
      return user
    },

    async fetchMe() {
      try {
        const user = await getMe()
        this.setUserInfo(user)
        return user
      } catch {
        this.logout()
        return null
      }
    },
  },
})
