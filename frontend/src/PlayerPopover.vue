<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import Icon from './Icon.vue'
import MetricDetails from './MetricDetails.vue'
import { columns, decimal, type Player } from './performance'

const props = defineProps<{ player: Player; trigger: HTMLButtonElement; attackStatus: string }>()
const emit = defineEmits<{ close: [] }>()
const panel = ref<HTMLElement>()
const closeButton = ref<HTMLButtonElement>()
const row = props.trigger.closest('tr')
const header = props.trigger.closest('table')?.tHead
const result = columns.slice(12)
const attack = columns.slice(0, 8).filter(c => !c.breakdown)
const defense = columns.slice(8, 12)
const breakdown = columns.filter(c => c.breakdown)
const reason = computed(() => {
  if (!props.player.current) return 'Fuera del clan'
  if (!props.player.attacks) return 'Sin ataques'
  return props.player.selected ? 'Titular' : 'Reserva'
})

// Keep the name column available for switching players. Narrow screens use a bottom sheet.
function position() {
  const box = panel.value
  if (!box) return
  const anchor = props.trigger.getBoundingClientRect()
  const viewport = document.documentElement
  const visibleTop = Math.max(0, header?.getBoundingClientRect().bottom ?? 0)
  if (anchor.bottom <= visibleTop || anchor.top >= viewport.clientHeight) {
    emit('close')
    return
  }
  const gap = 8
  const left = Math.min(anchor.right + gap, viewport.clientWidth - box.offsetWidth - gap)
  const top = Math.min(anchor.top - gap, viewport.clientHeight - box.offsetHeight - gap)
  box.style.setProperty('--left', Math.max(gap, left) + 'px')
  box.style.setProperty('--top', Math.max(gap, top) + 'px')
}
const observer = new ResizeObserver(position)
function outside(event: Event) {
  const target = event.target as Node
  if (!panel.value?.contains(target) && !row?.contains(target)) emit('close')
}
function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    event.preventDefault()
    emit('close')
  } else if (event.key === 'Tab') {
    // Continue in the table's tab order, even though the panel lives after it.
    props.trigger.focus({ preventScroll: true })
    emit('close')
  }
}
onMounted(() => {
  const box = panel.value!
  box.showPopover()
  position()
  closeButton.value?.focus({ preventScroll: true })
  observer.observe(box)
  observer.observe(props.trigger)
  window.addEventListener('resize', position)
  window.addEventListener('scroll', position, true)
  document.addEventListener('click', outside, true)
  document.addEventListener('focusin', outside)
  document.addEventListener('keydown', onKeydown)
})
onBeforeUnmount(() => {
  observer.disconnect()
  window.removeEventListener('resize', position)
  window.removeEventListener('scroll', position, true)
  document.removeEventListener('click', outside, true)
  document.removeEventListener('focusin', outside)
  document.removeEventListener('keydown', onKeydown)
  if (panel.value?.contains(document.activeElement) || document.activeElement === document.body) {
    props.trigger.focus({ preventScroll: true })
  }
})
</script>

<template>
  <section id="player-detail" ref="panel" class="player-popover" popover="manual"
    role="dialog" aria-labelledby="player-title">
    <header class="player-info">
      <div>
        <h2 id="player-title">{{ player.name }} <small>{{ player.tag }}</small></h2>
        <p>TH {{ player.town_hall ?? 'N/D' }} · {{ reason }} · {{ decimal(player.score) }} ★ por oportunidad</p>
      </div>
      <button ref="closeButton" aria-label="Cerrar detalle" @click="emit('close')"><Icon name="close" /></button>
    </header>
    <MetricDetails class="result" :row="player" :fields="result" />
    <div class="comparison">
      <div>
        <h3><Icon name="attack" />Ataque</h3>
        <MetricDetails :row="player" :fields="attack" />
      </div>
      <div>
        <h3><Icon name="defense" />Defensa</h3>
        <MetricDetails :row="player" :fields="defense" />
      </div>
    </div>
    <MetricDetails class="breakdown" :row="player" :fields="breakdown" />
    <div class="rounds">
      <h3>Rondas</h3>
      <span>{{ attackStatus }}</span>
    </div>
    <slot />
  </section>
</template>

<style>
.player-popover {
  position: fixed; inset: var(--top) auto auto var(--left); margin: 0;
  width: min(460px, 100% - 16px); max-height: calc(100dvh - 16px); overflow: auto;
  overscroll-behavior: contain; padding: 0 16px 16px; border: 1px solid var(--line); border-radius: 12px;
  background: var(--surface); color: var(--ink); box-shadow: 0 12px 36px #00151d38, 0 2px 6px #00151d19;
  font-size: 13px;
}
.player-info {
  position: sticky; top: 0; z-index: 1; background: var(--surface);
  display: flex; justify-content: space-between; align-items: center; gap: 8px; padding-block: 12px;
}
.player-info h2 { font: 700 22px/1.2 var(--display); letter-spacing: -.04em; overflow-wrap: anywhere }
.player-info small { font: 500 12px var(--numbers); color: var(--quiet); margin-left: 4px; letter-spacing: 0 }
.player-info p { margin-top: 3px; font-size: 12px; color: var(--text) }
.player-info button { flex: none; width: 36px; margin-right: -6px; color: var(--quiet) }
.player-info button:hover { color: var(--ink); background: var(--hover) }
.player-popover dl { gap: 6px }
.player-popover dl > div { display: flex; justify-content: space-between; align-items: baseline; gap: 4px }
.player-popover dd { margin: 0; font: 500 13px var(--numbers) }
.player-popover .result { grid-template-columns: 1fr 1fr; gap: 22px; background: var(--result); padding: 7px 10px; border-radius: 6px }
.player-popover .result dd { font: 700 18px var(--display) }
.player-popover .comparison { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; margin: 13px 0 }
.player-popover h3 { margin: 0; font: 700 14px var(--display) }
.player-popover h3 svg { width: 16px; height: 16px; margin: -2px 6px 0 0; color: var(--accent) }
.player-popover .comparison dl { margin-top: 7px; grid-template-columns: 1fr }
.player-popover .breakdown { grid-template-columns: repeat(4, 1fr) }
.player-popover .breakdown > div { display: block; text-align: center }
.player-popover .breakdown dt { font-size: 11px; text-wrap: balance }
.player-popover .breakdown dd { display: block; margin-top: 4px }
.player-popover .frequency { width: 100%; border-radius: 4px; overflow: hidden }
.player-popover .rounds { display: flex; justify-content: space-between; align-items: baseline; gap: 6px; margin: 14px 0 7px }
.player-popover .rounds span { color: var(--quiet); font-size: 12px }
.player-popover .map { display: grid; grid-template-columns: repeat(auto-fit, minmax(74px, 1fr)); gap: 5px }
.player-popover .map.single { grid-template-columns: repeat(7, 1fr) }
.player-popover .map > span { width: auto; font-size: 11px; color: var(--quiet) }
.player-popover .map b { display: block; width: 100%; margin: 3px 0 0 }
.player-popover .map b:not(.s3, .s2, .s1) { background: var(--soft) }
@media (max-width: 759px) {
  .player-popover {
    inset: auto 0 max(8px, env(safe-area-inset-bottom)); margin-inline: auto; max-height: 74dvh;
  }
  .player-info button { width: 44px; min-height: 44px }
}
@media (max-width: 460px) {
  .player-popover { padding-inline: 12px }
  .player-popover .comparison, .player-popover .result { gap: 12px }
  .player-popover .comparison dl > div { display: block }
  .player-popover .comparison dt { font-size: 11px }
  .player-popover .breakdown dt { font-size: 10px }
  .player-popover .result > div { display: block }
}
</style>
