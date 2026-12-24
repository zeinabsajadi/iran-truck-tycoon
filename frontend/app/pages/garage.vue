<script setup lang="ts">
const t = useText()
</script>

<template>
  <div class="space-y-4">
    <h1 class="font-display text-title">{{ t.nav.garage }}</h1>
    <AppPanel>
      <AppImage asset="vehiclePlaceholder" decorative class="w-full rounded-field" />
      <StateView state="empty" :message="t.placeholder.garage" />
    </AppPanel>
  </div>
</template>
