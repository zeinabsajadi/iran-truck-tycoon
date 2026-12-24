<script setup lang="ts">
import { defaultLocale, locales } from '~/locales'

// The document direction follows the active language.
useHead({ htmlAttrs: { lang: defaultLocale, dir: locales[defaultLocale].dir } })
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>
