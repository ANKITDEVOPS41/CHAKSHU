import { useId, useLayoutEffect, useRef, useState } from 'react'
import { Gauge, RotateCcw, Ruler, Layers3 } from 'lucide-react'
import './secondary.css'

const EARLY = 70
const SIGHT = 15
const inputs = [
  { label: 'Motorcycle speed', unit: 'km/h', min: 10, max: 90, step: 1, initial: 45 },
  { label: 'Reaction time', unit: 's', min: 0.5, max: 4, step: 0.1, initial: 2 },
  { label: 'Deceleration', unit: 'm/s²', min: 1, max: 8, step: 0.1, initial: 3 },
]
const surfaces = [
  { label: 'Dry Asphalt', a: 3.5 },
  { label: 'Standard', a: 3.0 },
  { label: 'Monsoon Wet', a: 2.0 },
]
const initial = inputs.map((input) => input.initial)
const meters = (n: number) => n.toFixed(2) + ' m'
const signed = (n: number) => (n > 0 ? '+' : '') + meters(n)

function RoadRuler({ reaction, braking }: { reaction: number; braking: number }) {
  const ruler = useRef<SVGSVGElement>(null)
  const grid = useId()
  const [width, setWidth] = useState(800)
  useLayoutEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width))
    observer.observe(ruler.current!)
    return () => observer.disconnect()
  }, [])
  const compact = width < 520
  const stop = reaction + braking
  const step = Math.max(10, Math.ceil(stop / 80) * 10)
  const span = step * 8
  const end = width - 38
  const x = (d: number) => end - ((end - 44) * d) / span
  const start = x(stop)
  const brake = x(braking)
  const right = start > width / 2
  return (
    <svg
      className="cx-ruler"
      ref={ruler}
      role="img"
      aria-label={`Road ruler. Conflict at zero, warning at 70 m, mutual visibility at 15 m. Required stopping distance ${meters(stop)}.`}
    >
      <defs>
        <pattern id={grid} width="20" height="20" patternUnits="userSpaceOnUse">
          <path d="M20 0H0V20" fill="none" stroke="#152239" />
        </pattern>
      </defs>
      <rect width="100%" height="100%" fill={`url(#${grid})`} />
      {Array.from({ length: 41 }, (_, i) => {
        const m = (i * step) / 5
        const major = i % 5 === 0
        return (
          <g key={i} transform={`translate(${x(m)},0)`}>
            {major && <path d="M0 45V209" stroke="#24354d" />}
            <path d={major ? 'M0 209V219' : 'M0 209V214'} stroke="#58718c" />
            {major && (!compact || i % 10 === 0) && (
              <text textAnchor="middle" y={235}>
                {m}
              </text>
            )}
          </g>
        )
      })}
      <path d={`M44 209H${end}`} stroke="#58718c" />
      <rect y={59} width="100%" height="97" fill="#1b2a3d" stroke="#596f89" />
      <path d={`M0 64H${width} M0 151H${width}`} stroke="#8096ac" />
      <path d={`M0 108H${width}`} stroke="#9bafc2" strokeWidth={2} strokeDasharray="22 15" />
      {[0.26, 0.64].map((f) => (
        <path
          key={f}
          d="M-19 0H19M10 -7L19 0L10 7"
          transform={`translate(${f * width} 131)`}
          stroke="#839ab2"
          strokeWidth={2}
          fill="none"
        />
      ))}
      <path d={`M${end + 12} 69V151`} stroke="#c0cfdf" strokeWidth={22} strokeDasharray="6 5" />
      <g transform={`translate(${x(EARLY)},0)`} color="var(--blue)">
        <text y={20} textAnchor={span > 80 ? 'end' : 'start'} fill="currentColor">
          {compact ? '70 m' : 'WARNING  /  70 m'}
        </text>
        <path d="M0 26V203" stroke="currentColor" strokeDasharray="4 3" />
        <path d="M-4 27H4L0 33Z" fill="currentColor" />
      </g>
      <g transform={`translate(${x(SIGHT)},0)`} color="var(--amber)">
        <text x={-3} y={45} textAnchor="end" fill="currentColor">
          {compact ? 'SIGHT  /  15 m' : 'MUTUAL VISIBILITY  /  15 m'}
        </text>
        <path d="M0 49V203" stroke="currentColor" strokeDasharray="4 3" />
        <path d="M-4 49H4L0 55Z" fill="currentColor" />
      </g>
      <g transform={`translate(${end},0)`} color="var(--red)">
        <text y={20} textAnchor="middle" fill="currentColor">
          CONFLICT
        </text>
        <path d="M0 27V204" stroke="currentColor" strokeWidth="2" />
      </g>
      <g transform={`translate(${start - 42},73)`}>
        <path d="M1 14H42" stroke="#070d17" strokeWidth="10" />
        <path d="M1 14H42" stroke="#8099b5" strokeWidth="3" />
        <path
          d="M7 14L13 6H19L24 9H34L38 14L34 19H24L19 22H13Z"
          fill="#146089"
          stroke="#8ddfff"
          strokeWidth="1.5"
        />
        <path d="M11 14H19M29 4L31 14L29 24" stroke="#c7eeff" strokeWidth="2.5" strokeLinecap="round" />
        <circle cx="21" cy="14" r="6.5" fill="#f1f5f9" stroke="#0c2039" strokeWidth="2" />
        <path d="M23 10Q26 14 23 18" stroke="#10324f" strokeWidth="2" />
      </g>
      <path d={`M${start} 70V179`} stroke="#f1f5f9" strokeWidth="1.5" />
      <rect x={start} y="165" width={brake - start} height="10" fill="var(--blue)" />
      <rect x={brake} y="165" width={end - brake} height="10" fill="var(--amber)" />
      <text x={start} y={196} textAnchor={right ? 'end' : 'start'} fill="#f1f5f9">
        D_stop {meters(stop)}
      </text>
    </svg>
  )
}

export default function Physics() {
  const [values, setValues] = useState(initial)
  const [speed, delay, deceleration] = values
  const v = speed / 3.6
  const reaction = v * delay
  const braking = v ** 2 / (2 * deceleration)
  const stop = reaction + braking
  const margin = EARLY - stop
  const deficit = Math.max(0, stop - SIGHT)
  const change = (index: number, value: number) =>
    setValues((last) => last.map((n, j) => (index === j ? value : n)))

  return (
    <section className="cx-lab">
      <div className="cx-heading">
        <h1>Stopping-distance physics lab</h1>
        <span>[MODELED CALCULATION]</span>
      </div>
      <div className="cx-physics">
        <div className="cx-panel">
          <div className="cx-head">
            <h2>
              <Gauge />
              Approach conditions
            </h2>
            <button className="cx-reset" onClick={() => setValues(initial)}>
              <RotateCcw size={13} /> Reset
            </button>
          </div>
          {inputs.map(({ label, min, max, step, unit }, i) => {
            const value = values[i]
            const display = value.toFixed(step === 1 ? 0 : 1)
            return (
              <label className="cx-field" key={label}>
                <span>
                  {label}
                  <output>
                    {display} {unit}
                  </output>
                </span>
                <input
                  type="range"
                  aria-label={label}
                  min={min}
                  max={max}
                  step={step}
                  value={value}
                  aria-valuetext={display + ' ' + unit}
                  onChange={(event) => change(i, event.target.valueAsNumber)}
                />
                <span>
                  {min} {unit}
                  <span>
                    {max} {unit}
                  </span>
                </span>
              </label>
            )
          })}
          <div className="cx-setting">
            <span className="cx-micro">Deceleration presets</span>
            {surfaces.map(({ label, a }) => (
              <button key={label} aria-pressed={deceleration === a} onClick={() => change(2, a)}>
                {label}
                <span>{a.toFixed(1)} m/s²</span>
              </button>
            ))}
          </div>
          <div className="cx-equation">
            <span className="cx-micro">Level road model</span>
            <strong>
              D<sub>stop</sub> = v × t<sub>r</sub> + v² / (2a)
            </strong>
            <p>
              At <b>{v.toFixed(2)} m/s</b>, braking starts after the reaction delay with constant
              deceleration.
            </p>
          </div>
        </div>
        <div className="cx-stack">
          <div className="cx-panel">
            <div className="cx-head">
              <h2>
                <Ruler />
                Stopping envelope
              </h2>
              <span className="cx-micro">Distance to crossing (m)</span>
            </div>
            <div className="cx-results">
              <div>
                Stopping distance<strong>{meters(stop)}</strong>
              </div>
              <div>
                Modeled lead<strong className="cx-blue">+{((EARLY - SIGHT) / v).toFixed(2)} s</strong>
              </div>
              <div>
                Mutual-visibility deficit
                <strong className={deficit ? 'cx-red' : ''}>{meters(deficit)}</strong>
              </div>
              <div>
                Early-warning margin
                <strong className={margin < 0 ? 'cx-red' : 'cx-blue'}>{signed(margin)}</strong>
              </div>
            </div>
            <RoadRuler reaction={reaction} braking={braking} />
            <div className="cx-key">
              <span>
                <i />
                Reaction <b>{meters(reaction)}</b>
              </span>
              <span>
                <i />
                Braking <b>{meters(braking)}</b>
              </span>
              <span>Time to crossing at current speed</span>
              <span>
                Warning <b>{(EARLY / v).toFixed(2)} s</b>
              </span>
              <span>
                Sight <b>{(SIGHT / v).toFixed(2)} s</b>
              </span>
            </div>
          </div>
          <div className="cx-panel">
            <div className="cx-head">
              <h2>
                <Layers3 />
                Surface comparison
              </h2>
              <span className="cx-micro">
                {speed} km/h · {delay.toFixed(1)} s reaction
              </span>
            </div>
            <div className="cx-table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Preset</th>
                    <th>Deceleration</th>
                    <th>Braking</th>
                    <th>Stopping</th>
                    <th>Warning margin</th>
                  </tr>
                </thead>
                <tbody>
                  {surfaces.map(({ label, a }) => {
                    const distance = (v * v) / (2 * a)
                    const m = EARLY - reaction - distance
                    return (
                      <tr key={label} className={a === deceleration ? 'cx-selected' : ''}>
                        <th>{label}</th>
                        <td>{a.toFixed(1)} m/s²</td>
                        <td>{meters(distance)}</td>
                        <td>{meters(reaction + distance)}</td>
                        <td className={m < 0 ? 'cx-red' : ''}>{signed(m)}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
            <p className="cx-note">
              The model assumes a warning at <b>70 m</b> and first sight at <b>15 m</b>. A positive margin
              does not guarantee a stop.
            </p>
          </div>
        </div>
      </div>
    </section>
  )
}
