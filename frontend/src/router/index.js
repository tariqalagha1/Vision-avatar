/**
 * Vue Router — migrated from hash history to web history for SaaS.
 * Added auth guard and login route.
 * Replaces: src/renderer/src/router/index.js
 */

import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'root',
      redirect: '/home',
    },
    {
      path: '/home',
      name: 'home',
      component: () => import('@/views/home/index.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/video/edit',
      name: 'videoEdit',
      component: () => import('@/views/video-edit/VideoEditView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/account',
      name: 'account',
      component: () => import('@/views/account/index.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/auth/LoginView.vue'),
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('@/views/auth/RegisterView.vue'),
    },
  ],
})

// Navigation guard — redirect to login if not authenticated
router.beforeEach((to, from, next) => {
  const userStore = useUserStore()

  if (to.meta.requiresAuth && !userStore.isLogined) {
    next({ name: 'login', query: { redirect: to.fullPath } })
  } else if ((to.name === 'login' || to.name === 'register') && userStore.isLogined) {
    next({ name: 'home' })
  } else {
    next()
  }
})

export default router
