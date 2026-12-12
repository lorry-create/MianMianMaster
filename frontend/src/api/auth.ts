import { apiRequest } from './client'

export interface BackendUser {
  id: number
  username: string
  email: string
  name: string
  avatar: string
  skills: string[]
  major: string
  grade: string
  school: string
  phone: string
  bio: string
  is_active: boolean
  created_at: string
  roles: Array<{ id: number; name: string; description?: string }>
}

export interface TokenResponse {
  access_token: string
  token_type: string
}

export interface RegisterPayload {
  username: string
  email: string
  password: string
  name?: string
  skills?: string[]
}

export interface UpdateProfilePayload {
  name?: string
  email?: string
  avatar?: string
  skills?: string[]
  major?: string
  grade?: string
  school?: string
  phone?: string
  bio?: string
}

export const authApi = {
  login(username: string, password: string) {
    return apiRequest<TokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      form: { username, password },
      skipAuth: true,
    })
  },

  register(payload: RegisterPayload) {
    return apiRequest<BackendUser>('/api/v1/auth/register', {
      method: 'POST',
      body: payload,
      skipAuth: true,
    })
  },

  me() {
    return apiRequest<BackendUser>('/api/v1/auth/me', { method: 'GET' })
  },

  updateMe(payload: UpdateProfilePayload) {
    return apiRequest<BackendUser>('/api/v1/auth/me', {
      method: 'PUT',
      body: payload,
    })
  },
}
