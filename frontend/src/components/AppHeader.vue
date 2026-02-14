<template>
  <div class="header">
    <div class="header-left">
      <img class="logo" src="@/assets/images/icons/logo.png" alt="logo" />
    </div>
    <div class="header-right">
      <!-- Settings dropdown -->
      <t-dropdown :maxColumnWidth="120" :min-column-width="88" placement="bottom-right"
        @click="action.clickHandler">
        <div class="header-right-item" style="width: 70px">
          <img src="@/assets/images/icons/setting.svg" alt="setting" />
          <div class="header-right-item-text">{{ $t('common.setting.title') }}</div>
        </div>
        <t-dropdown-menu>
          <t-dropdown-item :value="item.value" v-for="(item, index) in state.menuList" :key="index + 'menuList'"
            class="dropdown-box">
            <div class="language-switch-box">
              <span>{{ item.content }}</span>
              <img v-if="item.value === 'languageSwitch'" src="@/assets/images/icons/switch.svg" alt="switch"
                class="language-switch" />
            </div>

            <t-dropdown-menu v-if="item.children">
              <t-dropdown-item v-for="(itemChildren, indexChildren) in item.children"
                :key="indexChildren + 'itemChildren'" :value="itemChildren.value"
                :class="itemChildren.value === home.homeState.language ? 'language-active' : ''">{{ itemChildren.content
                }}</t-dropdown-item>
            </t-dropdown-menu>
          </t-dropdown-item>
        </t-dropdown-menu>
      </t-dropdown>

      <!-- User menu (new for SaaS) -->
      <t-dropdown placement="bottom-right" @click="action.userMenuHandler">
        <div class="header-right-item user-avatar">
          <t-avatar size="28px">{{ userStore.userInfo?.username?.charAt(0)?.toUpperCase() || 'U' }}</t-avatar>
        </div>
        <t-dropdown-menu>
          <t-dropdown-item value="profile">{{ $t('common.auth.profileText') }}</t-dropdown-item>
          <t-dropdown-item value="logout">{{ $t('common.auth.logoutText') }}</t-dropdown-item>
        </t-dropdown-menu>
      </t-dropdown>
    </div>
  </div>
</template>

<script setup>
/**
 * AppHeader — migrated from Electron to web.
 * Language options: English and Arabic (RTL).
 */
import { reactive, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useHomeStore } from '@/stores/home.js'
import { useUserStore } from '@/stores/user.js'
import { useI18n } from 'vue-i18n'
import { saveContext } from '@/api/index.js'
import { lang_ } from '@/utils/const.js'

const { locale, t } = useI18n()
const home = useHomeStore()
const userStore = useUserStore()
const router = useRouter()

const state = reactive({
  menuList: [
    {
      content: t('common.setting.tab.userAgreementText'),
      key: 'common.setting.tab.userAgreementText',
      value: 'agreement'
    },
    {
      content: t('common.setting.tab.languageSwitchText'),
      value: 'languageSwitch',
      key: 'common.setting.tab.languageSwitchText',
      children: [
        {
          content: 'English',
          key: 'common.setting.languageSwitch.languageEnText',
          value: 'en'
        },
        {
          content: 'العربية',
          key: 'common.setting.languageSwitch.languageArText',
          value: 'ar'
        }
      ]
    }
  ]
})

watch(locale, () => {
  state.menuList.forEach((el) => {
    el.content = t(el.key)
    if (el.children) el.children.forEach((item) => (item.content = t(item.key)))
  })
  // Apply RTL direction when Arabic is selected
  document.documentElement.dir = locale.value === 'ar' ? 'rtl' : 'ltr'
  document.documentElement.lang = locale.value
})

const action = {
  clickHandler({ value }) {
    if (value === 'agreement') {
      home.setAgreementVisible(true)
    } else {
      if (value === 'languageSwitch') return
      window.localStorage.setItem('language', value)
      locale.value = value
      saveContextLocal(value)
      home.setLanguage(value)
    }
  },
  userMenuHandler({ value }) {
    if (value === 'logout') {
      userStore.logout()
      router.push('/login')
    } else if (value === 'profile') {
      router.push('/account')
    }
  }
}

const saveContextLocal = async (lang) => {
  try {
    await saveContext(lang_, lang)
  } catch (error) {
    console.log(error)
  }
}
</script>

<style>
.dropdown-box .t-icon-chevron-right {
  display: none !important;
}

.language-active {
  color: #166aff !important;
}

.t-dropdown__item-text .language-switch {
  width: 16px;
  display: block;
  margin-left: 14px;
}
</style>

<style lang="less" scoped>
.language-switch-box {
  display: flex;
}

.header {
  width: 100%;
  height: 60px;
  padding: 12px 20px 12px 14px;
  display: flex;
  position: fixed;
  top: 0;
  left: 0;
  align-items: center;
  background-color: #fff;
  z-index: 999;
  box-shadow: inset 0px -1px 0px 0px #f2f2f4;

  &-left {
    width: 100%;
    flex: 1;
    height: 100%;

    .logo {
      width: 110px;
      height: 36px;
    }
  }

  &-right {
    display: flex;
    align-items: center;
    gap: 8px;

    .user-avatar {
      cursor: pointer;
      width: auto;
      padding: 0 4px;
    }

    &-item {
      width: 30px;
      height: 30px;
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 4px;
      cursor: pointer;

      &:hover {
        background-color: #f2f2f4;
      }

      &-text {
        font-family: PingFang SC, PingFang SC;
        font-weight: 400;
        font-size: 12px;
        color: #000000;
        line-height: 14px;
        text-align: left;
      }

      img {
        width: 20px;
        height: 20px;
      }
    }
  }
}
</style>
