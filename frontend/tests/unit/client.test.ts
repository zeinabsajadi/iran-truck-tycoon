import { describe, expect, it, vi } from 'vitest'

import { createApiClient } from '~/api/client'
import { errorMessage } from '~/api/errors'
import { getHealth } from '~/api/health'
import fa from '~/locales/fa'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const parse = (raw: unknown) => raw

function client(fetchMock: typeof fetch, overrides = {}) {
  return createApiClient({ baseUrl: '/api/v1/', timeoutMs: 50, fetch: fetchMock, ...overrides })
}

/** Never answers; rejects only when aborted, like a real fetch. */
const hanging = () =>
  vi.fn<typeof fetch>(
    (_url, init) =>
      new Promise((_resolve, reject) => {
        if (init?.signal?.aborted) reject(new Error('aborted'))
        init?.signal?.addEventListener('abort', () => reject(new Error('aborted')))
      }),
  )

describe('api client', () => {
  it('builds the URL and returns parsed data', async () => {
    const fetchMock = vi.fn<typeof fetch>(async () => json({ status: 'ok', database: 'ok' }))

    const result = await getHealth(client(fetchMock))

    expect(result).toEqual({ ok: true, status: 200, data: { status: 'ok', database: 'ok' } })
    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/v1/health')
  })

  it('encodes query values and skips undefined ones', async () => {
    const fetchMock = vi.fn<typeof fetch>(async () => json([]))

    await client(fetchMock).request('orders', { parse, query: { q: 'a b', page: undefined } })

    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/v1/orders?q=a+b')
  })

  it('sends a JSON body and the idempotency key', async () => {
    const fetchMock = vi.fn<typeof fetch>(async () => json({}))

    await client(fetchMock).request('/x', {
      parse,
      method: 'POST',
      body: { turn: 1 },
      idempotencyKey: 'key-1',
    })

    const init = fetchMock.mock.calls[0]?.[1]
    expect(init?.body).toBe('{"turn":1}')
    expect(init?.headers).toMatchObject({
      'Content-Type': 'application/json',
      'Idempotency-Key': 'key-1',
    })
  })

  it('fails with a config error and sends nothing when no base URL is set', async () => {
    const fetchMock = vi.fn<typeof fetch>()

    const result = await client(fetchMock, { baseUrl: '' }).request('/x', { parse })

    expect(result).toEqual({ ok: false, error: { kind: 'config' } })
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('reads the API error envelope', async () => {
    const fetchMock = vi.fn<typeof fetch>(async () =>
      json({ error: { code: 'STALE_TURN', message_fa: 'نوبت گذشته است', details: {} } }, 409),
    )

    const result = await client(fetchMock).request('/x', { parse })

    expect(result).toEqual({
      ok: false,
      error: {
        kind: 'http',
        status: 409,
        code: 'STALE_TURN',
        messageFa: 'نوبت گذشته است',
        details: {},
      },
    })
    if (!result.ok) expect(errorMessage(result.error, fa)).toBe('نوبت گذشته است')
  })

  it('handles the health endpoint 503 body as an HTTP error without retrying', async () => {
    const fetchMock = vi.fn<typeof fetch>(async () =>
      json({ status: 'unavailable', database: 'unavailable' }, 503),
    )

    const result = await getHealth(client(fetchMock))

    expect(result).toEqual({ ok: false, error: { kind: 'http', status: 503 } })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it.each([
    ['HTML instead of JSON', new Response('<!doctype html>', { status: 200 })],
    ['JSON of the wrong shape', json({ status: 'maybe' })],
  ])('rejects %s', async (_name, response) => {
    const result = await getHealth(client(vi.fn<typeof fetch>(async () => response)))

    expect(result).toEqual({ ok: false, error: { kind: 'parse', status: 200 } })
  })

  it('retries a failed read once', async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockRejectedValueOnce(new TypeError('down'))
      .mockResolvedValueOnce(json({ a: 1 }))

    const result = await client(fetchMock).request('/x', { parse })

    expect(result.ok).toBe(true)
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })

  it('never retries a write', async () => {
    const fetchMock = vi.fn<typeof fetch>().mockRejectedValue(new TypeError('down'))

    const result = await client(fetchMock).request('/x', { parse, method: 'POST' })

    expect(result).toEqual({ ok: false, error: { kind: 'network' } })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('reports offline when the browser says so', async () => {
    const fetchMock = vi.fn<typeof fetch>().mockRejectedValue(new TypeError('down'))

    const result = await client(fetchMock, { isOnline: () => false }).request('/x', { parse })

    expect(result).toEqual({ ok: false, error: { kind: 'offline' } })
  })

  it('times out', async () => {
    const result = await client(hanging()).request('/x', { parse, method: 'POST' })

    expect(result).toEqual({ ok: false, error: { kind: 'timeout' } })
  })

  it('reports a cancelled request and does not retry it', async () => {
    const fetchMock = hanging()
    const controller = new AbortController()
    const pending = client(fetchMock).request('/x', { parse, signal: controller.signal })
    controller.abort()

    expect(await pending).toEqual({ ok: false, error: { kind: 'aborted' } })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})
