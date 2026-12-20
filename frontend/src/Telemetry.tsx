import type { Frame, WindowS } from './types'
const fmt = (v: number | null | undefined, unit: string) => (v == null ? '—' : v.toFixed(2) + ' ' + unit)

function Timeline({ f }: { f: Frame }) {
  const p = f.predictions[0]
  const find = (kind: string) => f.reachable_zones.find((z) => z.kind === kind)?.crossing_interval_s
  const tv = p?.t_v ?? find('motorcycle'),
    tp = p?.t_p ?? find('pedestrian')
  const horizon = f.reachable_zones[0]?.horizon_s ?? 6
  const span = (w: WindowS) => ({
    left: (w[0] * 100) / horizon + '%',
    width: ((w[1] - w[0]) * 100) / horizon + '%',
  })
  return (
    <div className="times">
      {[tv, tp].map((w, i) => (
        <div className="timeRow" key={i}>
          <b>
            T<sub>{i ? 'p' : 'v'}</sub>
          </b>
          <div>
            {w && <i style={span(w)} />}
            {p && <em style={span(p.overlap)} />}
          </div>
          <span>{w ? w.map((n) => n.toFixed(2)).join('–') + ' s' : '—'}</span>
        </div>
      ))}
      <div className={'intersection ' + (p ? 'red' : '')}>
        {p
          ? 'Tᵥ ∩ Tₚ ≠ ∅  ·  ' + fmt(p.overlap[1] - p.overlap[0], 's overlap')
          : f.warnings.chakshu.state === 'DEGRADED'
            ? 'Prediction suspended'
            : 'No confirmed overlap'}
      </div>
    </div>
  )
}

import { useMemo } from 'react'
import { Activity, AlertTriangle, FileClock, ShieldAlert } from 'lucide-react'
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, ReferenceLine } from 'recharts'
import { stopping, type Summary } from './types'

function eventList(frames: Frame[]) {
  return frames.flatMap((f, i) => {
    const prev = frames[i - 1],
      state = f.warnings.chakshu.state,
      old = prev?.warnings.chakshu.state
    const msgs: string[] = []
    if (old !== state) msgs.push((old ? old + ' → ' : '') + state)
    for (const [key, val] of Object.entries(f.faults)) {
      if (prev ? prev.faults[key as keyof typeof f.faults] !== val : val)
        msgs.push(key.replaceAll('_', ' ') + ' · ' + String(val))
    }
    for (const cause of f.perception.faults_detected) {
      const [sensor, why] = cause.split(':')
      msgs.push(
        why === 'timestamp'
          ? sensor + ' · stale packet rejected'
          : why === 'heartbeat'
            ? sensor + ' · heartbeat lost'
            : 'Recovering · awaiting fresh data',
      )
    }
    return msgs.map((msg) => ({ tick: f.tick, t: f.time_s, msg }))
  })
}
const colors = { CONFLICT: 'red', CRITICAL: 'red', OCCLUDED: 'amber', DEGRADED: 'amber', MONITORING: 'slate' }
export function AuditLog({
  frames,
  tick,
  seek,
}: {
  frames: Frame[]
  tick: number
  seek: (i: number) => void
}) {
  const events = useMemo(() => eventList(frames), [frames])
    .filter((e) => e.tick <= tick)
    .reverse()
  return (
    <section className="audit dock">
      <div className="dockhead">
        <FileClock size={15} />
        Decision log{' '}
        <span>
          {events.length} {events.length === 1 ? 'event' : 'events'}
        </span>
      </div>
      <div className="eventbox">
        {events.map((e, i) => (
          <button key={events.length - i} onClick={() => seek(e.tick)}>
            <time>{e.t.toFixed(1)} s</time>
            <span
              className={
                /CRITICAL|CONFLICT/.test(e.msg)
                  ? 'red'
                  : /lost|rejected|DEGRADED|OCCLUDED/.test(e.msg)
                    ? 'amber'
                    : ''
              }
            >
              {e.msg}
            </span>
          </button>
        ))}
      </div>
    </section>
  )
}

export default function Telemetry({
  frames,
  tick,
  summary,
  seek,
}: {
  frames: Frame[]
  tick: number
  summary: Summary | null
  seek: (t: number) => void
}) {
  const f = frames[tick],
    state = f.warnings.chakshu.state
  const { margin, distance, available } = stopping(f)
  const chart = useMemo(
    () => frames.map((frame) => ({ s: frame.time_s, m: stopping(frame).margin, t: frame.ttc_s })),
    [frames],
  )
  const degraded = state === 'DEGRADED'
  const quiet = state === 'MONITORING'
  const cohort = Object.entries(f.faults).some(([k, v]) => k !== 'offline_mode' && v) ? 'degraded' : 'nominal'
  const p50 = summary?.[cohort].chakshu.p50_latency_ms
  const axis = { axisLine: false, tickLine: false, tick: { fontSize: 9, fill: '#94a3b8' }, width: 29 }
  return (
    <aside className="rightdock">
      <section className="dock twin">
        <div className="dockhead">
          <b>05</b>Roadside hardware{' '}
          <strong className={colors[state]}>
            <AlertTriangle size={13} />
            {state}
          </strong>
        </div>
        <div className="hardware">
          <div className={'display ' + (quiet ? 'idle' : '')} role="status">
            {degraded ? (
              <>
                <span>SYSTEM DEGRADED</span>OBEY FIXED SIGNS
              </>
            ) : quiet ? (
              <>
                <span>MONITORING</span>OBEY FIXED SIGNS
              </>
            ) : (
              <>
                <span>CAUTION: HIDDEN PEDESTRIAN</span>REDUCE SPEED
              </>
            )}
          </div>
          <div className="beacon" aria-label={quiet ? 'Kerb beacon inactive' : 'Kerb caution beacon active'}>
            <div className={quiet ? 'off' : ''}>
              <i />
              <i />
            </div>
            KERB
          </div>
        </div>
        <div className="policy">
          <ShieldAlert size={13} /> NO POSITIVE CLEARANCE SIGNAL
        </div>
      </section>
      <section className="dock metrics">
        <div className="dockhead">
          Conflict interval{' '}
          <span title="Benchmark decision latency reference">
            {cohort} p50 · {p50 ?? '—'} ms
          </span>
        </div>
        <Timeline f={f} />
        <div className="gauges">
          {[distance, available].map((d, i) => (
            <div key={i}>
              <span>{i ? 'Available' : 'D_stop'}</span>
              <i>
                <em
                  style={{
                    width: (100 * d) / Math.max(distance, available) + '%',
                    background: i ? 'var(--blue)' : 'var(--amber)',
                  }}
                />
              </i>
              <b>{d.toFixed(2)} m</b>
            </div>
          ))}
        </div>
      </section>
      <section className="dock scope">
        <div className="dockhead">
          <Activity size={15} />
          Telemetry <span>10 Hz</span>
        </div>
        <div className="scalelabels">
          <span className="blue">Margin {fmt(margin, 'm')}</span>
          <span className="amber">TTC {fmt(f.ttc_s, 's')}</span>
        </div>
        <div className="chart">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chart} margin={{ top: 5, bottom: 4, left: 1, right: 1 }}>
              <CartesianGrid stroke="#1B2A41" strokeDasharray="2 3" />
              <XAxis
                dataKey="s"
                type="number"
                domain={['dataMin', 'dataMax']}
                height={16}
                {...axis}
                tickFormatter={(v) => v + 's'}
              />
              <YAxis yAxisId="m" {...axis} tickCount={3} domain={['auto', 'auto']} />
              <YAxis yAxisId="t" {...axis} tickCount={3} orientation="right" domain={[0, 'auto']} />
              <ReferenceLine yAxisId="m" x={f.time_s} stroke="#f1f5f9" strokeDasharray="3 2" />
              {(['m', 't'] as const).map((key, i) => (
                <Line
                  key={key}
                  dataKey={key}
                  yAxisId={key}
                  stroke={i ? '#f59e0b' : '#38bdf8'}
                  strokeWidth={1.6}
                  isAnimationActive={false}
                  dot={(props: { cx?: number; cy?: number; index?: number }) =>
                    props.index === tick && props.cy != null ? (
                      <circle
                        key={key + tick}
                        cx={props.cx}
                        cy={props.cy}
                        r={3}
                        fill={i ? '#f59e0b' : '#38bdf8'}
                      />
                    ) : (
                      <g key={key + String(props.index)} />
                    )
                  }
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </section>
      <AuditLog frames={frames} tick={tick} seek={seek} />
    </aside>
  )
}
