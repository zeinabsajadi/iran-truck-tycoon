import { mountSuspended } from '@nuxt/test-utils/runtime'
import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from '~/app.vue'
import fa from '~/locales/fa'
import { useConnectivityStore } from '~/stores/connectivity'

const ok = () => new Response(JSON.stringify({ status: 'ok', database: 'ok' }))

afterEach(() => {
  vi.unstubAllGlobals()
  useConnectivityStore().setBrowserOnline(true)
})

describe('application shell', () => {
  it('renders the header, five destinations and the current page in an RTL document', async () => {
    const wrapper = await mountSuspended(App, { route: '/home' })
    await flushPromises()

    expect(wrapper.text()).toContain(fa.appName)
    expect(wrapper.text()).toContain(fa.home.heading)
    expect(wrapper.findAll('nav a').map((link) => link.text())).toEqual([
      fa.nav.home,
      fa.nav.market,
      fa.nav.garage,
      fa.nav.map,
      fa.nav.more,
    ])
    expect(wrapper.get('nav a[aria-current="page"]').text()).toBe(fa.nav.home)
    await vi.waitFor(() => expect(document.documentElement.getAttribute('dir')).toBe('rtl'))
    expect(document.documentElement.getAttribute('lang')).toBe('fa')
  })

  it('stays usable and explains the problem when the backend is down', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('refused')))
    const wrapper = await mountSuspended(App, { route: '/garage' })

    await useConnectivityStore().check()
    await flushPromises()

    expect(useConnectivityStore().status).toBe('unreachable')
    expect(wrapper.text()).toContain(fa.connection.status.unreachable)
    expect(wrapper.text()).toContain(fa.placeholder.garage)
  })

  it('recovers, shares concurrent checks and tracks the browser going offline', async () => {
    const fetchMock = vi.fn(async () => ok())
    vi.stubGlobal('fetch', fetchMock)
    const store = useConnectivityStore()

    await Promise.all([store.check(), store.check()])

    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(store.status).toBe('online')

    store.setBrowserOnline(false)
    expect(store.status).toBe('offline')

    store.setBrowserOnline(true)
    await store.check()
    expect(store.status).toBe('online')
  })
})
