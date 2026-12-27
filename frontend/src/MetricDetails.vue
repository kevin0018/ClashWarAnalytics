<script setup lang="ts">
import FrequencyCell from './FrequencyCell.vue'
import { format, sign, type Column, type Metrics } from './performance'

defineProps<{ row: Metrics; fields: Column[] }>()
</script>

<template>
  <dl>
    <div v-for="c in fields" :key="c.key">
      <dt>{{ c.title }}</dt>
      <dd v-if="c.breakdown" :class="c.key"><FrequencyCell :row="row" :field="c.key" /></dd>
      <dd v-else :class="(c.key === 'avg_total' || c.key === 'net_balance') && sign(row[c.key])">{{ format(row, c.key) }}</dd>
    </div>
  </dl>
</template>
