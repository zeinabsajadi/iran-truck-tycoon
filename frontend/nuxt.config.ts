// Static single-page app: the same files serve the web and, later, the Android shell.
const devApiProxy = process.env.NUXT_DEV_API_PROXY

// Oldest engines the CSS and JS output is compiled for (decision D-27).
const browserTargets = ['chrome93', 'safari15.4']

export default defineNuxtConfig({
  compatibilityDate: '2026-12-01',
  ssr: false,
  modules: ['@pinia/nuxt', '@nuxt/eslint'],
  components: [{ path: '~/components', pathPrefix: false }],
  devtools: { enabled: false },
  telemetry: false,
  css: [
    '@fontsource/vazirmatn/arabic-400.css',
    '@fontsource/vazirmatn/latin-400.css',
    '@fontsource/vazirmatn/arabic-700.css',
    '@fontsource/vazirmatn/latin-700.css',
    '@fontsource/lalezar/arabic-400.css',
    '@fontsource/lalezar/latin-400.css',
    '~/assets/css/main.css',
  ],
  postcss: { plugins: { tailwindcss: {}, autoprefixer: {} } },
  runtimeConfig: {
    public: {
      // Set with NUXT_PUBLIC_API_BASE_URL. In a static build the value is fixed at build time.
      apiBaseUrl: '',
      apiTimeoutMs: 8000,
    },
  },
  app: {
    head: {
      htmlAttrs: { lang: 'fa', dir: 'rtl' },
      title: 'ایران تراک تایکون',
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1, viewport-fit=cover' },
        { name: 'theme-color', content: '#23303A' },
      ],
    },
  },
  nitro: devApiProxy
    ? { devProxy: { '/api': { target: `${devApiProxy}/api`, changeOrigin: true } } }
    : {},
  vite: { build: { target: browserTargets, cssTarget: browserTargets } },
  typescript: { strict: true, tsConfig: { include: ['../tests/**/*'] } },
})
