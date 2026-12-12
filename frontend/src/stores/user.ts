import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  authApi,
  getAccessToken,
  setAccessToken,
  clearAccessToken,
  setUnauthorizedHandler,
  type BackendUser,
  type RegisterPayload,
  type UpdateProfilePayload,
} from '../api'

export interface User {
  id: string
  username: string
  name: string
  email: string
  avatar: string
  isAuthenticated: boolean
  role: 'user' | 'admin'
  skills: string[]
  major: string
  grade: string
  school: string
  phone: string
  bio: string
}

// 后端初始化种子测试账号（均已入库，走真实 JWT 鉴权）
export const TEST_ACCOUNTS = [
  { account: '13800138000', password: '123456', name: '张同学', role: 'user' as const },
  { account: 'demo@mmjd.cn', password: 'demo123', name: '演示账号', role: 'user' as const },
]

function emptyUser(): User {
  return {
    id: '',
    username: '',
    name: '',
    email: '',
    avatar: '',
    isAuthenticated: false,
    role: 'user',
    skills: [],
    major: '',
    grade: '',
    school: '',
    phone: '',
    bio: '',
  }
}

function mapBackendUser(u: BackendUser): User {
  const isAdmin = u.roles?.some((r) => r.name.toLowerCase() === 'admin')
  return {
    id: String(u.id),
    username: u.username,
    name: u.name || u.username,
    email: u.email,
    avatar: u.avatar || '',
    isAuthenticated: true,
    role: isAdmin ? 'admin' : 'user',
    skills: Array.isArray(u.skills) ? u.skills : [],
    major: u.major || '',
    grade: u.grade || '',
    school: u.school || '',
    phone: u.phone || '',
    bio: u.bio || '',
  }
}

export const useUserStore = defineStore('user', () => {
  const user = ref<User>(emptyUser())
  const loading = ref(false)
  const error = ref<string | null>(null)
  const initialized = ref(false)
  let initPromise: Promise<void> | null = null

  const isLoggedIn = computed(() => user.value.isAuthenticated)
  const hasSkills = computed(() => user.value.skills.length > 0)

  setUnauthorizedHandler(() => {
    user.value = emptyUser()
  })

  async function fetchCurrentUser(): Promise<void> {
    const me = await authApi.me()
    user.value = mapBackendUser(me)
  }

  async function ensureInitialized(): Promise<void> {
    if (initialized.value) return
    if (initPromise) return initPromise

    initPromise = (async () => {
      const token = getAccessToken()
      if (!token) {
        initialized.value = true
        return
      }
      try {
        await fetchCurrentUser()
      } catch {
        clearAccessToken()
        user.value = emptyUser()
      } finally {
        initialized.value = true
        initPromise = null
      }
    })()

    return initPromise
  }

  async function login(account: string, password: string): Promise<void> {
    loading.value = true
    error.value = null
    try {
      const tokenRes = await authApi.login(account.trim(), password)
      setAccessToken(tokenRes.access_token)
      await fetchCurrentUser()
      initialized.value = true
    } catch (err) {
      clearAccessToken()
      user.value = emptyUser()
      const msg = err instanceof Error ? err.message : '登录失败，请检查账号和密码'
      error.value = msg
      throw new Error(msg)
    } finally {
      loading.value = false
    }
  }

  async function register(payload: RegisterPayload): Promise<void> {
    loading.value = true
    error.value = null
    try {
      await authApi.register(payload)
      await login(payload.username, payload.password)
    } catch (err) {
      const msg = err instanceof Error ? err.message : '注册失败，请稍后重试'
      error.value = msg
      throw new Error(msg)
    } finally {
      loading.value = false
    }
  }

  function logout() {
    clearAccessToken()
    user.value = emptyUser()
  }

  async function updateProfile(payload: UpdateProfilePayload | string, legacySkills?: string[]): Promise<void> {
    loading.value = true
    error.value = null
    try {
      const body: UpdateProfilePayload =
        typeof payload === 'string'
          ? { name: payload, skills: legacySkills ?? user.value.skills }
          : payload
      const updated = await authApi.updateMe(body)
      user.value = mapBackendUser(updated)
    } catch (err) {
      const msg = err instanceof Error ? err.message : '保存个人资料失败'
      error.value = msg
      throw new Error(msg)
    } finally {
      loading.value = false
    }
  }

  return {
    user,
    loading,
    error,
    initialized,
    isLoggedIn,
    hasSkills,
    ensureInitialized,
    fetchCurrentUser,
    login,
    register,
    logout,
    updateProfile,
  }
})
