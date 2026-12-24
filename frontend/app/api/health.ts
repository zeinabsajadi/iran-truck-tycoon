import type { ApiClient, ApiResult } from './client'
import { isRecord } from './errors'

export interface Health {
  status: 'ok'
  database: 'ok'
}

export function parseHealth(raw: unknown): Health {
  if (isRecord(raw) && raw.status === 'ok' && raw.database === 'ok') {
    return { status: 'ok', database: 'ok' }
  }
  throw new TypeError('Unexpected health response.')
}

export function getHealth(client: ApiClient): Promise<ApiResult<Health>> {
  return client.request('/health', { parse: parseHealth })
}
