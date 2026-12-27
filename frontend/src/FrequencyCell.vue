<script setup lang="ts">
import { format, type Metrics, type Metric } from './performance'

defineProps<{ row: Metrics; field: Metric }>()
</script>

<template>
  <span class="frequency">
    <svg v-if="row[field] && row.attacks" aria-hidden="true" viewBox="0 0 10 10" preserveAspectRatio="none">
      <rect width="10" height="10" fill="currentColor" :opacity="0.11 + 0.62 * Number(row[field]) / row.attacks" />
    </svg>
    <b>{{ format(row, field) }}</b>
  </span>
</template>
