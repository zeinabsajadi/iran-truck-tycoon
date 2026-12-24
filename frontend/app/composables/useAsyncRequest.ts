import { readonly, shallowRef } from 'vue'

import type { ApiResult } from '~/api/client'
import type { ApiError } from '~/api/errors'

/** Loading, data and error state for one request. The latest call wins over slower, older ones. */
export function useAsyncRequest<T>(run: () => Promise<ApiResult<T>>) {
  const data = shallowRef<T>()
  const error = shallowRef<ApiError>()
  const pending = shallowRef(false)
  let latest = 0

  async function execute(): Promise<void> {
    const call = ++latest
    pending.value = true
    let result: ApiResult<T>
    try {
      result = await run()
    } catch {
      result = { ok: false, error: { kind: 'unexpected' } }
    }
    if (call !== latest) return
    pending.value = false
    if (result.ok) {
      data.value = result.data
      error.value = undefined
    } else {
      error.value = result.error
    }
  }

  return { data: readonly(data), error: readonly(error), pending: readonly(pending), execute }
}
