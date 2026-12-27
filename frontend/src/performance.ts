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
  public_sheet_url: string | null
  clans: { tag: string; name: string }[]
  seasons: string[]
  events: string[]
  rounds: { war_tag: string; event: string; round_number: number; opponent: string; active: boolean }[]
  players: Player[]
  totals: Metrics
}

export type Metric = keyof Metrics
export type SortKey = Metric | 'name' | 'town_hall' | 'score'
export interface Column { key: Metric; title: string; short: string; mobile?: string; tablet?: string; breakdown?: boolean }
export const columns: Column[] = [
  { key: 'attacks', title: 'Ataques utilizados', short: 'Ataques', mobile: 'Atq.' },
  { key: 'triples', title: 'Ataques de 3 ★', short: '3 ★', breakdown: true },
  { key: 'doubles', title: 'Ataques de 2 ★', short: '2 ★', breakdown: true },
  { key: 'singles', title: 'Ataques de 1 ★', short: '1 ★', breakdown: true },
  { key: 'zeros', title: 'Ataques de 0 ★', short: '0 ★', breakdown: true },
  { key: 'stars', tablet: '★ Gan.', title: 'Estrellas ganadas', short: 'Estrellas', mobile: '★ Gan.' },
  { key: 'destruction', title: 'Destrucción media', short: 'Destr.' },
  { key: 'avg_attack', title: 'Promedio de ataque', short: 'Prom.' },
  { key: 'defenses', tablet: 'Def.', title: 'Defensas', short: 'Defensas' },
  { key: 'conceded', tablet: '★ Rec.', title: 'Estrellas recibidas', short: '★ recibidas', mobile: '★ Rec.' },
  { key: 'damage_received', title: 'Destrucción recibida', short: 'Destr.' },
  { key: 'avg_defense', title: 'Promedio de defensa', short: 'Prom.' },
  { key: 'avg_total', tablet: 'Prom.', title: 'Promedio total', short: 'Prom. total' },
  { key: 'net_balance', tablet: 'Balance', title: 'Balance neto', short: 'Balance neto', mobile: 'Neto' },
]

export function sign(value: number | null) {
  return !value ? '' : value > 0 ? 'positive' : 'negative'
}

export function decimal(value: number, precision = 2) {
  return value.toFixed(precision).replace('.', ',')
}

export function format(row: Metrics, key: Metric) {
  const value = row[key]
  if (value == null) return 'N/D'
  if (key === 'attacks') return value + '/' + row.available
  if (key === 'damage_received' || key === 'destruction') return decimal(value, 1) + '%'
  const prefix = (key === 'avg_total' || key === 'net_balance') && value > 0 ? '+' : ''
  return prefix + (key.startsWith('avg_') ? decimal(value) : String(value))
}

export function compare(a: Player, b: Player, key: SortKey, descending: boolean) {
  const left = a[key]
  const right = b[key]
  if (left == null || right == null) return Number(left == null) - Number(right == null)
  // Stable sort preserves the API's lineup tie-breaks (attacks, destruction, tag).
  if (key === 'score' && left === right) return 0
  const order = typeof left === 'string' ? left.localeCompare(String(right), 'es') : left - Number(right)
  return order * (descending ? -1 : 1) || a.name.localeCompare(b.name, 'es') || a.tag.localeCompare(b.tag)
}
