<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { Bot, ArrowLeft } from 'lucide-vue-next'
import { useUserStore, TEST_ACCOUNTS } from '../stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const isRegisterMode = ref(false)
const loading = ref(false)
const error = ref('')

const form = ref({
  username: '',
  email: '',
  name: '',
  password: '',
})

const fillTestAccount = (account: string, password: string) => {
  isRegisterMode.value = false
  form.value.username = account
  form.value.password = password
  error.value = ''
}

const getRedirectTarget = () => {
  const redirect = route.query.redirect
  if (typeof redirect === 'string' && redirect.startsWith('/') && redirect !== '/login') {
    return redirect
  }
  return '/interview'
}

const handleSubmit = async () => {
  error.value = ''
  if (!form.value.username.trim() || !form.value.password) {
    error.value = '请输入账号和密码'
    return
  }
  if (isRegisterMode.value && !form.value.email.trim()) {
    error.value = '请输入注册邮箱'
    return
  }

  loading.value = true
  try {
    if (isRegisterMode.value) {
      await userStore.register({
        username: form.value.username.trim(),
        email: form.value.email.trim(),
        password: form.value.password,
        name: form.value.name.trim() || form.value.username.trim(),
      })
    } else {
      await userStore.login(form.value.username.trim(), form.value.password)
    }
    router.replace(getRedirectTarget())
  } catch (err) {
    error.value = err instanceof Error ? err.message : '操作失败，请重试'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen flex items-center justify-center p-6 bg-gradient-to-br from-[#95E0E1]/40 via-[#FFEAC2]/30 to-[#FFC585]/40">
    <div class="w-full max-w-md bg-white rounded-[36px] shadow-2xl border border-neutral-border/40 p-10 space-y-7 relative">
      <button
        @click="router.push('/')"
        class="inline-flex items-center gap-1.5 text-xs font-bold text-neutral-helper hover:text-primary transition-colors"
      >
        <ArrowLeft :size="15" />
        返回首页
      </button>

      <div class="text-center space-y-2">
        <div class="w-16 h-16 bg-primary/10 rounded-2xl flex items-center justify-center mx-auto text-primary">
          <Bot :size="32" />
        </div>
        <h1 class="text-2xl font-black text-neutral-title">
          {{ isRegisterMode ? '注册面面俱到账号' : '登录面面俱到' }}
        </h1>
        <p class="text-sm text-neutral-helper">
          {{ isRegisterMode ? '创建账号以保存您的面试记录、错题本与评估报告' : '登录后开启全真 AI 模拟面试与多维报告' }}
        </p>
      </div>

      <form @submit.prevent="handleSubmit" class="space-y-4">
        <div class="space-y-1.5">
          <label class="text-xs font-bold text-neutral-helper uppercase tracking-wider ml-1">
            {{ isRegisterMode ? '用户名 / 手机号' : '账号（用户名 / 邮箱）' }}
          </label>
          <input
            v-model="form.username"
            type="text"
            placeholder="请输入账号"
            class="w-full px-5 py-3.5 bg-neutral-bg rounded-2xl border-2 border-transparent focus:border-primary/30 outline-none transition-all font-medium"
            required
          />
        </div>

        <div v-if="isRegisterMode" class="space-y-1.5">
          <label class="text-xs font-bold text-neutral-helper uppercase tracking-wider ml-1">邮箱</label>
          <input
            v-model="form.email"
            type="email"
            placeholder="example@domain.com"
            class="w-full px-5 py-3.5 bg-neutral-bg rounded-2xl border-2 border-transparent focus:border-primary/30 outline-none transition-all font-medium"
            required
          />
        </div>

        <div v-if="isRegisterMode" class="space-y-1.5">
          <label class="text-xs font-bold text-neutral-helper uppercase tracking-wider ml-1">姓名 / 昵称</label>
          <input
            v-model="form.name"
            type="text"
            placeholder="如：王同学（选填）"
            class="w-full px-5 py-3.5 bg-neutral-bg rounded-2xl border-2 border-transparent focus:border-primary/30 outline-none transition-all font-medium"
          />
        </div>

        <div class="space-y-1.5">
          <label class="text-xs font-bold text-neutral-helper uppercase tracking-wider ml-1">密码</label>
          <input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            class="w-full px-5 py-3.5 bg-neutral-bg rounded-2xl border-2 border-transparent focus:border-primary/30 outline-none transition-all font-medium"
            required
          />
        </div>

        <div v-if="error" class="text-sm text-red-500 font-bold bg-red-50 rounded-xl py-2.5 px-3 text-center">
          {{ error }}
        </div>

        <button
          type="submit"
          :disabled="loading"
          class="w-full py-4 bg-neutral-title text-[#FFC585] font-black rounded-2xl shadow-xl hover:scale-[1.01] active:scale-[0.99] transition-all disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {{ loading ? '提交中...' : isRegisterMode ? '注册并登录' : '立即登录' }}
        </button>
      </form>

      <div v-if="!isRegisterMode" class="bg-primary/5 border border-primary/10 rounded-2xl p-4 space-y-2">
        <p class="text-xs font-bold text-primary">演示账号（已入库，点击自动填充）</p>
        <div
          v-for="item in TEST_ACCOUNTS"
          :key="item.account"
          @click="fillTestAccount(item.account, item.password)"
          class="flex items-center justify-between text-xs text-neutral-body hover:text-primary cursor-pointer py-1 transition-colors"
        >
          <span class="font-medium">{{ item.account }}</span>
          <span class="font-bold">{{ item.password }}</span>
        </div>
      </div>

      <div class="text-center text-xs text-neutral-helper font-bold">
        <button
          type="button"
          @click="isRegisterMode = !isRegisterMode; error = ''"
          class="hover:text-primary transition-colors"
        >
          {{ isRegisterMode ? '已有账号？返回登录' : '还没有账号？立即注册' }}
        </button>
      </div>
    </div>
  </div>
</template>
