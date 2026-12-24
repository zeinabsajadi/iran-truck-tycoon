<script setup lang="ts">
import { computed } from 'vue'

import { useConnectivityStore } from '~/stores/connectivity'

const t = useText()
const connectivity = useConnectivityStore()
const problems = ['degraded', 'unreachable', 'offline', 'misconfigured']
const visible = computed(() => problems.includes(connectivity.status))
</script>

<template>
  <!-- The live region stays in the page so screen readers announce changes. -->
  <div role="status" aria-live="polite">
    <div v-if="visible" class="flex items-center gap-3 bg-amber px-4 py-2 text-ink">
      <AppIcon :name="connectivity.status === 'offline' ? 'offline' : 'warning'" />
      <p class="flex-1 text-caption font-bold">{{ t.connection.status[connectivity.status] }}</p>
      <AppButton
        v-if="connectivity.status === 'degraded' || connectivity.status === 'unreachable'"
        variant="secondary"
        @click="connectivity.check()"
      >
        {{ t.connection.retry }}
      </AppButton>
    </div>
  </div>
</template>
