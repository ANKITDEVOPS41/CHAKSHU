import site from '../../data/site_geometry.json'
export type Method = 'chakshu' | 'line_of_sight' | 'presence' | 'chakshu_no_unknown'
export type Metrics = Record<string, number | null>
export type Summary = {
  scenarios: number
  seed: number
  nominal: Record<Method, Metrics>
  degraded: Record<Method, Metrics>
}
export type Preset = { id: string; name: string; ticks: number }
export type Point = [number, number]
export type Box = [number, number, number, number]
export type WindowS = [number, number]
export type Faults = {
  rain_intensity: number
  night_glare: boolean
  kerb_sensor_dropped: boolean
  approach_sensor_dropped: boolean
  stale_packet_ms: number
  offline_mode: boolean
}
export type Actor = {
  id: string
  kind: 'motorcycle' | 'pedestrian'
  x: number
  y: number
  vx: number
  vy: number
  length: number
  width: number
}
export type Settings = {
  moto_speed_kmh: number
  ped_speed_mps: number
  bus_offset_m: number
  reaction_time_s: number
  decel_mps2: number
}
export type FaultEvent = { tick: number; faults: Partial<Faults> }
export type Run = { preset: string; custom?: Settings; case_id?: number; events: FaultEvent[] }
export type Frame = {
  stopping_distance_m?: number
  available_distance_m?: number
  stopping_margin_m?: number
  tick: number
  time_s: number
  ttc_s: number | null
  faults: Faults
  ground_truth: { actors: Actor[]; bus: Box | null }
  rider_visibility: Record<string, Point[]>
  rider_blind: Record<string, Point[]>
  perception: {
    packets: { sensor: 'approach' | 'kerb'; tick: number; heartbeat: boolean; bus: Box | null }[]
    tracks: Actor[]
    regions: { box: Box; status: 'OBSERVED_EMPTY' | 'OCCUPIED' | 'UNKNOWN' }[]
    blind_polygons: Record<string, Point[]>
    faults_detected: string[]
    hidden_ids: string[]
  }
  reachable_zones: {
    actor_id: string
    kind: Actor['kind']
    envelope: Box
    crossing_interval_s: WindowS | null
    horizon_s: number
  }[]
  predictions: {
    vehicle: string
    pedestrian: string
    t_v: WindowS
    t_p: WindowS
    overlap: WindowS
    stopping_distance_m: number
    stopping_margin_m: number
    hidden: boolean
  }[]
  warnings: Record<
    Method,
    {
      state: 'MONITORING' | 'OCCLUDED' | 'CONFLICT' | 'CRITICAL' | 'DEGRADED'
      first_warning_s: number | null
      lead_s: number | null
    }
  >
}

export async function api<T>(path: string, body?: object, signal?: AbortSignal): Promise<T> {
  const response = await fetch('/api/' + path, {
    signal,
    ...(body && {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
  })
  if (!response.ok) throw Error('Request failed (' + response.status + ')')
  return response.json()
}
export function stopping(frame: Frame) {
  const bike = frame.ground_truth.actors.find((a) => a.kind === 'motorcycle')!
  const speed = Math.hypot(bike.vx, bike.vy)
  const distance =
    frame.stopping_distance_m ?? 2 * speed + speed ** 2 / (2 * (3 - frame.faults.rain_intensity))
  const available = frame.available_distance_m ?? Math.max(0, site.crossing[0] - bike.x - bike.length / 2)
  return { bike, speed, distance, available, margin: frame.stopping_margin_m ?? available - distance }
}
