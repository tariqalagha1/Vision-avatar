<script setup>
/**
 * Registration page — new for SaaS version.
 */
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { MessagePlugin } from 'tdesign-vue-next'

const router = useRouter()
const userStore = useUserStore()

const email = ref('')
const username = ref('')
const password = ref('')
const confirmPassword = ref('')
const loading = ref(false)

const handleRegister = async () => {
  if (!email.value || !username.value || !password.value) {
    MessagePlugin.warning('Please fill in all fields')
    return
  }

  if (password.value !== confirmPassword.value) {
    MessagePlugin.warning('Passwords do not match')
    return
  }

  if (password.value.length < 8) {
    MessagePlugin.warning('Password must be at least 8 characters')
    return
  }

  loading.value = true
  try {
    await userStore.register(email.value, username.value, password.value)
    router.push('/home')
    MessagePlugin.success('Registration successful')
  } catch (error) {
    MessagePlugin.error(error.response?.data?.detail || 'Registration failed')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="register-container">
    <div class="register-card">
      <div class="register-header">
        <h1>Create Account</h1>
        <p>Join Vision Avatar platform</p>
      </div>

      <t-form @submit="handleRegister" class="register-form">
        <t-form-item label="Email">
          <t-input
            v-model="email"
            placeholder="Enter your email"
            type="email"
            size="large"
          />
        </t-form-item>

        <t-form-item label="Username">
          <t-input
            v-model="username"
            placeholder="Choose a username"
            size="large"
          />
        </t-form-item>

        <t-form-item label="Password">
          <t-input
            v-model="password"
            placeholder="Create a password (min 8 chars)"
            type="password"
            size="large"
          />
        </t-form-item>

        <t-form-item label="Confirm Password">
          <t-input
            v-model="confirmPassword"
            placeholder="Confirm your password"
            type="password"
            size="large"
            @keyup.enter="handleRegister"
          />
        </t-form-item>

        <t-button
          theme="primary"
          block
          size="large"
          :loading="loading"
          @click="handleRegister"
        >
          Create Account
        </t-button>
      </t-form>

      <div class="register-footer">
        <span>Already have an account?</span>
        <router-link to="/login">Sign In</router-link>
      </div>
    </div>
  </div>
</template>

<style lang="less" scoped>
.register-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.register-card {
  background: white;
  border-radius: 12px;
  padding: 48px 40px;
  width: 420px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}

.register-header {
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

.register-form {
  margin-bottom: 24px;
}

.register-footer {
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
