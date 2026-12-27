<script setup lang="ts">
defineProps<{name: string}>()
</script>

<template>
  <svg viewBox="0 0 32 32" width="21" height="21" aria-hidden="true" fill="none">
    <g v-if="name === 'crest'">
      <path d="M2 5 16 1l14 4v11q0 10-14 15Q2 26 2 16Z" fill="#e2961c" stroke="#131d2b" stroke-width="2"/>
      <path d="M3 5 16 2l13 3v10q0 9-13 14Q3 24 3 15Z" fill="#ffdd61"/>
      <path d="M6 8 16 5l10 3v7q0 7-10 11Q6 22 6 15Z" fill="#b83130" stroke="#773526"/>
      <path d="M16 6v19q9-4 9-10V9Z" fill="#e45138"/>
      <path d="m16 8 2.4 4.7 5.2.7-3.8 3.8.9 5-4.7-2.5-4.7 2.5.9-5-3.8-3.8 5.2-.7Z" fill="#ffdd61" stroke="#7b351d"/>
      <path d="m16 9 2 4-2 2-6-1 4-.5Z" fill="#fff5c3"/>
    </g>
    <g v-else-if="name === 'attack'" stroke="#63371e" stroke-linejoin="round">
      <g v-for="transform in ['translate(32 0) scale(-1 1)', '']" :key="transform" :transform="transform">
        <path d="M5 26 13 18" stroke-width="5"/><path d="M5 26 13 18" stroke="#bf6a27" stroke-width="3"/>
        <path d="m9 19 14-15 6-1-1 6-15 14Z" fill="#fff9dc"/>
        <path d="M29 3 12 21l2 2 14-14Z" fill="#b5c5ce" stroke="none"/>
        <path d="m5 17 2-2 10 10-2 2Z" fill="#ffc638"/>
      </g>
    </g>
    <g v-else-if="name === 'defense'">
      <path d="M3 6 16 2l13 4v10q0 8-13 14Q3 24 3 16Z" fill="#d8efff" stroke="#19496e" stroke-width="2"/>
      <path d="M7 9 16 6l9 3v7q0 5-9 10-9-5-9-10Z" fill="#318bdd"/>
      <path d="M16 6v20q9-5 9-10V9Z" fill="#225ca6"/>
    </g>
    <g v-else-if="name === 'cup'" fill="#ffc441" stroke="#77411c" stroke-width="1.5" stroke-linejoin="round">
      <path d="M10 7H2q0 13 12 12M22 7h8q0 13-12 12" fill="none" stroke="#f59b19" stroke-width="3"/>
      <path d="M8 3h16q0 15-6 17v4l5 2v3H9v-3l5-2v-4Q8 18 8 3Z"/>
      <path d="M11 6q0 8 4 11" stroke="#fff9aa" stroke-width="3"/>
    </g>
    <g v-else stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
      <path v-if="name === 'filters'" d="M4 10h6m6 0h12M4 22h12m6 0h6M10 7h6v6h-6ZM16 19h6v6h-6Z"/>
      <path v-else-if="name === 'reload'" d="M26 13a10 10 0 1 0-1 9m2-16v8h-8"/>
      <path v-else-if="name === 'down'" d="m8 12 8 8 8-8"/>
      <g v-else><circle cx="16" cy="16" r="12"/><path d="M16 15v7m0-12v.3"/></g>
    </g>
  </svg>
</template>
