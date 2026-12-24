import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { getHealth } from '~/api/health'

export type ConnectionStatus =
  'unknown' | 'checking' | 'online' | 'degraded' | 'unreachable' | 'offline' | 'misconfigured'

export const useConnectivityStore = defineStore('connectivity', () => {
  const { $api } = useNuxtApp()
  const browserOnline = ref(true)
  const request = useAsyncRequest(() => getHealth($api))
  let running: Promise<void> | undefined

  const status = computed<ConnectionStatus>(() => {
    if (!browserOnline.value) return 'offline'
    if (request.pending.value) return 'checking'
    const error = request.error.value
    if (!error) return request.data.value ? 'online' : 'unknown'
    if (error.kind === 'config') return 'misconfigured'
    if (error.kind === 'offline') return 'offline'
    return error.kind === 'http' ? 'degraded' : 'unreachable'
  })

  /** Concurrent callers share one request. */
  function check(): Promise<void> {
    running ??= request.execute().finally(() => {
      running = undefined
    })
    return running
  }

  function setBrowserOnline(online: boolean): void {
    const returned = online && !browserOnline.value
    browserOnline.value = online
    if (returned) void check()
  }

  return { status, check, setBrowserOnline }
})
