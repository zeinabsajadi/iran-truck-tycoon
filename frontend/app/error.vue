<script setup lang="ts">
import type { NuxtError } from '#app'

const props = defineProps<{ error: NuxtError }>()
const t = useText()
const goHome = () => clearError({ redirect: '/home' })
</script>

<template>
  <main class="mx-auto flex min-h-full max-w-md flex-col items-center justify-center gap-4 p-6">
    <p class="font-display text-title">
      {{ props.error.status === 404 ? t.errorPage.notFound : t.errors.unexpected }}
    </p>
    <AppButton @click="goHome">{{ t.errorPage.home }}</AppButton>
  </main>
</template>
