<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import Icon from './Icon.vue'
import { columns, compare, format, sign, type Cell, type Player, type Report, type SortKey } from './performance'

const report = ref<Report>()
const clan = ref('')
const season = ref('')
const eventDate = ref('')
const size = ref(15)
const search = ref('')
const mode = ref('all')
const filters = ref(false)
const heatmap = ref(false)
const opened = ref('')
const loading = ref(false)
const failed = ref(false)
const sortKey = ref<SortKey>('net_balance')
const descending = ref(true)
const narrow = matchMedia('(max-width: 1100px)')
const compact = ref(narrow.matches)
const resize = () => { compact.value = narrow.matches }
const fields = computed(() => columns.filter(c => !compact.value || c.compact))
const players = computed(() => report.value?.players ?? [])
const current = computed(() => report.value?.clans.find(c => c.tag === clan.value))
const visible = computed(() => players.value.filter(p => {
  if (mode.value === 'lineup' && !p.selected) return false
  if (mode.value === 'missed' && !p.missed) return false
  if (mode.value === 'pending' && !p.pending) return false
  return (p.name + ' ' + p.tag).toLowerCase().includes(search.value.trim().toLowerCase())
}).sort((a, b) => compare(a, b, sortKey.value, descending.value)))

function sort(key: SortKey) {
  descending.value = key === sortKey.value ? !descending.value : key !== 'name'
  sortKey.value = key
}
function direction(key: SortKey) {
  return key !== sortKey.value ? undefined : descending.value ? 'descending' : 'ascending'
}
function selectMode(value: string) {
  mode.value = mode.value === value ? 'all' : value
  if (value === 'lineup' || sortKey.value === 'score') {
    sortKey.value = mode.value === 'lineup' ? 'score' : 'net_balance'
    descending.value = true
  }
}
async function load(reset?: 'clan' | 'season' | 'event') {
  if (failed.value) {
    clan.value = ''
    reset = 'clan'
  }
  if (reset === 'clan') season.value = ''
  if (reset && reset !== 'event') eventDate.value = ''
  if (reset) {
    search.value = ''
    mode.value = 'all'
    if (sortKey.value === 'score') sortKey.value = 'net_balance'
    opened.value = ''
  }
  loading.value = true
  failed.value = false
  try {
    const query = new URLSearchParams({ clan: clan.value, season: season.value,
      event: eventDate.value, size: String(size.value), latest: String(reset === 'clan') })
    const response = await fetch('/api/history?' + query)
    if (!response.ok) throw new Error()
    const result: Report = await response.json()
    report.value = result
    if (!clan.value) clan.value = result.clans[0]?.tag ?? ''
    if (reset === 'clan') eventDate.value = result.events?.[0] ?? ''
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}
function cellLabel(cell: Cell | null) {
  if (!cell) return 'Sin convocar'
  if (cell.pending) return 'Pendiente'
  return cell.missed ? 'Perdido' : cell.stars + ' estrellas'
}
function reason(p: Player) {
  if (!p.current) return 'Fuera del clan'
  if (!p.attacks) return 'Sin ataques'
  return p.selected ? 'Titular' : 'Reserva'
}
onMounted(() => {
  narrow.addEventListener('change', resize)
  load('clan')
})
onUnmounted(() => narrow.removeEventListener('change', resize))
</script>

<template>
  <header>
    <div class="bar">
      <Icon name="crest" /><strong>ClashWar<span>Analytics</span></strong>
      <button title="Actualizar" aria-label="Actualizar" :disabled="loading" @click="load()"><Icon name="reload" /></button>
      <button title="Información" aria-label="Información" popovertarget="info"><Icon name="info" /></button>
      <aside id="info" popover aria-label="Cómo leer la tabla">
        <h2>Cómo leer la tabla</h2>
        <p><b>Ataque</b> · Estrellas ganadas por ataque realizado.</p>
        <p><b>Defensa</b> · Estrellas recibidas por defensa. Cuantas menos, mejor.</p>
        <p><b>Promedio total</b> = promedio de ataque − promedio de defensa.</p>
        <p><b>Balance neto</b> = estrellas ganadas − estrellas recibidas.</p>
        <p><b>N/D</b> · Sin datos suficientes. Los promedios del clan usan todas las acciones.</p>
        <p>Los pendientes pasan a perdidos al cerrar la guerra. El panel refleja la última ejecución de /cwl.</p>
      </aside>
    </div>
  </header>
  <main :aria-busy="loading">
    <p v-if="failed" role="alert">No se pudo leer el histórico. Revisa la base local y vuelve a actualizar.</p>
    <p v-else-if="!report">Cargando histórico…</p>
    <p v-else-if="!report.clans.length" role="status">Todavía no hay rondas. Ejecuta /cwl y pulsa Actualizar.</p>
    <template v-else>
      <div class="toolbar">
        <label class="picker">
          {{ current?.name }} <Icon name="down" />
          <select v-model="clan" aria-label="Clan" :disabled="loading" @change="load('clan')">
            <option v-for="c in report.clans" :key="c.tag" :value="c.tag">{{ c.name }} · {{ c.tag }}</option>
          </select>
        </label>
        <select v-model="eventDate" aria-label="Inicio de liga" :disabled="loading" @change="load('event')">
          <option value="">Todas las ligas</option>
          <option v-for="date in report.events" :key="date" :value="date">CWL · {{ date }}</option>
        </select>
        <button class="pending" :aria-pressed="mode === 'pending'" @click="selectMode('pending')">
          {{ report.totals.pending }} pendientes
        </button>
        <button class="missed" :aria-pressed="mode === 'missed'" @click="selectMode('missed')">
          {{ report.totals.missed }} perdidos
        </button>
        <button class="filter-toggle" :aria-expanded="filters" @click="filters = !filters">
          <Icon name="filters" /> Filtros{{ search || season || mode === 'lineup' ? ' •' : '' }}
        </button>
      </div>
      <div v-if="filters" class="filters">
        <input v-model="search" type="search" placeholder="Jugador o #tag" aria-label="Buscar jugador">
        <select v-model="season" aria-label="Temporada" :disabled="loading" @change="load('season')">
          <option value="">Todas las temporadas</option>
          <option v-for="s in report.seasons" :key="s">{{ s }}</option>
        </select>
        <button :aria-pressed="heatmap" @click="heatmap = !heatmap">Mapa de rondas</button>
        <button :aria-pressed="mode === 'lineup'" @click="selectMode('lineup')">Alineación sugerida</button>
        <label v-if="mode === 'lineup'">Plazas
          <select v-model.number="size" :disabled="loading" @change="load()">
            <option v-for="n in 30" :key="n" :value="n">{{ n }}</option>
          </select>
        </label>
        <p v-if="mode === 'lineup'">Estrellas por ataque realizado o perdido. Solo miembros con ataques.
          Desempate por ataques, destrucción media y etiqueta.</p>
      </div>

      <div class="board">
        <table>
          <thead>
            <tr class="groups">
              <th :colspan="compact ? 1 : 2">{{ visible.length }} jugadores</th>
              <th :colspan="compact ? 2 : 8"><Icon name="attack" />Ataque</th>
              <th :colspan="compact ? 1 : 4"><Icon name="defense" />Defensa</th>
              <th :colspan="compact ? 1 : 2"><Icon name="cup" />Total</th>
            </tr>
            <tr class="labels">
              <th :aria-sort="direction('name')"><button @click="sort('name')">Jugador</button></th>
              <th v-if="!compact" :aria-sort="direction('town_hall')"><button @click="sort('town_hall')">TH</button></th>
              <th v-for="c in fields" :key="c.key" :class="c.key" :aria-sort="direction(c.key)">
                <button :title="c.title" :aria-label="c.title" @click="sort(c.key)">
                  {{ compact && c.key === 'attacks' ? 'Atq.' : c.short }}
                </button>
              </th>
            </tr>
            <tr class="totals">
              <th :colspan="compact ? 1 : 2" scope="row">Clan</th>
              <td v-for="c in fields" :key="c.key" :class="c.key">
                <span :class="sign(report.totals[c.key])">{{ format(report.totals, c.key) }}</span>
              </td>
            </tr>
          </thead>
          <tbody>
            <template v-for="(p, index) in visible" :key="p.tag">
              <tr class="player" :class="{open: opened === p.tag}" @click="opened = opened === p.tag ? '' : p.tag">
                <th scope="row">
                  <button :aria-expanded="opened === p.tag" :aria-label="'Detalle de ' + p.name">
                    <span class="rank">{{ index + 1 }}</span>
                    <span class="name">{{ p.name }}<small v-if="mode === 'lineup'">{{ p.score.toFixed(2) }}</small></span>
                    <Icon name="down" />
                  </button>
                </th>
                <td v-if="!compact" class="th">{{ p.town_hall ?? 'N/D' }}</td>
                <td v-for="c in fields" :key="c.key" :class="c.key">
                  <span :title="c.key === 'attacks' ? p.pending + ' pendientes · ' + p.missed + ' perdidos' : undefined"
                    :class="[sign(p[c.key]), {waiting: c.key === 'attacks' && p.pending,
                    lost: c.key === 'attacks' && p.missed && !p.pending}]">{{ format(p, c.key) }}</span>
                </td>
              </tr>
              <tr v-if="opened === p.tag || heatmap" class="detail">
                <td :colspan="compact ? 5 : fields.length + 2">
                  <div v-if="opened === p.tag" class="player-info">
                    <b>{{ p.name }} · {{ p.tag }} · TH {{ p.town_hall ?? 'N/D' }}</b>
                    <span>{{ p.pending }} pendientes · {{ p.missed }} perdidos</span>
                    <span>{{ reason(p) }} · {{ p.score.toFixed(2) }} ★ por oportunidad</span>
                  </div>
                  <dl v-if="compact && opened === p.tag">
                    <template v-for="c in columns" :key="c.key">
                      <div><dt>{{ c.title }}</dt><dd :class="sign(p[c.key])">{{ format(p, c.key) }}</dd></div>
                    </template>
                  </dl>
                  <div class="map" :aria-label="'Rondas de ' + p.name">
                    <span v-for="(cell, i) in p.cells" :key="i" :title="report.rounds[i].opponent + ' · ' + cellLabel(cell)">
                      <small v-if="!eventDate">{{ report.rounds[i].event }}</small>
                      R{{ report.rounds[i].round_number }}
                      <b :class="cell && (cell.pending ? 'waiting' : cell.missed ? 'lost' : 's' + Math.min(cell.stars, 3))">
                        {{ !cell ? '–' : cell.pending ? 'Pend.' : cell.missed ? '×' : cell.stars + ' ★' }}
                      </b>
                    </span>
                  </div>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
        <p v-if="!visible.length" role="status">No hay jugadores que coincidan con estos filtros.</p>
      </div>
    </template>
  </main>
</template>
