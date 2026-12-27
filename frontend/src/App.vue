<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import FrequencyCell from './FrequencyCell.vue'
import ThemePicker from './ThemePicker.vue'
import Icon from './Icon.vue'
import MetricDetails from './MetricDetails.vue'
import { columns, compare, decimal, format, sign, type Cell, type Player, type Report, type SortKey } from './performance'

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
const narrow = matchMedia('(max-width: 759px)')
const tablet = matchMedia('(max-width: 1079px)')
const compact = ref(narrow.matches)
const reduced = ref(tablet.matches)
const showTotals = ref(false)
const table = ref<HTMLTableElement>()
const resize = () => {
  compact.value = narrow.matches
  reduced.value = tablet.matches
}
const groups = [
  { title: 'Resultado', icon: 'cup', metrics: columns.slice(12) },
  { title: 'Ataque', icon: 'attack', metrics: columns.slice(0, 8) },
  { title: 'Defensa', icon: 'defense', metrics: columns.slice(8, 12) },
] as const
const visibleGroups = computed(() => groups.map(group => ({
  ...group,
  metrics: group.metrics.filter(c => compact.value ? c.mobile : !reduced.value || !c.breakdown),
})))
const fields = computed(() => visibleGroups.value.flatMap(g => g.metrics))
const playerSpan = computed(() => compact.value ? 1 : 2)
const extras = computed(() => columns.filter(c => !fields.value.includes(c)))
const span = computed(() => fields.value.length + playerSpan.value)
const players = computed(() => report.value?.players ?? [])
const current = computed(() => report.value?.clans.find(c => c.tag === clan.value))
const visible = computed(() => players.value.filter(p => {
  if (mode.value === 'lineup' && !p.selected) return false
  if (mode.value === 'missed' && !p.missed) return false
  if (mode.value === 'pending' && !p.pending) return false
  return (p.name + ' ' + p.tag).toLowerCase().includes(search.value.trim().toLowerCase())
}).sort((a, b) => compare(a, b, sortKey.value, descending.value)))

const leagueDate = new Intl.DateTimeFormat('es-ES', {
  day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
})
function leagueLabel(date: string) {
  if (!date) return 'Todas las ligas'
  // Some older events have only a season label, without a specific start day.
  const day = new Date(date)
  const dated = /^\d{4}-\d{2}-\d{2}$/.test(date) && Number.isFinite(day.getTime()) && day.toISOString().startsWith(date)
  return 'CWL · ' + (dated ? leagueDate.format(day) : date)
}
function attackStatus(p: Player) {
  return p.pending + (p.pending === 1 ? ' pendiente' : ' pendientes') + ' · ' +
    p.missed + (p.missed === 1 ? ' perdido' : ' perdidos')
}

function toggleTotals() {
  showTotals.value = !showTotals.value
  if (showTotals.value && table.value && table.value.getBoundingClientRect().top < 0) {
    table.value.scrollIntoView({ block: 'start' })
  }
}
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
    showTotals.value = false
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
function roundClass(cell: Cell | null) {
  return cell && (cell.pending ? 'waiting' : cell.missed ? 'lost' : 's' + Math.min(cell.stars, 3))
}
function reason(p: Player) {
  if (!p.current) return 'Fuera del clan'
  if (!p.attacks) return 'Sin ataques'
  return p.selected ? 'Titular' : 'Reserva'
}
onMounted(() => {
  narrow.addEventListener('change', resize)
  tablet.addEventListener('change', resize)
  load('clan')
})
onUnmounted(() => {
  narrow.removeEventListener('change', resize)
  tablet.removeEventListener('change', resize)
})
</script>

<template>
  <header>
    <div class="bar">
      <strong class="brand" aria-label="ClashWarAnalytics">
        <svg viewBox="0 0 32 32" width="26" height="26" aria-hidden="true">
          <path fill="currentColor" d="M1 3h7v13l5 4V8h6v12l5-4V3h7v17L16 31 1 20zM16 0l4 3-4 4-4-4z"/>
        </svg>
        <span>ClashWar<i>Analytics</i></span>
      </strong>
      <a v-if="report?.public_sheet_url" class="sheet-link" :href="report.public_sheet_url"
        target="_blank" rel="noopener noreferrer" title="Abrir el histórico en Google Sheets">
        Ver Excel<Icon name="external" />
      </a>
      <ThemePicker />
      <button title="Actualizar" aria-label="Actualizar" :disabled="loading" @click="load()"><Icon name="reload" /></button>
      <button title="Ayuda" aria-label="Información" popovertarget="info"><Icon name="info" /></button>
      <aside id="info" popover aria-label="Cómo leer la tabla">
        <h2>Cómo leer la tabla</h2>
        <p><b>Ataques</b> indica cuántos se han usado de los disponibles. Los pendientes pasan a perdidos al cerrar la guerra.</p>
        <p><b>Prom. total</b> resta las estrellas recibidas por defensa a las ganadas por ataque.</p>
        <p><b>Balance neto</b> resta las estrellas recibidas a las ganadas.</p>
        <p><b>3, 2, 1 y 0 ★</b> muestran el número de ataques de cada resultado. La intensidad indica su proporción entre los ataques realizados por ese jugador.</p>
        <p><b>N/D</b> indica que faltan datos. Sin defensas no hay promedio total ni balance.</p>
        <p><b>Alineación</b> ordena a los miembros con ataques por estrellas por ataque realizado o perdido. Desempata por ataques, destrucción media y etiqueta.</p>
        <p>El total del clan incluye a todos los jugadores, incluso con filtros. Los datos se actualizan al ejecutar <b>/cwl</b>.</p>
      </aside>
    </div>
  </header>
  <main :aria-busy="loading">
    <p v-if="failed" role="alert">No se pudo leer el histórico. Revisa la base local y vuelve a actualizar.</p>
    <p v-else-if="!report">Cargando histórico…</p>
    <p v-else-if="!report.clans.length" role="status">Todavía no hay rondas. Ejecuta /cwl y pulsa Actualizar.</p>
    <template v-else>
      <div class="toolbar">
        <svg class="emblem" viewBox="0 0 84 88" aria-hidden="true">
          <path fill="currentColor" d="M7 12h16v13h11V8h16v17h11V12h16v43L42 82 7 55z"/>
          <path fill="var(--page)" d="m18 51 24-19 24 19-9 7-15-12-15 12zm15 12 9-7 9 7-9 7z"/>
        </svg>
        <div class="context">
          <label class="picker clan">
            <span>{{ current?.name }}</span><Icon name="down" />
            <select v-model="clan" aria-label="Clan" :disabled="loading" @change="load('clan')">
              <option v-for="c in report.clans" :key="c.tag" :value="c.tag">{{ c.name }} · {{ c.tag }}</option>
            </select>
          </label>
          <label class="picker league">
            <Icon name="calendar" />{{ leagueLabel(eventDate) }}<Icon name="down" />
            <select v-model="eventDate" aria-label="Inicio de liga" :disabled="loading" @change="load('event')">
              <option value="">Todas las ligas</option>
              <option v-for="date in report.events" :key="date" :value="date">{{ leagueLabel(date) }}</option>
            </select>
          </label>
        </div>
        <div class="tools">
          <label v-if="!reduced" class="search">
            <Icon name="search" />
            <input v-model="search" type="search" placeholder="Jugador o #tag" aria-label="Buscar jugador">
          </label>
          <button class="pending" :aria-pressed="mode === 'pending'" @click="selectMode('pending')">
            <Icon name="pending" /><b>{{ report.totals.pending }}</b> {{ report.totals.pending === 1 ? 'pendiente' : 'pendientes' }}
          </button>
          <button class="missed" :aria-pressed="mode === 'missed'" @click="selectMode('missed')">
            <Icon name="missed" /><b>{{ report.totals.missed }}</b> {{ report.totals.missed === 1 ? 'perdido' : 'perdidos' }}
          </button>
          <button class="filter-toggle" :aria-expanded="filters" @click="filters = !filters">
            <Icon name="filters" />Filtros
            <span v-if="search || season || heatmap || mode === 'lineup'" aria-label="Filtros activos">•</span>
          </button>
        </div>
      </div>
      <div v-if="filters" class="filters">
        <input v-if="reduced" v-model="search" type="search" placeholder="Jugador o #tag" aria-label="Buscar jugador">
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
      </div>

      <table ref="table" aria-label="Rendimiento del clan">
        <colgroup>
          <col class="player-name">
          <col v-if="!compact" class="th">
        </colgroup>
        <colgroup v-for="group in visibleGroups" :key="group.icon">
          <col v-for="c in group.metrics" :key="c.key" :class="[c.key, { breakdown: c.breakdown }]">
        </colgroup>
        <thead>
          <tr v-if="!compact" class="groups">
            <th :colspan="playerSpan" class="count" scope="colgroup">
              <Icon name="team" />{{ visible.length }} {{ visible.length === 1 ? 'jugador' : 'jugadores' }}
            </th>
            <th v-for="group in visibleGroups" :key="group.icon" :colspan="group.metrics.length" scope="colgroup" :class="group.icon">
              <Icon :name="group.icon" />{{ group.title }}
            </th>
          </tr>
          <tr class="labels">
            <th :aria-sort="direction('name')">
              <button @click="sort('name')">
                <span class="rank" aria-hidden="true">#</span>Jugador{{ compact ? ' (' + visible.length + ')' : '' }}
                <Icon v-if="sortKey === 'name'" name="sort" class="arrow" />
              </button>
            </th>
            <th v-if="!compact" :aria-sort="direction('town_hall')">
              <button title="Nivel de ayuntamiento" @click="sort('town_hall')">
                TH<Icon v-if="sortKey === 'town_hall'" name="sort" class="arrow" />
              </button>
            </th>
            <th v-for="c in fields" :key="c.key" :class="c.key" :aria-sort="direction(c.key)">
              <button :title="c.title" :aria-label="c.title" @click="sort(c.key)">
                <template v-if="c.breakdown">{{ c.short[0] }}<Icon name="star" /></template>
                <template v-else-if="compact">{{ c.mobile }}</template>
                <template v-else-if="c.tablet">
                  <span class="full-label">{{ c.short }}</span><span class="short-label">{{ c.tablet }}</span>
                </template>
                <template v-else>{{ c.short }}</template>
                <Icon v-if="sortKey === c.key" name="sort" class="arrow" />
              </button>
            </th>
          </tr>
          <tr class="totals">
            <th :colspan="playerSpan" scope="row">
              <button v-if="reduced" :aria-expanded="showTotals" @click="toggleTotals">Total clan<Icon name="down" /></button>
              <template v-else><Icon name="defense" />Total clan</template>
            </th>
            <td v-for="c in fields" :key="c.key" :class="c.key">
              <span v-if="c.key === 'attacks'">{{ report.totals.attacks }}/<wbr>{{ report.totals.available }}</span>
              <span v-else :class="(c.key === 'avg_total' || c.key === 'net_balance') && sign(report.totals[c.key])">
                {{ format(report.totals, c.key) }}
              </span>
            </td>
          </tr>
        </thead>
        <tbody>
          <tr v-if="reduced && showTotals" class="detail">
            <td :colspan="span"><MetricDetails :row="report.totals" :fields="extras" /></td>
          </tr>
          <template v-for="(p, index) in visible" :key="p.tag">
            <tr class="player" :class="{ open: opened === p.tag }" @click="opened = opened === p.tag ? '' : p.tag">
              <th scope="row">
                <button :aria-expanded="opened === p.tag" :aria-label="'Detalle de ' + p.name + (compact ? ', TH ' + (p.town_hall ?? 'N/D') : '')">
                  <span class="rank">{{ index + 1 }}</span>
                  <span class="identity">
                    <span class="name">{{ p.name }}</span>
                    <small v-if="compact">TH {{ p.town_hall ?? 'N/D' }}</small>
                    <small v-if="mode === 'lineup'">{{ decimal(p.score) }} ★</small>
                  </span>
                  <Icon name="down" />
                </button>
              </th>
              <td v-if="!compact" class="th">{{ p.town_hall ?? 'N/D' }}</td>
              <td v-for="c in fields" :key="c.key" :class="[c.key, { dim: c.breakdown && p[c.key] === 0 }]"
                :aria-label="c.key === 'attacks' ? format(p, c.key) + ', ' + attackStatus(p) : undefined">
                <span v-if="c.key === 'attacks'" class="used" :title="attackStatus(p)"
                  :class="{ waiting: p.pending, lost: p.missed && !p.pending }">
                  {{ format(p, c.key) }}
                  <Icon v-if="p.pending || p.missed" :name="p.pending ? 'pending' : 'missed'" />
                </span>
                <FrequencyCell v-else-if="c.breakdown" :row="p" :field="c.key" />
                <span v-else-if="c.key === 'net_balance' || c.key === 'avg_total'" :class="sign(p[c.key])">
                  {{ format(p, c.key) }}
                </span>
                <template v-else>{{ format(p, c.key) }}</template>
              </td>
            </tr>
            <tr v-if="opened === p.tag || heatmap" class="detail">
              <td :colspan="span">
                <div v-if="opened === p.tag" class="player-info">
                  <b>{{ p.name }} · {{ p.tag }}</b>
                  <span>{{ attackStatus(p) }}</span>
                  <span>{{ reason(p) }} · {{ decimal(p.score) }} ★ por oportunidad</span>
                </div>
                <MetricDetails v-if="reduced && opened === p.tag" :row="p" :fields="extras" />
                <div class="map" :class="{ single: eventDate }" :aria-label="'Rondas de ' + p.name">
                  <span v-for="(cell, i) in p.cells" :key="i" :title="report.rounds[i].opponent + ' · ' + cellLabel(cell)">
                    <small v-if="!eventDate">{{ report.rounds[i].event }}</small>
                    R{{ report.rounds[i].round_number }}
                    <b :class="roundClass(cell)">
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
    </template>
  </main>
</template>
