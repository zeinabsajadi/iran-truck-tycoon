<script setup lang="ts">
defineProps<{ heading?: string }>()
</script>

<template>
  <section class="rounded-panel border border-line bg-paper">
    <h2 v-if="heading" class="border-b border-line px-4 py-2 font-display text-heading">
      {{ heading }}
    </h2>
    <div class="p-4">
      <slot />
    </div>
  </section>
</template>
