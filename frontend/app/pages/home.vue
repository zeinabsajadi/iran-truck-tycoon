<script setup lang="ts">
const t = useText()
</script>

<template>
  <div class="space-y-4">
    <AppImage asset="homeRoad" eager class="w-full rounded-panel" />
    <h1 class="font-display text-title">{{ t.home.heading }}</h1>
    <p class="text-muted">{{ t.home.body }}</p>
  </div>
</template>
