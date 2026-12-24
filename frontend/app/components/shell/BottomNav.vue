<script setup lang="ts">
import { navigation } from '~/config/navigation'

const t = useText()
</script>

<template>
  <nav
    :aria-label="t.nav.label"
    class="sticky bottom-0 z-20 bg-asphalt pb-[env(safe-area-inset-bottom,0px)] text-white"
  >
    <ul class="grid grid-cols-5">
      <li v-for="item in navigation" :key="item.to">
        <NuxtLink
          :to="item.to"
          class="flex min-h-16 flex-col items-center justify-center gap-1 border-t-4 border-transparent text-caption"
          exact-active-class="!border-amber font-bold text-amber"
        >
          <AppIcon :name="item.icon" />
          {{ t.nav[item.label] }}
        </NuxtLink>
      </li>
    </ul>
  </nav>
</template>
