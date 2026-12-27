<script setup lang="ts">
import { onUnmounted, ref, watchEffect } from 'vue'
import Icon from './Icon.vue'

const preferences = [
  { id: 'light', label: 'Modo claro' },
  { id: 'dark', label: 'Modo oscuro' },
  { id: 'system', label: 'Usar tema del sistema' },
] as const
type Preference = typeof preferences[number]['id']
const key = 'cwl.theme'
const system = matchMedia('(prefers-color-scheme: dark)')

function readPreference(): Preference {
  try {
    const saved = localStorage.getItem(key)
    if (saved === 'light' || saved === 'dark') return saved
  } catch {
    // A browser may disable local storage for this origin.
  }
  return 'system'
}

const preference = ref(readPreference())
const systemDark = ref(system.matches)
function select(value: Preference) {
  preference.value = value
  try {
    localStorage.setItem(key, value)
  } catch {
    // The chosen theme still applies for this session.
  }
}
function syncSystem() { systemDark.value = system.matches }
function syncTabs(event: StorageEvent) {
  if (event.key === key || event.key === null) preference.value = readPreference()
}
watchEffect(() => {
  const automatic = systemDark.value ? 'dark' : 'light'
  document.documentElement.dataset.theme = preference.value === 'system' ? automatic : preference.value
})
system.addEventListener('change', syncSystem)
window.addEventListener('storage', syncTabs)
onUnmounted(() => {
  system.removeEventListener('change', syncSystem)
  window.removeEventListener('storage', syncTabs)
})
</script>

<template>
  <div class="themes" role="radiogroup" aria-label="Tema">
    <label v-for="option in preferences" :key="option.id" :title="option.label">
      <input type="radio" name="theme" :aria-label="option.label" :checked="preference === option.id"
        @change="select(option.id)">
      <Icon :name="option.id" />
    </label>
  </div>
</template>

<style scoped>
.themes { display: flex; padding: 2px; margin-inline: 8px; border-radius: 8px; background: var(--soft) }
label { position: relative; display: grid; place-items: center; width: 34px; height: 29px; color: var(--quiet); border-radius: 6px }
input { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer }
label:hover { color: var(--ink) }
label:has(:checked) { color: var(--accent); background: var(--surface); box-shadow: 0 1px 3px #001c2324 }
label:has(:focus-visible) { outline: 2px solid var(--focus) }
svg { width: 16px; height: 16px }
@media (max-width: 570px) {
  .themes { margin-inline: 3px }
  label { width: 31px; height: 32px }
}
</style>
