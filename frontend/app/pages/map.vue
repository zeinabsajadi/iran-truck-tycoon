<script setup lang="ts">
const t = useText()
</script>

<template>
  <div class="space-y-4">
    <h1 class="font-display text-title">{{ t.nav.map }}</h1>
    <AppPanel>
      <AppImage asset="mapPlaceholder" decorative class="w-full rounded-field" />
      <StateView state="empty" :message="t.placeholder.map" />
    </AppPanel>
  </div>
</template>
