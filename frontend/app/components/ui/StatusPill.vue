<script setup lang="ts">
import type { IconName } from './icons'

/** Status is always shown with an icon and a word, never by colour alone. */
const props = defineProps<{ tone: 'good' | 'warning' | 'bad' | 'neutral'; label: string }>()

const styles = {
  good: { classes: 'bg-tile text-white', icon: 'check' },
  warning: { classes: 'bg-amber text-ink', icon: 'warning' },
  bad: { classes: 'bg-brick text-white', icon: 'offline' },
  neutral: { classes: 'bg-asphalt text-white', icon: 'clock' },
} as const satisfies Record<string, { classes: string; icon: IconName }>
</script>

<template>
  <span
    class="inline-flex items-center gap-1 rounded-pill px-3 py-1 text-caption font-bold"
    :class="styles[props.tone].classes"
    :data-tone="tone"
  >
    <AppIcon :name="styles[props.tone].icon" class="!size-4" />
    {{ label }}
  </span>
</template>
