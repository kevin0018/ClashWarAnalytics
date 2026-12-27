export interface Cell { stars: number; attacks: number; missed: number; pending: number }
export interface Metrics {
  attacks: number
  available: number
  pending: number
  missed: number
  stars: number
  triples: number | null
  doubles: number | null
  singles: number | null
  zeros: number | null
  destruction: number | null
  avg_attack: number | null
  defenses: number | null
  conceded: number
  avg_defense: number | null
  damage_received: number | null
  net_balance: number | null
  avg_total: number | null
}
export interface Player extends Metrics {
  tag: string
  name: string
  town_hall: number | null
  score: number
  current: boolean
  selected: boolean
  cells: (Cell | null)[]
}
export interface Report {
  clans: { tag: string; name: string }[]
  seasons: string[]
  events: string[]
  rounds: { war_tag: string; event: string; round_number: number; opponent: string; active: boolean }[]
  players: Player[]
  totals: Metrics
}

export type Metric = keyof Metrics
export type SortKey = Metric | 'name' | 'town_hall' | 'score'
interface Column { key: Metric; title: string; short: string; compact?: boolean }
export const columns: Column[] = [
  { key: 'attacks', title: 'Ataques utilizados', short: 'Ataques', compact: true },
  { key: 'triples', title: 'Tres estrellas', short: '3 ★' },
  { key: 'doubles', title: 'Dos estrellas', short: '2 ★' },
  { key: 'singles', title: 'Una estrella', short: '1 ★' },
  { key: 'zeros', title: 'Cero estrellas', short: '0 ★' },
  { key: 'stars', title: 'Estrellas ganadas', short: 'Estrellas', compact: true },
  { key: 'destruction', title: 'Destrucción media', short: 'Destr.' },
  { key: 'avg_attack', title: 'Promedio de ataque', short: 'Prom.' },
  { key: 'defenses', title: 'Defensas', short: 'Defensas' },
  { key: 'conceded', title: 'Estrellas recibidas', short: 'Estrellas', compact: true },
  { key: 'damage_received', title: 'Destrucción recibida', short: 'Destr.' },
  { key: 'avg_defense', title: 'Promedio de defensa', short: 'Prom.' },
  { key: 'avg_total', title: 'Promedio total', short: 'Prom. total' },
  { key: 'net_balance', title: 'Balance neto', short: 'Balance', compact: true },
]

export function sign(value: number | null) {
  return !value ? '' : value > 0 ? 'positive' : 'negative'
}

export function format(row: Metrics, key: Metric) {
  const value = row[key]
  if (value == null) return 'N/D'
  if (key === 'attacks') return value + '/' + row.available
  if (key === 'damage_received' || key === 'destruction') return value.toFixed(1) + '%'
  const prefix = (key === 'avg_total' || key === 'net_balance') && value > 0 ? '+' : ''
  return prefix + (key.startsWith('avg_') ? value.toFixed(2) : String(value))
}

export function compare(a: Player, b: Player, key: SortKey, descending: boolean) {
  const left = a[key]
  const right = b[key]
  if (left == null || right == null) return Number(left == null) - Number(right == null)
  const order = typeof left === 'string' ? left.localeCompare(String(right), 'es') : left - Number(right)
  return order * (descending ? -1 : 1) || a.name.localeCompare(b.name, 'es') || a.tag.localeCompare(b.tag)
}
