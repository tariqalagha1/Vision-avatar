<script setup>
/**
 * Login page — new for SaaS version.
 */
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { MessagePlugin } from 'tdesign-vue-next'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const email = ref('')
const password = ref('')
const loading = ref(false)

const handleLogin = async () => {
  if (!email.value || !password.value) {
    MessagePlugin.warning('Please enter email and password')
    return
  }

  loading.value = true
  try {
    await userStore.login(email.value, password.value)
    const redirect = route.query.redirect || '/home'
    router.push(redirect)
    MessagePlugin.success('Login successful')
  } catch (error) {
    MessagePlugin.error(error.response?.data?.detail || 'Login failed')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-header">
        <h1>Vision Avatar</h1>
        <p>AI Avatar Cloning & Video Synthesis Platform</p>
      </div>

      <t-form @submit="handleLogin" class="login-form">
        <t-form-item label="Email">
          <t-input
            v-model="email"
            placeholder="Enter your email"
            type="email"
            size="large"
          />
        </t-form-item>

        <t-form-item label="Password">
          <t-input
            v-model="password"
            placeholder="Enter your password"
            type="password"
            size="large"
            @keyup.enter="handleLogin"
          />
        </t-form-item>

        <t-button
          theme="primary"
          block
          size="large"
          :loading="loading"
          @click="handleLogin"
        >
          Sign In
        </t-button>
      </t-form>

      <div class="login-footer">
        <span>Don't have an account?</span>
        <router-link to="/register">Sign Up</router-link>
      </div>
    </div>
  </div>
</template>

<style lang="less" scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-card {
  background: white;
  border-radius: 12px;
  padding: 48px 40px;
  width: 420px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}

.login-header {
  text-align: center;
  margin-bottom: 32px;

  h1 {
    font-size: 28px;
    font-weight: 700;
    color: #1a1a2e;
    margin-bottom: 8px;
  }

  p {
    color: #696f7a;
    font-size: 14px;
  }
}

.login-form {
  margin-bottom: 24px;
}

.login-footer {
  text-align: center;
  color: #696f7a;
  font-size: 14px;

  a {
    color: #3c73ff;
    margin-left: 4px;
    text-decoration: none;

    &:hover {
      text-decoration: underline;
    }
  }
}
</style>
