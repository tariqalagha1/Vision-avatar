<script setup>
/**
 * Root App component — migrated from Electron to web.
 * Supports English and Arabic (RTL).
 */
import MenuLIst from '@/components/menuLIst.vue'
import { handleShowMenu } from '@/utils/index.js'
import AppHeader from '@/components/AppHeader.vue'
import Agreement from '@/components/agreement.vue'
import { watch, ref, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useHomeStore } from '@/stores/home.js'
import { useUserStore } from '@/stores/user.js'
import { useI18n } from 'vue-i18n'
import { getContext, saveContext } from '@/api/index.js'
import { agreementKey, lang_ } from '@/utils/const.js'

const { locale } = useI18n()
const unRoute = useRoute()
const home = useHomeStore()
const userStore = useUserStore()
const isShowMenu = ref(false)

// Auth pages don't show the app shell
const isAuthPage = computed(() => {
  return ['/login', '/register'].includes(unRoute.path)
})

watch(
  () => unRoute.path,
  (newPath) => {
    isShowMenu.value = handleShowMenu(newPath)
  }
)

onMounted(() => {
  const language = localStorage.getItem('language')
  if (language && language !== 'null' && (language === 'en' || language === 'ar')) {
    locale.value = language
    home.setLanguage(language)
  } else {
    // Default to English
    locale.value = 'en'
    home.setLanguage('en')
  }

  // Apply RTL direction
  document.documentElement.dir = locale.value === 'ar' ? 'rtl' : 'ltr'
  document.documentElement.lang = locale.value

  saveContextLocal(home.homeState.language)
  getContextLocal()

  // Restore user session if token exists
  if (userStore.token) {
    userStore.fetchMe()
  }
})

const saveContextLocal = async (lang) => {
  try {
    await saveContext(lang_, lang)
  } catch (error) {
    console.log(error)
  }
}

const getContextLocal = async () => {
  try {
    const res = await getContext(agreementKey)
    if (res && res.val === 'true') {
      home.setIsAgree(true)
      home.setAgreementVisible(false)
    } else {
      home.setIsAgree(false)
      home.setAgreementVisible(true)
    }
  } catch (error) {
    console.log(error)
  }
}
</script>

<template>
  <div class="content-box" v-if="!isAuthPage">
    <AppHeader v-if="!isShowMenu" />
    <MenuLIst v-if="!isShowMenu" />
    <div class="router-content-box" :style="!isShowMenu ? 'margin-left: 76px;margin-top: 60px;' : ''">
      <router-view v-slot="{ Component, route }">
        <component :is="Component" :key="route.path" />
      </router-view>
    </div>
    <Agreement v-model="home.homeState.agreementVisible" />
  </div>
  <div v-else>
    <router-view />
  </div>
</template>

<style lang="less" scoped>
.content-box {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: row;

  .router-content-box {
    width: 100%;
  }
}

::-webkit-scrollbar {
  width: 10px;
}

::-webkit-scrollbar-track {
  background-color: #f1f1f1;
}

::-webkit-scrollbar-thumb {
  background-color: #d3d3d3;
  border-radius: 5px;
}
</style>
