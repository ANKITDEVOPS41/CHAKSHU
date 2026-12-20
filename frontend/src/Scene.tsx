import { useId, useLayoutEffect, useRef, useState } from 'react'
import { Bike, Bus, Person } from './Vehicles'
import { stopping, type Frame, type Point } from './types'
import site from '../../data/site_geometry.json'

export const layers = {
  blind: 'Rider blind cone',
  approach: 'Approach radar FoV',
  kerb: 'Kerb sensor FoV',
  unknown: 'Unknown zone',
  zones: 'Reachable envelopes',
  ruler: 'Stopping ruler',
}
export type Layer = keyof typeof layers
export type Mode = 'road' | 'rider' | 'sensor' | 'zones'
const blue = '#38bdf8',
  amber = '#F59E0B',
  red = '#EF4444'
const range = (n: number) => Array.from({ length: n }, (_, i) => i)
const title = {
  road: 'Road geometry',
  rider: 'Rider visibility',
  sensor: 'Roadside perception',
  zones: 'Reachable zones',
}
const clamp = (value: number, low: number, high: number) => Math.max(low, Math.min(value, high))

export default function Scene({ frame: f, mode, enabled }: { frame: Frame; mode: Mode; enabled: Layer[] }) {
  const ref = useRef<SVGSVGElement>(null)
  const uid = useId().replace(/:/g, '')
  const url = (id: string) => 'url(#' + uid + id + ')'
  const [{ width: W, height: H }, size] = useState({ width: 850, height: 300 })
  useLayoutEffect(() => {
    const observer = new ResizeObserver(([r]) => {
      if (r.contentRect.width && r.contentRect.height) size(r.contentRect)
    })
    observer.observe(ref.current!)
    return () => observer.disconnect()
  }, [])
  const main = mode === 'road',
    rider = mode === 'rider',
    sensor = mode === 'sensor',
    zones = mode === 'zones'
  const on = (k: Layer) =>
    main
      ? enabled.includes(k)
      : rider
        ? k === 'blind'
        : sensor
          ? ['approach', 'kerb', 'unknown'].includes(k)
          : k === 'zones'
  const { bike, speed, distance } = stopping(f)
  const { actors, bus } = f.ground_truth
  const ped = actors.find((a) => a.kind === 'pedestrian')
  const obs = f.perception
  const p = f.predictions[0]
  const suspended = f.warnings.chakshu.state === 'DEGRADED'
  const obstacle = sensor || zones ? obs.packets[0].bus : bus
  // Full approach at the top, crossing-focused insets below. Distances are site metres.
  const sx = main ? W / 120 : W / 51,
    sy = main ? H / 19 : H / 16
  const X = (m: number) => (main ? (m + 100) * sx : (m + 38) * sx)
  const Y = (m: number) => ((main ? 12.5 : 11) - m) * sy
  const polygon = (ps: Point[]) => ps.map(([x, y]) => X(x) + ',' + Y(y)).join(' ')
  const rect = (b: number[]) => ({
    x: X(b[0]),
    y: Y(b[3]),
    width: sx * (b[2] - b[0]),
    height: sy * (b[3] - b[1]),
  })
  const x = X(bike.x),
    y = Y(bike.y),
    top = Y(7),
    bottom = Y(0)
  const busRect = obstacle ? rect(obstacle) : null
  const glyph = main ? clamp(W / 950, 0.86, 1.35) : 0.7
  const line = (x1: number, y1: number, x2: number, y2: number, color: string, dash?: string) => (
    <line {...{ x1, y1, x2, y2 }} stroke={color} strokeDasharray={dash} />
  )
  const tag = (cx: number, cy: number, label: string, color: string = '#d8e5f2') => {
    const w = label.length * (main ? 6.8 : 6) + 12
    return (
      <g transform={`translate(${clamp(cx, w / 2 + 3, W - w / 2 - 3)} ${clamp(cy, 12, H - 12)})`}>
        <rect
          width={w}
          height="19"
          x={-w / 2}
          y="-9.5"
          fill="#08111f"
          stroke={color}
          strokeOpacity=".45"
          rx="3"
        />
        <text fill={color} textAnchor="middle" y="3.5">
          {label}
        </text>
      </g>
    )
  }
  const exit = X(bike.x + bike.length / 2 + distance)
  const start = X(bike.x + bike.length / 2),
    limit = Math.min(W - 7, exit)
  const dim = H * 0.13
  const front = obs.tracks.find((a) => a.id === p?.vehicle)
  const future = p && front ? (p.overlap[0] + p.overlap[1]) / 2 : 0
  const viewActors = sensor || zones ? obs.tracks : actors
  return (
    <svg role="img" aria-label={title[mode]} ref={ref} viewBox={`0 0 ${W} ${H}`} className={'map ' + mode}>
      <defs>
        <pattern
          id={uid + 'grid'}
          width={sx * (main ? 2 : 2.5)}
          height={sy}
          x={X(0)}
          y={Y(0)}
          patternUnits="userSpaceOnUse"
        >
          <path d={`M0 ${sy}V0H${sx * 3}`} fill="none" stroke="#233650" strokeWidth=".8" />
        </pattern>
        <pattern
          id={uid + 'hidden'}
          width="7"
          height="7"
          patternUnits="userSpaceOnUse"
          patternTransform="rotate(32)"
        >
          <rect width="7" height="7" fill="#f59e0b30" />
          <rect width="1.6" height="7" fill="#f59e0b99" />
        </pattern>
        <pattern id={uid + 'kerb'} width="26" height="5" patternUnits="userSpaceOnUse">
          <rect width="13" height="5" fill="#778799" />
          <rect x="13" width="13" height="5" fill="#223049" />
        </pattern>
        {obs.packets.map((q) => (
          <mask
            key={q.sensor}
            id={uid + q.sensor}
            maskUnits="userSpaceOnUse"
            x="0"
            y="0"
            width={W}
            height={H}
          >
            <rect width={W} height={H} fill="white" />
            <polygon points={polygon(obs.blind_polygons[q.sensor])} fill="black" />
          </mask>
        ))}
      </defs>
      <rect width={W} height={H} fill={url('grid')} />
      {range(main ? 13 : 6).map((i) => {
        const m = 10 * i - (main ? 100 : 40)
        return (
          <g key={m}>
            {line(X(m), 0, X(m), H, '#22364d')}
            {main && i > 0 && i < 12 && (
              <text x={X(m)} y={H - 8} fill="#8498af" textAnchor="middle">
                {m} m
              </text>
            )}
          </g>
        )
      })}
      {main && (
        <>
          {line(0, H - 24, W, H - 24, '#435574')}
          {range(120).map((i) => (
            <path
              key={i}
              d={`M${i * sx} ${H - 24}v-${i % 10 === 0 ? 9 : i % 5 === 0 ? 6 : 3}`}
              stroke="#516482"
            />
          ))}
        </>
      )}
      <rect width={W} y={top} height={bottom - top} fill="#253347" />
      <rect width={W} y={top - 5} height="5" fill={url('kerb')} />
      <rect width={W} y={bottom} height="5" fill={url('kerb')} />
      {[top + 3, bottom - 3].map((n) => (
        <path key={n} d={`M0 ${n}H${W}`} stroke="#afbdd0" strokeWidth="1.3" />
      ))}
      <path
        d={`M0 ${Y(4.6)}H${W}`}
        stroke="#91a4bb"
        strokeWidth="1.7"
        strokeDasharray={main ? '29 21' : '14 10'}
      />
      {main &&
        [-86, -61, -21, 9].map((v) => (
          <path
            key={v}
            d={`M${X(v)} ${Y(5.8)}h24l-7 -5m7 5l-7 5`}
            stroke="#b1c0d1"
            strokeWidth="2.5"
            fill="none"
            opacity=".72"
          />
        ))}
      <rect {...rect(site.bus_bay)} strokeDasharray="6 4" stroke="#95a9bc" fill="#192739" />
      {range(10).map((i) => (
        <rect
          key={i}
          x={X(site.crossing[0])}
          width={3 * sx}
          y={top + (0.025 + i * 0.1) * (bottom - top)}
          height={0.055 * (bottom - top)}
          fill="#d3deeb"
        />
      ))}
      {obs.packets.map((q) => {
        const [mx, my] = site.mounts[q.sensor],
          r = site.ranges[q.sensor]
        if (!on(q.sensor) || !q.heartbeat || f.tick - q.tick > 3) return null
        return (
          <g key={q.sensor} mask={url(q.sensor)}>
            <ellipse
              cx={X(mx)}
              cy={Y(my)}
              rx={sx * r}
              ry={sy * r}
              fill={main ? '#38bdf811' : '#38bdf824'}
              stroke={blue}
              strokeDasharray="5 4"
            />
            {[0.25, 0.5, 0.75].map((k) => (
              <ellipse
                key={k}
                cx={X(mx)}
                cy={Y(my)}
                rx={sx * r * k}
                ry={sy * r * k}
                stroke={blue}
                opacity=".3"
                fill="none"
              />
            ))}
          </g>
        )
      })}
      {on('blind') && obstacle && (
        <>
          <polygon points={polygon(f.rider_blind[bike.id])} stroke={amber} fill={url('hidden')} />
          {ped && line(x, y, X(ped.x), Y(ped.y), amber, '5 4')}
        </>
      )}
      {rider && <polygon points={polygon(f.rider_visibility[bike.id])} fill="#38bdf814" />}
      {on('unknown') &&
        obs.regions.map((r, i) => (
          <rect
            key={i}
            {...rect(r.box)}
            stroke="#182538"
            strokeWidth=".4"
            fill={r.status === 'UNKNOWN' ? amber : r.status === 'OCCUPIED' ? blue : '#38bdf833'}
            opacity={r.status === 'UNKNOWN' ? 0.8 : 1}
          />
        ))}
      {on('zones') &&
        f.reachable_zones.map((z) => {
          const c = z.kind === 'motorcycle' ? blue : amber
          return (
            <rect
              key={z.actor_id}
              {...rect(z.envelope)}
              stroke={c}
              strokeDasharray="5 3"
              fill={c}
              fillOpacity=".18"
            />
          )
        })}
      {busRect && <Bus x={busRect.x} y={busRect.y} w={busRect.width} h={busRect.height} />}
      {on('zones') && front && p && (
        <g transform={`translate(${X(front.x + future * front.vx)} ${Y(front.y + future * front.vy)})`}>
          <circle r={main ? 20 : 12} stroke={red} fill="#ef444436" strokeWidth="2" />
          <path d="M-7 0H7M0 -7V7" stroke="#ff6666" strokeWidth="2" />
        </g>
      )}
      {viewActors.map((a) => (
        <g key={a.id} transform={`translate(${X(a.x)} ${Y(a.y)}) scale(${glyph})`}>
          {(zones || sensor) && obs.hidden_ids.includes(a.id) ? (
            <circle r="10" fill="#1d2837" stroke={amber} strokeDasharray="3 2" />
          ) : a.kind === 'motorcycle' ? (
            <Bike x={0} y={0} />
          ) : (
            <Person x={0} y={0} />
          )}
        </g>
      ))}
      {main && (
        <>
          {on('ruler') && start < W - 6 && (
            <>
              {line(start, dim, start, y - 16, blue, '3 3')}
              <path
                d={`M${start} ${dim - 6}v12m0 -6H${limit}m0 -6v12`}
                stroke={blue}
                fill="none"
                strokeWidth="1.5"
              />
              {tag(
                (start + limit) / 2,
                dim,
                'D_stop  ' + distance.toFixed(2) + ' m' + (exit > W ? ' →' : ''),
                blue,
              )}
            </>
          )}
          {tag(x, y - 30, (actors.length > 2 ? 'M1 · ' : '') + (speed * 3.6).toFixed(0) + ' km/h', blue)}
          {busRect && tag(busRect.x + busRect.width / 2 - 42, bottom + sy + 14, 'BUS · STOPPED')}
          {ped &&
            ped.y < 11 &&
            ped.y > -4.5 &&
            tag(X(ped.x) + 61, Y(ped.y), 'PED · ' + ped.vy.toFixed(1) + ' m/s', amber)}
          {f.faults.night_glare && <ellipse cx={x + 60} cy={y} rx="62" ry="22" fill="#ffe6aa55" />}
          {f.faults.rain_intensity > 0 && (
            <g opacity={f.faults.rain_intensity * 0.5}>
              {range(160).map((i) => (
                <path
                  key={i}
                  d={`M${(i * 83 - f.tick * 4 + W) % W} ${(i * 47 + f.tick * 9) % H}l-4 9`}
                  stroke="#c4d9ee"
                />
              ))}
            </g>
          )}
        </>
      )}
      {(sensor || main) &&
        obs.packets.map((q) => {
          const [mx, my] = site.mounts[q.sensor],
            a = q.sensor === 'approach'
          const color = q.heartbeat && f.tick - q.tick <= 3 ? blue : amber
          return (
            <g key={q.sensor}>
              <circle cx={X(mx)} cy={Y(my)} r="8" stroke={color} fill="#08111f" />
              <circle cx={X(mx)} cy={Y(my)} r="3.5" fill={color} />
              {a ? tag(X(mx) + 55, Y(my), 'RADAR A', color) : tag(X(mx) + 17, Y(my) + 17, 'KERB B', color)}
            </g>
          )
        })}
      {rider && x < 0 && tag(51, y, '← Rider ' + Math.abs(bike.x).toFixed(0) + ' m', blue)}
      {sensor && obs.regions.some((r) => r.status === 'UNKNOWN') && tag(W - 45, 18, 'UNKNOWN', amber)}
      {zones && suspended && tag(W / 2, 22, 'PREDICTION SUSPENDED', amber)}
    </svg>
  )
}
