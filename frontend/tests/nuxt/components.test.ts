import { mountSuspended } from '@nuxt/test-utils/runtime'
import { describe, expect, it } from 'vitest'

import AppButton from '~/components/ui/AppButton.vue'
import AppImage from '~/components/ui/AppImage.vue'
import StateView from '~/components/ui/StateView.vue'
import StatusPill from '~/components/ui/StatusPill.vue'

describe('core components', () => {
  it('AppButton blocks clicks and reports busy while loading', async () => {
    const wrapper = await mountSuspended(AppButton, { props: { loading: true } })

    expect(wrapper.attributes('disabled')).toBeDefined()
    expect(wrapper.attributes('aria-busy')).toBe('true')
    expect(wrapper.attributes('type')).toBe('button')
  })

  it('StateView shows content only when ready', async () => {
    const slots = { default: () => 'content' }
    const ready = await mountSuspended(StateView, { props: { state: 'ready' }, slots })
    const loading = await mountSuspended(StateView, { props: { state: 'loading' }, slots })

    expect(ready.text()).toBe('content')
    expect(loading.text()).not.toContain('content')
    expect(loading.attributes('role')).toBe('status')
  })

  it('StateView announces errors and emits retry', async () => {
    const wrapper = await mountSuspended(StateView, {
      props: { state: 'error', message: 'x', retryable: true },
    })

    await wrapper.get('button').trigger('click')

    expect(wrapper.attributes('role')).toBe('alert')
    expect(wrapper.emitted('retry')).toHaveLength(1)
  })

  it('StatusPill always has a word and an icon', async () => {
    const wrapper = await mountSuspended(StatusPill, { props: { tone: 'bad', label: 'قطع' } })

    expect(wrapper.text()).toBe('قطع')
    expect(wrapper.find('svg').exists()).toBe(true)
  })

  it('AppImage reserves space and falls back when the file is missing', async () => {
    const wrapper = await mountSuspended(AppImage, { props: { asset: 'homeRoad' } })
    const image = wrapper.get('img')
    expect(image.attributes()).toMatchObject({ width: '640', height: '360', loading: 'lazy' })
    expect(image.attributes('alt')).not.toBe('')

    await image.trigger('error')

    expect(wrapper.find('img').exists()).toBe(false)
    expect(wrapper.find('[role="img"]').exists()).toBe(true)
  })
})
