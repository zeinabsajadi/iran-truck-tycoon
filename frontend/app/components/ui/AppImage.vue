<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { assets, type AssetKey } from '~/config/assets.config'

const props = withDefaults(
  defineProps<{ asset: AssetKey; decorative?: boolean; eager?: boolean }>(),
  { decorative: false, eager: false },
)

const t = useText()
const baseURL = useRuntimeConfig().app.baseURL
const entry = computed(() => assets[props.asset])
const failed = ref(false)
watch(
  () => props.asset,
  () => (failed.value = false),
)
const alt = computed(() => (props.decorative ? '' : t.assets[props.asset]))
</script>

<template>
  <img
    v-if="!failed"
    :src="`${baseURL}${entry.path}`"
    :width="entry.width"
    :height="entry.height"
    :alt="alt"
    :loading="eager ? 'eager' : 'lazy'"
    decoding="async"
    class="h-auto max-w-full"
    @error="failed = true"
  />
  <!-- Keeps the layout stable if artwork is missing or the network drops. -->
  <div
    v-else
    class="w-full max-w-full rounded-field bg-line"
    :style="{ aspectRatio: `${entry.width} / ${entry.height}`, maxWidth: `${entry.width}px` }"
    :role="decorative ? undefined : 'img'"
    :aria-label="decorative ? undefined : alt"
  />
</template>
