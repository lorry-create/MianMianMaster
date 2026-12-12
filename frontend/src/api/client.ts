const TOKEN_STORAGE_KEY = 'mm_access_token'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')

export function getAccessToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY)
  } catch {
    return null
  }
}

export function setAccessToken(token: string): void {
  try {
    localStorage.setItem(TOKEN_STORAGE_KEY, token)
  } catch {
    // ignore storage errors
  }
}

export function clearAccessToken(): void {
  try {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
  } catch {
    // ignore storage errors
  }
}

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(message: string, status: number, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

type UnauthorizedHandler = () => void
let unauthorizedHandler: UnauthorizedHandler | null = null

export function setUnauthorizedHandler(handler: UnauthorizedHandler) {
  unauthorizedHandler = handler
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  params?: Record<string, string | number | boolean | undefined | null>
  body?: unknown
  form?: Record<string, string>
  headers?: Record<string, string>
  skipAuth?: boolean
}

function buildUrl(path: string, params?: RequestOptions['params']): string {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const base = `${API_BASE_URL}${normalizedPath}`
  if (!params) return base
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== '') {
      search.set(key, String(val))
    }
  })
  const qs = search.toString()
  return qs ? `${base}?${qs}` : base
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', params, body, form, headers = {}, skipAuth = false } = options
  const finalHeaders: Record<string, string> = { ...headers }

  if (!skipAuth) {
    const token = getAccessToken()
    if (token) {
      finalHeaders['Authorization'] = `Bearer ${token}`
    }
  }

  let fetchBody: BodyInit | undefined
  if (form) {
    finalHeaders['Content-Type'] = 'application/x-www-form-urlencoded'
    fetchBody = new URLSearchParams(form).toString()
  } else if (body !== undefined) {
    finalHeaders['Content-Type'] = 'application/json'
    fetchBody = JSON.stringify(body)
  }

  const response = await fetch(buildUrl(path, params), {
    method,
    headers: finalHeaders,
    body: fetchBody,
  })

  if (!response.ok) {
    let message = `请求失败 (${response.status})`
    let detail: unknown
    try {
      const errJson = await response.json()
      detail = errJson
      if (typeof errJson?.detail === 'string') {
        message = errJson.detail
      } else if (typeof errJson?.message === 'string') {
        message = errJson.message
      } else if (Array.isArray(errJson?.detail) && errJson.detail[0]?.msg) {
        message = errJson.detail[0].msg
      }
    } catch {
      // non-json error body
    }

    if (response.status === 401 && !skipAuth) {
      clearAccessToken()
      unauthorizedHandler?.()
    }
    throw new ApiError(message, response.status, detail)
  }

  if (response.status === 204) {
    return undefined as T
  }

  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    return (await response.json()) as T
  }
  return (await response.text()) as unknown as T
}

export async function apiDownloadText(path: string, filename: string): Promise<void> {
  const text = await apiRequest<string>(path, { method: 'GET' })
  const blob = new Blob([text], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

export async function apiUploadFile<T>(path: string, file: File, fieldName = 'file'): Promise<T> {
  const formData = new FormData()
  formData.append(fieldName, file)
  const headers: Record<string, string> = {}
  const token = getAccessToken()
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }
  const response = await fetch(buildUrl(path), {
    method: 'POST',
    headers,
    body: formData,
  })
  if (!response.ok) {
    let message = `上传失败 (${response.status})`
    try {
      const errJson = await response.json()
      if (typeof errJson?.detail === 'string') message = errJson.detail
    } catch {
      // ignore
    }
    if (response.status === 401) {
      clearAccessToken()
      unauthorizedHandler?.()
    }
    throw new ApiError(message, response.status)
  }
  return (await response.json()) as T
}
