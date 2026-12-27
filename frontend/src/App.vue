<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

interface Cell { stars: number; attacks: number; missed: number }
interface Player {
  tag: string
  name: string
  stars: number
  conceded: number
  destruction: number | null
  attacks: number
  missed: number
  score: number
  current: boolean
  selected: boolean
  cells: (Cell | null)[]
}
interface Report {
  clans: { tag: string; name: string }[]
  seasons: string[]
  events: string[]
  rounds: { war_tag: string; event: string; round_number: number; opponent: string }[]
  players: Player[]
}

const report = ref<Report>()
const clan = ref('')
const season = ref('')
const eventDate = ref('')
const size = ref(15)
const search = ref('')
const mode = ref('all')
const loading = ref(false)
const failed = ref(false)
const players = computed(() => report.value?.players ?? [])
const lineup = computed(() => players.value.filter(p => p.selected))
const missed = computed(() => players.value.reduce((sum, p) => sum + p.missed, 0))
const visible = computed(() => players.value.filter(p => {
  if (mode.value === 'lineup' && !p.selected) return false
  if (mode.value === 'missed' && !p.missed) return false
  return (p.name + ' ' + p.tag).toLowerCase().includes(search.value.trim().toLowerCase())
}))

async function load(reset?: 'clan' | 'season') {
  if (reset === 'clan') season.value = ''
  if (reset) {
    eventDate.value = ''
    search.value = ''
    mode.value = 'all'
  }
  loading.value = true
  failed.value = false
  try {
    const query = new URLSearchParams({ clan: clan.value, season: season.value,
      event: eventDate.value, size: String(size.value) })
    const response = await fetch('/api/history?' + query)
    if (!response.ok) throw new Error()
    report.value = await response.json()
    if (!clan.value) clan.value = report.value?.clans[0]?.tag ?? ''
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

function cellLabel(cell: Cell | null) {
  if (!cell) return 'Sin convocar'
  return cell.stars + ' estrellas · ' + cell.attacks + ' ataques · ' + cell.missed + ' perdidos'
}

function reason(p: Player) {
  if (!p.current) return 'Fuera del clan'
  if (!p.attacks) return 'Sin ataques'
  return p.selected ? 'Titular' : 'Reserva'
}

onMounted(() => load())
</script>

<template>
  <header>
    <div class="bar">
      <svg viewBox="0 0 42 46" width="36" height="40" aria-hidden="true">
        <path fill="#ffd76a" d="M1 2h40v19q0 15-20 24Q1 36 1 21z"/>
        <path fill="#142843" d="M6 7h30v14q0 11-15 19Q6 32 6 21z"/>
        <path fill="#ffd76a" d="m21 10 3 8 9 .5-7 5 2 9-7-5-7 5 2-9-7-5 9-.5z"/>
      </svg>
      <strong>ClashWar<span>Analytics</span></strong>
      <button :disabled="loading" @click="load()">↻ Actualizar</button>
    </div>
  </header>
  <main :aria-busy="loading">
    <p v-if="failed" role="alert">No se pudo leer el histórico. Revisa la base local y vuelve a actualizar.</p>
    <p v-else-if="!report">Cargando histórico…</p>
    <p v-else-if="!report.clans.length" role="status">
      Todavía no hay ligas completas. Genera un informe con /cwl o main.py y pulsa Actualizar.
    </p>
    <template v-else>
      <section class="controls">
        <div>
          <div class="kicker">Liga de clanes</div>
          <h1>Rendimiento por ronda</h1>
        </div>
        <fieldset :disabled="loading">
          <label>Clan
            <select v-model="clan" @change="load('clan')">
              <option v-for="c in report.clans" :key="c.tag" :value="c.tag">{{ c.name }} · {{ c.tag }}</option>
            </select>
          </label>
          <label>Temporada
            <select v-model="season" @change="load('season')">
              <option value="">Todas</option>
              <option v-for="s in report.seasons" :key="s">{{ s }}</option>
            </select>
          </label>
          <label>Inicio de liga
            <select v-model="eventDate" @change="load()">
              <option value="">Todas</option>
              <option v-for="date in report.events" :key="date">{{ date }}</option>
            </select>
          </label>
        </fieldset>
      </section>

      <section class="strategy">
        <div>
          <h2>Alineación sugerida · {{ lineup.length }} de {{ size }}</h2>
          <p>La nota divide las estrellas entre los ataques disponibles. Cada ataque perdido cuenta como cero.
            Solo entran jugadores de la última plantilla con al menos un ataque realizado.</p>
          <details>
            <summary>¿Cómo se resuelven los empates?</summary>
            Primero se prioriza el número de ataques realizados, luego la destrucción media y por último
            la etiqueta del jugador en orden alfabético. La defensa se muestra como referencia.
            Una muestra pequeña puede favorecer a quien ha jugado pocas rondas.
          </details>
        </div>
        <label>Plazas
          <select v-model.number="size" :disabled="loading" @change="load()">
            <option v-for="n in 30" :key="n" :value="n">{{ n }}</option>
          </select>
        </label>
      </section>

      <section class="board">
        <div class="toolbar">
          <div role="group" aria-label="Mostrar jugadores">
            <button v-for="[key, title] in [['all', 'Todos'], ['lineup', 'Titulares'], ['missed', 'Ataques perdidos · ' + missed]]"
              :key="key" :aria-pressed="mode === key" @click="mode = key">
              {{ title }}
            </button>
          </div>
          <input v-model="search" type="search" placeholder="Buscar por nombre o #tag" aria-label="Buscar jugador">
        </div>
        <div class="legend">
          <b>Estrellas</b>
          <span v-for="n in [0,1,2,3]" :key="n" class="tile" :class="'s' + n">{{ n }}</span>
          <span class="key"><span class="tile miss">×</span> Perdido</span>
          <span class="key"><span class="tile">–</span> Sin convocar</span>
        </div>
        <div v-if="visible.length" class="scroll" tabindex="0" role="region" aria-label="Mapa de ataques">
          <table>
            <thead>
              <tr>
                <th scope="col">Jugador</th>
                <th scope="col">Rol</th><th scope="col">Nota</th>
                <th v-for="r in report.rounds" :key="r.war_tag" scope="col" :title="r.event + ' · ' + r.opponent">
                  <small v-if="!eventDate && report.events.length > 1">{{ r.event }}</small>
                  R{{ r.round_number }}
                </th>
                <th scope="col">Usados</th><th scope="col">Perdidos</th><th scope="col">Estrellas</th>
                <th scope="col">Destr. media</th><th scope="col">Cedidas</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="p in visible" :key="p.tag">
                <th scope="row">{{ p.name }}<small>{{ p.tag }}</small></th>
                <td><span :class="{starter: p.selected}">{{ reason(p) }}</span></td>
                <td><b>{{ p.score.toFixed(2) }}</b></td>
                <td v-for="(cell, i) in p.cells" :key="i">
                  <span class="tile" :class="cell && (cell.missed ? 'miss' : 's' + Math.min(cell.stars, 3))"
                    :title="report.rounds[i].opponent + ' · ' + cellLabel(cell)">
                    <span aria-hidden="true">{{ !cell ? '–' : cell.missed ? '×' : cell.stars }}</span>
                    <span class="sr">{{ cellLabel(cell) }}</span>
                  </span>
                </td>
                <td>{{ p.attacks }}</td><td :class="{lost: p.missed}">{{ p.missed }}</td>
                <td>{{ p.stars }}</td><td>{{ p.destruction == null ? '–' : p.destruction.toFixed(1) + '%' }}</td>
                <td>{{ p.conceded }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else role="status">No hay jugadores que coincidan con estos filtros.</p>
      </section>
    </template>
  </main>
</template>
