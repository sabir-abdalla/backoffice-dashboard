const RAW_BASE: string | undefined = import.meta.env.VITE_API_URL
const DEV_FALLBACK = 'http://localhost:8000'

/**
 * Absolute API origin. In development we fall back to the local FastAPI server.
 * In a production build VITE_API_URL must be set; otherwise every request fails
 * with an explicit message instead of silently calling localhost.
 */
export const API_BASE = (RAW_BASE ?? (import.meta.env.DEV ? DEV_FALLBACK : '')).replace(
  /\/+$/,
  ''
)

const MISSING_BASE_MESSAGE =
  'VITE_API_URL is not configured for this build, so the dashboard cannot reach the API.'

const REQUEST_TIMEOUT_MS = 15_000

export class ApiError extends Error {
  readonly status: number
  readonly detail: unknown

  constructor(status: number, message: string, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

function messageFromDetail(detail: unknown): string | null {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const first = detail[0] as { msg?: unknown; loc?: unknown } | undefined
    if (first && typeof first.msg === 'string') {
      const location = Array.isArray(first.loc) ? first.loc.slice(-1)[0] : undefined
      return location ? `${String(location)}: ${first.msg}` : first.msg
    }
  }
  return null
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!RAW_BASE && !import.meta.env.DEV) {
    throw new ApiError(0, MISSING_BASE_MESSAGE)
  }

  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)

  try {
    const response = await fetch(`${API_BASE}${path}`, {
      ...init,
      signal: controller.signal,
      headers: { Accept: 'application/json', ...(init.headers ?? {}) }
    })

    if (!response.ok) {
      let detail: unknown
      try {
        const body = (await response.json()) as { detail?: unknown }
        detail = body?.detail
      } catch {
        detail = undefined
      }
      const message =
        messageFromDetail(detail) ?? `Request failed with status ${response.status}.`
      throw new ApiError(response.status, message, detail)
    }

    if (response.status === 204) return undefined as T
    return (await response.json()) as T
  } catch (error) {
    if (error instanceof ApiError) throw error
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ApiError(0, 'The request timed out. Please try again.')
    }
    throw new ApiError(0, 'Could not reach the API. Check your connection and try again.')
  } finally {
    window.clearTimeout(timeout)
  }
}

export function apiGet<T>(path: string): Promise<T> {
  return request<T>(path)
}

export function apiPost<T>(path: string, body: unknown): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  })
}

export function apiPatch<T>(path: string): Promise<T> {
  return request<T>(path, { method: 'PATCH' })
}

/** Turn an unknown thrown value into a message safe to show in the UI. */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message
  if (error instanceof Error) return error.message
  return 'Something went wrong.'
}
