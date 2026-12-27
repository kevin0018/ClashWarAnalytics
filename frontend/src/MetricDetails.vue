<script setup lang="ts">
import { format, sign, type Column, type Metrics } from './performance'

defineProps<{ row: Metrics; fields: Column[] }>()
</script>

<template>
  <dl>
    <div v-for="c in fields" :key="c.key">
      <dt>{{ c.title }}</dt>
      <dd :class="c.key === 'avg_total' && sign(row[c.key])">{{ format(row, c.key) }}</dd>
    </div>
  </dl>
</template>
