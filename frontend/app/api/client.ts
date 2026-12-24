import { type ApiError, httpError } from './errors'

export type ApiResult<T> = { ok: true; status: number; data: T } | { ok: false; error: ApiError }

export interface RequestOptions<T> {
  /** Validates the raw JSON and returns a typed value. Throw to reject it. */
  parse: (raw: unknown) => T
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  query?: Record<string, string | number | boolean | undefined>
  body?: unknown
  idempotencyKey?: string
  signal?: AbortSignal
}

export interface ApiClientConfig {
  baseUrl: string
  timeoutMs: number
  fetch?: typeof fetch
  isOnline?: () => boolean
}

export interface ApiClient {
  request<T>(path: string, options: RequestOptions<T>): Promise<ApiResult<T>>
}

function buildUrl(baseUrl: string, path: string, query: RequestOptions<unknown>['query']): string {
  const url = `${baseUrl.replace(/\/+$/, '')}/${path.replace(/^\/+/, '')}`
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined) params.set(key, String(value))
  }
  const search = params.toString()
  return search ? `${url}?${search}` : url
}

export function createApiClient(config: ApiClientConfig): ApiClient {
  const send = config.fetch ?? ((input, init) => fetch(input, init))
  const isOnline = config.isOnline ?? (() => true)

  async function attempt<T>(url: string, options: RequestOptions<T>): Promise<ApiResult<T>> {
    // A manual controller: AbortSignal.timeout and .any are missing on older Android WebViews.
    const controller = new AbortController()
    let timedOut = false
    const timer = setTimeout(() => {
      timedOut = true
      controller.abort()
    }, config.timeoutMs)
    const cancel = () => controller.abort()
    options.signal?.addEventListener('abort', cancel)
    if (options.signal?.aborted) cancel()

    const headers: Record<string, string> = { Accept: 'application/json' }
    if (options.body !== undefined) headers['Content-Type'] = 'application/json'
    if (options.idempotencyKey) headers['Idempotency-Key'] = options.idempotencyKey

    try {
      const response = await send(url, {
        method: options.method ?? 'GET',
        headers,
        body: options.body === undefined ? undefined : JSON.stringify(options.body),
        signal: controller.signal,
      })
      const text = await response.text()
      let body: unknown
      let readable = true
      if (text) {
        try {
          body = JSON.parse(text)
        } catch {
          readable = false
        }
      }
      if (!response.ok) return { ok: false, error: httpError(response.status, body) }
      // A 200 that is not JSON usually means the request reached the web server, not the API.
      if (!readable) return { ok: false, error: { kind: 'parse', status: response.status } }
      try {
        return { ok: true, status: response.status, data: options.parse(body) }
      } catch {
        return { ok: false, error: { kind: 'parse', status: response.status } }
      }
    } catch {
      if (options.signal?.aborted) return { ok: false, error: { kind: 'aborted' } }
      if (timedOut) return { ok: false, error: { kind: 'timeout' } }
      return { ok: false, error: { kind: isOnline() ? 'network' : 'offline' } }
    } finally {
      clearTimeout(timer)
      options.signal?.removeEventListener('abort', cancel)
    }
  }

  return {
    async request<T>(path: string, options: RequestOptions<T>): Promise<ApiResult<T>> {
      if (!config.baseUrl) return { ok: false, error: { kind: 'config' } }
      const url = buildUrl(config.baseUrl, path, options.query)
      const result = await attempt(url, options)
      // Only reads are repeated automatically: a repeated write could act twice.
      const isRead = (options.method ?? 'GET') === 'GET'
      const transient =
        !result.ok && (result.error.kind === 'network' || result.error.kind === 'timeout')
      return isRead && transient ? attempt(url, options) : result
    },
  }
}
