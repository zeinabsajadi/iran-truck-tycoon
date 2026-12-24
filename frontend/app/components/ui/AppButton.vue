<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary' | 'danger'
    loading?: boolean
    disabled?: boolean
  }>(),
  { variant: 'primary', loading: false, disabled: false },
)

const styles = {
  primary: 'bg-tile text-white active:bg-tile-deep',
  secondary: 'border-2 border-asphalt bg-paper text-ink active:bg-concrete',
  danger: 'bg-brick text-white',
} as const
</script>

<template>
  <button
    type="button"
    class="inline-flex min-h-12 items-center justify-center gap-2 rounded-panel px-5 font-bold disabled:opacity-60"
    :class="styles[props.variant]"
    :disabled="disabled || loading"
    :aria-busy="loading"
  >
    <span
      v-if="loading"
      class="size-4 animate-spin rounded-pill border-2 border-current border-t-transparent"
      aria-hidden="true"
    />
    <slot />
  </button>
</template>
