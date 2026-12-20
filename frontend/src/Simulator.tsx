import { useEffect, useState } from 'react'
import {
  Play,
  Pause,
  StepBack,
  StepForward,
  RotateCcw,
  Download,
  Columns2,
  SlidersHorizontal,
  ChevronDown,
  ChevronUp,
  Layers,
  CloudOff,
  CloudRain,
  TriangleAlert,
  Focus,
} from 'lucide-react'
import Scene, { layers, type Layer, type Mode } from './Scene'
import Telemetry from './Telemetry'
import { api, type Frame, type Settings, type Run, type Summary, type Preset, type Faults } from './types'

const fields = [
  ['moto_speed_kmh', 'Motorcycle', 'km/h', 20, 80, 1],
  ['ped_speed_mps', 'Pedestrian', 'm/s', 0.5, 2.5, 0.01],
  ['bus_offset_m', 'Bus upstream', 'm', 0, 10, 0.5],
  ['reaction_time_s', 'Reaction', 's', 1, 3, 0.1],
  ['decel_mps2', 'Deceleration', 'm/s²', 1.5, 5, 0.1],
] as const
const defaults: Settings = {
  moto_speed_kmh: 45,
  ped_speed_mps: 0.92,
  bus_offset_m: 0,
  reaction_time_s: 2,
  decel_mps2: 3,
}
const switches = [
  ['night_glare', 'Night glare'],
  ['kerb_sensor_dropped', 'Drop kerb sensor'],
  ['approach_sensor_dropped', 'Drop approach radar'],
  ['stale_packet_ms', 'Inject stale packets'],
  ['offline_mode', 'Offline mode (simulated)'],
] as const
const names = {
  road: 'Road geometry',
  rider: 'Rider visibility',
  sensor: 'Roadside perception',
  zones: 'Reachable zones',
}
function source(run: Run) {
  if (run.case_id != null) return { case_id: run.case_id }
  if (run.custom) return { custom: { ...run.custom, events: run.events } }
  return { preset: run.preset, events: run.events }
}
function Comparison({ frames, tick, seek }: { frames: Frame[]; tick: number; seek: (t: number) => void }) {
  return (
    <div className="comparison">
      {(['chakshu', 'line_of_sight'] as const).map((key) => {
        const at = frames.at(-1)!.warnings[key].first_warning_s
        return (
          <button key={key} disabled={at == null} onClick={() => at != null && seek(Math.round(at * 10))}>
            <span>
              {key === 'chakshu' ? 'CHAKSHU' : 'Line-of-Sight'} <b>{frames[tick].warnings[key].state}</b>{' '}
              <small>{at == null ? 'No warning' : 'First ' + at.toFixed(1) + ' s'}</small>
            </span>
            <div>
              {frames.map((f) => (
                <i key={f.tick} className={f.warnings[key].state} />
              ))}
              <em style={{ left: (100 * tick) / (frames.length - 1) + '%' }} />
            </div>
          </button>
        )
      })}
    </div>
  )
}
export default function Simulator({
  active,
  summary,
  presets,
  requestedCase,
}: {
  active: boolean
  summary: Summary | null
  presets: Preset[]
  requestedCase: { id: number } | null
}) {
  const [run, setRun] = useState<Run>({ preset: presets[0].id, events: [] })
  const [frames, load] = useState<Frame[]>([])
  const [tick, setTick] = useState(0)
  const [playing, play] = useState(false)
  const [rate, speed] = useState(1)
  const [compare, split] = useState(false)
  const [dock, tab] = useState('faults')
  const [settings, edit] = useState(defaults)
  const [enabled, toggle] = useState<Layer[]>(Object.keys(layers) as Layer[])
  const [pending, busy] = useState(true)
  const [err, error] = useState('')
  const [format, select] = useState('json')
  const [rain, slide] = useState<number | null>(null)
  const [zoom, expand] = useState<Mode | null>(null)
  const end = frames.length - 1
  const saved = run.case_id != null
  const f = frames[tick]
  function seek(n: number) {
    play(false)
    setTick(Math.max(0, Math.min(end, n)))
  }
  function start(next: Run) {
    play(false)
    setTick(0)
    load([])
    slide(null)
    setRun(next)
    expand(null)
  }
  function replay() {
    setTick(0)
    play(true)
  }
  function pause() {
    if (tick === end) replay()
    else play(!playing)
  }
  function patch(faults: Partial<Faults>) {
    setRun((old) => ({
      ...old,
      events: [
        ...old.events.filter((e) => e.tick !== tick),
        { tick, faults: { ...old.events.find((e) => e.tick === tick)?.faults, ...faults } },
      ].sort((a, b) => a.tick - b.tick),
    }))
  }
  useEffect(() => {
    if (requestedCase) {
      start({ preset: '', case_id: requestedCase.id, events: [] })
      split(true)
      tab('faults')
    }
  }, [requestedCase])
  useEffect(() => {
    const ctrl = new AbortController()
    busy(true)
    error('')
    const request = source(run)
    api<Frame[]>(
      saved ? 'benchmark/case/' + run.case_id + '/replay' : run.custom ? 'sim/custom' : 'sim/run',
      saved ? undefined : (request.custom ?? request),
      ctrl.signal,
    )
      .then((data) => {
        if (!ctrl.signal.aborted) {
          load(data)
          busy(false)
        }
      })
      .catch(() => {
        if (!ctrl.signal.aborted) {
          busy(false)
          play(false)
          error('Replay unavailable. Check the local server.')
        }
      })
    return () => ctrl.abort()
  }, [run])
  useEffect(() => {
    if (rain == null) return
    const id = setTimeout(() => {
      patch({ rain_intensity: rain })
      slide(null)
    }, 120)
    return () => clearTimeout(id)
  }, [rain])
  useEffect(() => {
    if (!active) {
      play(false)
      expand(null)
      return
    }
    if (!playing || pending || rain != null || end < 0) return
    const id = setInterval(() => setTick((n) => Math.min(end, n + 1)), 100 / rate)
    return () => clearInterval(id)
  }, [playing, rate, active, end, pending, rain])
  useEffect(() => {
    if (tick === end) play(false)
  }, [tick, end])
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (!active || !f || e.ctrlKey || e.altKey || e.metaKey) return
      if (e.key === 'Escape') {
        expand(null)
        return
      }
      if ((e.target as Element).matches('select,input,textarea')) return
      if (e.code === 'Space') pause()
      else if (e.key === 'ArrowRight') seek(tick + 1)
      else if (e.key === 'ArrowLeft') seek(tick - 1)
      else if (e.key.toLowerCase() === 'r') replay()
      else return
      e.preventDefault()
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })
  async function download() {
    try {
      const res = await fetch('/api/sim/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...source(run), format }),
      })
      if (!res.ok) throw Error()
      const a = document.createElement('a')
      a.href = URL.createObjectURL(await res.blob())
      a.download =
        'chakshu-' + (run.custom ? 'custom' : run.preset || 'case-' + run.case_id) + '-audit.' + format
      a.click()
      setTimeout(() => URL.revokeObjectURL(a.href), 10000)
    } catch {
      error('Audit export unavailable. Check the local server.')
    }
  }
  if (!active) return null
  if (err)
    return (
      <div className="error">
        {err}
        <button onClick={() => setRun({ ...run })}>Retry</button>
        <button onClick={() => start({ preset: presets[0].id, events: [] })}>Return to presets</button>
      </div>
    )
  if (!f) return <p className="p-5">Loading simulation…</p>
  const faults = f.faults
  const last = frames[end].warnings
  const gain =
    last.chakshu.lead_s != null && last.line_of_sight.lead_s != null
      ? last.chakshu.lead_s - last.line_of_sight.lead_s
      : null
  function view(mode: Mode, n: number) {
    return (
      <section className={'dock viewport ' + mode + (zoom === mode ? ' big' : '')}>
        <div className="dockhead">
          <b>0{n}</b>
          {names[mode]}
          {mode === 'road' && <span>NH-16 / SERVICE ROAD · 10 m GRID</span>}
          <button
            aria-label={'Expand ' + names[mode]}
            title="Toggle expanded view"
            onClick={() => expand(zoom === mode ? null : mode)}
          >
            <Focus size={15} />
          </button>
        </div>
        {mode === 'road' && (
          <div className="layers">
            <Layers size={14} />
            {(Object.keys(layers) as Layer[]).map((k) => (
              <label key={k}>
                <input
                  type="checkbox"
                  checked={enabled.includes(k)}
                  onChange={() =>
                    toggle(enabled.includes(k) ? enabled.filter((a) => a !== k) : [...enabled, k])
                  }
                />
                {layers[k]}
              </label>
            ))}
          </div>
        )}
        <div className="canvas">
          <Scene mode={mode} frame={f} enabled={enabled} />
        </div>
        {mode === 'road' ? (
          <div className="scrub">
            <b>{f.time_s.toFixed(1)} s</b>
            <input
              type="range"
              aria-label="Simulation time"
              min="0"
              max={end}
              value={tick}
              onChange={(e) => seek(+e.target.value)}
            />
            {frames[end].time_s.toFixed(1)} s{' '}
            <span>
              FRAME {String(tick + 1).padStart(3, '0')} / {frames.length}
            </span>
          </div>
        ) : (
          <div className="caption">
            {mode === 'rider'
              ? 'LOS · ' + f.warnings.line_of_sight.state
              : mode === 'sensor'
                ? f.perception.faults_detected.length
                  ? faults.stale_packet_ms
                    ? 'Stale packets rejected'
                    : 'Sensor data unavailable'
                  : f.perception.tracks.length +
                    ' tracks · ' +
                    f.perception.regions.filter((r) => r.status === 'UNKNOWN').length +
                    ' unknown cells'
                : f.predictions.length +
                  (f.predictions.length === 1 ? ' overlap' : ' overlaps') +
                  ' · 6 s horizon'}
          </div>
        )}
      </section>
    )
  }
  return (
    <div className="work" aria-busy={pending}>
      <div className="ribbon">
        <select
          aria-label="Scenario preset"
          value={run.preset}
          onChange={(e) => start({ preset: e.target.value, events: [] })}
        >
          {!run.preset && (
            <option value="" disabled>
              {saved ? 'Benchmark case #' + run.case_id : 'Custom physics'}
            </option>
          )}
          {presets.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <button
          aria-pressed={dock === 'sandbox'}
          onClick={() => tab(dock === 'sandbox' ? 'faults' : 'sandbox')}
        >
          <SlidersHorizontal />
          Custom sandbox
        </button>
        <button aria-pressed={compare} onClick={() => split(!compare)}>
          <Columns2 />
          Compare
        </button>
        <div className="playback">
          <button
            title="Step back (←)"
            aria-label="Step back"
            disabled={!tick}
            onClick={() => seek(tick - 1)}
          >
            <StepBack />
          </button>
          <button className="play" title="Play / Pause (Space)" onClick={pause}>
            {playing ? <Pause /> : <Play />}
            {playing ? 'Pause' : 'Play'}
          </button>
          <button
            title="Step forward (→)"
            aria-label="Step forward"
            disabled={tick === end}
            onClick={() => seek(tick + 1)}
          >
            <StepForward />
          </button>
          <button title="Replay (R)" aria-label="Replay" onClick={replay}>
            <RotateCcw />
          </button>
          <select aria-label="Playback speed" value={rate} onChange={(e) => speed(+e.target.value)}>
            {[0.5, 1, 2].map((n) => (
              <option key={n} value={n}>
                {n}×
              </option>
            ))}
          </select>
        </div>
        <div className="export">
          <button disabled={pending || rain != null} onClick={download}>
            <Download />
            Export audit
          </button>
          <select aria-label="Audit format" value={format} onChange={(e) => select(e.target.value)}>
            <option value="json">JSON</option>
            <option value="csv">CSV</option>
          </select>
        </div>
      </div>
      {zoom && <button className="backdrop" aria-label="Close view" onClick={() => expand(null)} />}
      <div className="layout">
        <div className="stage">
          {view('road', 1)}
          {compare && <Comparison frames={frames} tick={tick} seek={seek} />}
          <div className="insets">
            {view('rider', 2)}
            {view('sensor', 3)}
            {view('zones', 4)}
          </div>
          <div className="stats">
            {(['chakshu', 'line_of_sight', 'presence'] as const).map((k, i) => (
              <span key={k}>
                {['CHAKSHU', 'Line-of-Sight', 'Presence'][i]}{' '}
                <b className={f.warnings[k].state}>{f.warnings[k].state}</b>
              </span>
            ))}
            <span>
              Lead gain{' '}
              <b className="blue">{gain == null ? '—' : (gain > 0 ? '+' : '') + gain.toFixed(2) + ' s'}</b>
            </span>
          </div>
        </div>
        <Telemetry frames={frames} tick={tick} summary={summary} seek={seek} />
      </div>
      <section className="controls dock">
        <div className="tabs">
          <button aria-pressed={dock === 'faults'} onClick={() => tab('faults')}>
            <TriangleAlert size={14} />
            Fault injection
          </button>
          <button aria-pressed={dock === 'sandbox'} onClick={() => tab('sandbox')}>
            <SlidersHorizontal size={14} />
            Custom scenario sandbox
          </button>
          <span className="local">
            <CloudOff size={14} /> OFFLINE-CAPABLE CORE · SYNTHETIC
          </span>
          <button aria-label="Collapse controls" onClick={() => tab(dock ? '' : 'faults')}>
            {dock ? <ChevronDown size={16} /> : <ChevronUp size={16} />}
          </button>
        </div>
        {dock === 'faults' &&
          (saved ? (
            <div className="faultrow">
              Case #{run.case_id} · Original sensor conditions locked ·{' '}
              {Object.entries(faults)
                .filter(([, v]) => v)
                .map(([k, v]) => k.replaceAll('_', ' ') + (typeof v === 'number' ? ' ' + v : ''))
                .join(', ') || 'Nominal'}
              <button onClick={() => start({ preset: presets[0].id, events: [] })}>Exit replay</button>
            </div>
          ) : (
            <div className="faultrow">
              <label>
                <CloudRain size={15} />
                Monsoon rain
                <input
                  type="range"
                  aria-label="Monsoon rain"
                  value={Math.round(100 * (rain ?? faults.rain_intensity))}
                  onChange={(e) => slide(+e.target.value / 100)}
                />
                <b>{Math.round(100 * (rain ?? faults.rain_intensity))}%</b>
              </label>
              {switches.map(([key, name]) => (
                <button
                  key={key}
                  role="switch"
                  aria-checked={!!faults[key]}
                  onClick={() =>
                    patch({ [key]: key === 'stale_packet_ms' ? (faults[key] ? 0 : 800) : !faults[key] })
                  }
                >
                  <i />
                  {name}
                </button>
              ))}
              <button
                title="Reset injected faults"
                aria-label="Reset faults"
                onClick={() => start({ ...run, events: [] })}
              >
                <RotateCcw size={14} />
              </button>
            </div>
          ))}
        {dock === 'sandbox' && (
          <div className="sandbox">
            {fields.map(([key, name, unit, min, max, step]) => (
              <label key={key}>
                {name}
                <b>
                  {settings[key]} {unit}
                </b>
                <input
                  type="range"
                  aria-label={name}
                  min={min}
                  max={max}
                  step={step}
                  value={settings[key]}
                  onChange={(e) => edit({ ...settings, [key]: +e.target.value })}
                />
              </label>
            ))}
            <button
              className="play"
              onClick={() =>
                start({ preset: '', custom: settings, events: saved ? [] : [{ tick: 0, faults }] })
              }
            >
              Run custom physics
            </button>
          </div>
        )}
      </section>
    </div>
  )
}
