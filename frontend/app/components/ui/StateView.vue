<script setup lang="ts">
/** One look for loading, empty and error, so every screen handles them the same way. */
const props = defineProps<{
  state: 'loading' | 'empty' | 'error' | 'ready'
  message?: string
  retryable?: boolean
}>()
defineEmits<{ retry: [] }>()
const t = useText()
</script>

<template>
  <slot v-if="props.state === 'ready'" />
  <div
    v-else
    class="flex flex-col items-center gap-3 py-6 text-center"
    :role="state === 'error' ? 'alert' : 'status'"
  >
    <template v-if="state === 'loading'">
      <span
        class="size-8 animate-spin rounded-pill border-4 border-tile border-t-transparent"
        aria-hidden="true"
      />
      <p>{{ message ?? t.state.loading }}</p>
    </template>
    <template v-else>
      <h2 class="font-display text-heading" :class="state === 'error' ? 'text-brick' : 'text-ink'">
        {{ state === 'error' ? t.state.errorTitle : t.state.emptyTitle }}
      </h2>
      <p v-if="message" class="max-w-xs text-muted">{{ message }}</p>
      <AppButton v-if="state === 'error' && retryable" variant="secondary" @click="$emit('retry')">
        {{ t.state.retry }}
      </AppButton>
    </template>
  </div>
</template>
