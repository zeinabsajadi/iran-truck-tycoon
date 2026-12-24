import { useConnectivityStore } from '~/stores/connectivity'

export default defineNuxtPlugin({
  setup(nuxtApp) {
    // Checked once at start and when the network returns. No polling, to save mobile data.
    nuxtApp.hook('app:mounted', () => {
      const connectivity = useConnectivityStore()
      connectivity.setBrowserOnline(navigator.onLine)
      window.addEventListener('online', () => connectivity.setBrowserOnline(true))
      window.addEventListener('offline', () => connectivity.setBrowserOnline(false))
      if (navigator.onLine) void connectivity.check()
    })
  },
})
