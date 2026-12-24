<script setup lang="ts">
import { computed } from 'vue'

import { useConnectivityStore } from '~/stores/connectivity'

const t = useText()
const connectivity = useConnectivityStore()

const tone = computed(() => {
  if (connectivity.status === 'online') return 'good'
  if (connectivity.status === 'unknown' || connectivity.status === 'checking') return 'neutral'
  return connectivity.status === 'offline' ? 'bad' : 'warning'
})
</script>

<template>
  <div class="space-y-4">
    <h1 class="font-display text-title">{{ t.nav.more }}</h1>
    <AppPanel :heading="t.connection.heading">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <StatusPill :tone="tone" :label="t.connection.status[connectivity.status]" />
        <AppButton
          variant="secondary"
          :loading="connectivity.status === 'checking'"
          :disabled="connectivity.status === 'offline'"
          @click="connectivity.check()"
        >
          {{ t.connection.retry }}
        </AppButton>
      </div>
    </AppPanel>
  </div>
</template>
