<script setup lang="ts">
defineProps<{
  name: 'calendar' | 'reload' | 'info' | 'down' | 'pending' | 'missed' | 'filters' | 'attack' | 'defense' | 'cup' | 'search' | 'team' | 'star' | 'sort'
    | 'light' | 'dark' | 'system' | 'external' | 'check' | 'close'
}>()
</script>

<template>
  <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none"
    stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
    <g v-if="name === 'calendar'">
      <rect x="3" y="5" width="18" height="16" rx="3"/>
      <path d="M7 3v4m10-4v4M3 10h18"/>
    </g>
    <path v-else-if="name === 'reload'" d="M20 4v6h-6M4 20v-6h6M4 9a8.4 8.4 0 0 1 16 1M20 15a8.4 8.4 0 0 1-16-1"/>
    <path v-else-if="name === 'close'" d="m6 6 12 12M6 18 18 6"/>
    <path v-else-if="name === 'check'" stroke-width="2.5" d="m5 12 4 4L19 6"/>
    <path v-else-if="name === 'down'" d="m6 9 6 6 6-6"/>
    <g v-else-if="name === 'filters'">
      <path d="M3 7h3m5 0h10M3 17h10m5 0h3"/>
      <circle cx="8.5" cy="7" r="2.5"/><circle cx="15.5" cy="17" r="2.5"/>
    </g>
    <path v-else-if="name === 'attack'" d="M4 4h4l10 11-3 3L4 8zM13 20l7-7m-3 4 4 4M14.5 9.5 17 4h4v4l-4.5 4M5 13l6 6m-3-3-5 5"/>
    <path v-else-if="name === 'defense'" d="M12 2q4 3 8 3v6q0 7-8 11-8-4-8-11V5q4 0 8-3z"/>
    <path v-else-if="name === 'cup'" d="M7 3h10v6a5 5 0 1 1-10 0zM7 5H3v2q0 4 4 4m10-6h4v2q0 4-4 4m-5 3v6m-4 0h8"/>
    <g v-else-if="name === 'search'"><circle cx="10.5" cy="10.5" r="6.8"/><path d="m16 16 5 5"/></g>
    <path v-else-if="name === 'star'" fill="currentColor" stroke="none" d="m12 1 3.4 7.1 7.8 1.1-5.7 5.5 1.4 7.8-6.9-3.7-6.9 3.7 1.4-7.8L.8 9.2l7.8-1.1Z"/>
    <path v-else-if="name === 'sort'" d="M12 3v17m-6-6 6 6 6-6"/>
    <g v-else-if="name === 'team'"><circle cx="9" cy="8" r="3.4"/><path d="M2 20v-1a7 5 0 0 1 14 0v1M16 5a3.3 3.3 0 0 1 0 6m2 4q4 1 4 5"/></g>
    <path v-else-if="name === 'external'" d="M14 4h6v6m0-6L10 14m0-9H6a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-4"/>
    <g v-else-if="name === 'light'">
      <circle cx="12" cy="12" r="4"/>
      <path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>
    </g>
    <path v-else-if="name === 'dark'" d="M20.9 13A9 9 0 0 1 11 3.1a9 9 0 1 0 9.9 9.9Z"/>
    <g v-else-if="name === 'system'">
      <rect x="2.5" y="4" width="19" height="13" rx="2"/>
      <path d="M12 17v4m-4 0h8"/>
    </g>
    <g v-else>
      <circle cx="12" cy="12" r="9.5"/>
      <path v-if="name === 'info'" d="M9 9a3 3 0 1 1 5 2c-1 1-2 1-2 3m0 3h.01"/>
      <path v-else-if="name === 'pending'" d="M12 7v5l3 2"/>
      <path v-else d="m9 9 6 6m0-6-6 6"/>
    </g>
  </svg>
</template>
