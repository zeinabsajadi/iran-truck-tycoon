import type { Messages } from '~/locales'

export type ApiErrorKind =
  'config' | 'offline' | 'network' | 'timeout' | 'aborted' | 'http' | 'parse' | 'unexpected'

export interface ApiError {
  kind: ApiErrorKind
  status?: number
  /** Machine-readable code from the API error envelope (docs/API.md). */
  code?: string
  messageFa?: string
  details?: Record<string, unknown>
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

/** Reads `{"error":{code,message_fa,details}}`; anything else becomes a plain HTTP error. */
export function httpError(status: number, body: unknown): ApiError {
  const error: ApiError = { kind: 'http', status }
  const envelope = isRecord(body) && isRecord(body.error) ? body.error : undefined
  if (!envelope) return error
  if (typeof envelope.code === 'string') error.code = envelope.code
  if (typeof envelope.message_fa === 'string') error.messageFa = envelope.message_fa
  if (isRecord(envelope.details)) error.details = envelope.details
  return error
}

export function errorMessage(error: ApiError, text: Messages): string {
  return error.messageFa ?? text.errors[error.kind]
}
