import { createApiClient } from '~/api/client'

export default defineNuxtPlugin(() => {
  const config = useRuntimeConfig().public
  const api = createApiClient({
    baseUrl: String(config.apiBaseUrl),
    timeoutMs: Number(config.apiTimeoutMs) || 8000,
    isOnline: () => navigator.onLine,
  })
  return { provide: { api } }
})
