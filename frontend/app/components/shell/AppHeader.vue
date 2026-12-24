<script setup lang="ts">
const t = useText()
</script>

<template>
  <header class="sticky top-0 z-20 bg-asphalt pt-[env(safe-area-inset-top,0px)] text-white">
    <div class="flex items-center gap-3 px-4 py-2">
      <AppImage asset="brandMark" decorative eager class="size-10" />
      <p class="font-display text-heading">{{ t.appName }}</p>
    </div>
    <div class="lane-line" aria-hidden="true" />
  </header>
</template>
