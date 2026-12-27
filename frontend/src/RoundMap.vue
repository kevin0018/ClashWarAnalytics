<script setup lang="ts">
import type { Cell, Player, Report } from './performance'

defineProps<{ player: Player; rounds: Report['rounds']; single: boolean }>()

function cellLabel(cell: Cell | null) {
  if (!cell) return 'Sin convocar'
  if (cell.pending) return 'Pendiente'
  return cell.missed ? 'Perdido' : cell.stars + ' estrellas'
}
function roundClass(cell: Cell | null) {
  return cell && (cell.pending ? 'waiting' : cell.missed ? 'lost' : 's' + Math.min(cell.stars, 3))
}
</script>

<template>
  <div class="map" :class="{ single }" :aria-label="'Rondas de ' + player.name">
    <span v-for="(cell, i) in player.cells" :key="i" :title="rounds[i].opponent + ' · ' + cellLabel(cell)">
      <small v-if="!single">{{ rounds[i].event }}</small>
      R{{ rounds[i].round_number }}
      <b :class="roundClass(cell)">
        {{ !cell ? '–' : cell.pending ? 'Pend.' : cell.missed ? '×' : cell.stars + ' ★' }}
      </b>
    </span>
  </div>
</template>
