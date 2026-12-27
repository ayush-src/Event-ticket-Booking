export type Session = {
  access: string
  refresh: string
  user: {
    id: number
    username: string
    email: string
    first_name: string
    last_name: string | null
    role: string
  }
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '')
const SESSION_KEY = 'gather.session'

export function getSession(): Session | null {
  const stored = localStorage.getItem(SESSION_KEY)
  if (!stored) return null
  try {
    return JSON.parse(stored) as Session
  } catch {
    localStorage.removeItem(SESSION_KEY)
    return null
  }
}

export function saveSession(session: Session) {
  localStorage.setItem(SESSION_KEY, JSON.stringify(session))
}

export function clearSession() {
  localStorage.removeItem(SESSION_KEY)
}

function errorMessage(payload: unknown): string {
  if (typeof payload === 'string') return payload
  if (!payload || typeof payload !== 'object') return 'Something went wrong. Please try again.'
  const values = Object.values(payload as Record<string, unknown>)
  return values
    .flatMap((value) => Array.isArray(value) ? value : [value])
    .filter((value): value is string => typeof value === 'string')
    .join(' ') || 'Something went wrong. Please try again.'
}

async function refreshSession(): Promise<boolean> {
  const current = getSession()
  if (!current?.refresh) return false
  const response = await fetch(`${API_BASE}/auth/refresh/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh: current.refresh }),
  })
  if (!response.ok) {
    clearSession()
    return false
  }
  const data = await response.json() as { access: string; refresh?: string }
  saveSession({ ...current, access: data.access, refresh: data.refresh || current.refresh })
  return true
}

export async function apiRequest<T>(
  path: string,
  options: {
    method?: string
    body?: unknown
    headers?: Record<string, string>
    authenticated?: boolean
  } = {},
): Promise<T> {
  const { method = 'GET', body, headers = {}, authenticated = true } = options

  async function send(retry: boolean): Promise<Response> {
    const current = authenticated ? getSession() : null
    const requestHeaders = new Headers(headers)
    if (body !== undefined) requestHeaders.set('Content-Type', 'application/json')
    if (current?.access) requestHeaders.set('Authorization', `Bearer ${current.access}`)
    const response = await fetch(`${API_BASE}${path}`, {
      method,
      headers: requestHeaders,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
    const canRefresh = authenticated && retry && response.status === 401 && !path.includes('/auth/refresh/')
    if (canRefresh && await refreshSession()) return send(false)
    if (!response.ok) {
      const payload: unknown = await response.json().catch(() => null)
      throw new Error(errorMessage(payload))
    }
    return response
  }

  const response = await send(true)
  if (response.status === 204) return undefined as T
  return await response.json() as T
}
