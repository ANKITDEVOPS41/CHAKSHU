import { useEffect, useRef, useState } from 'react'
import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Database,
  FlaskConical,
  LoaderCircle,
  Play,
  RotateCcw,
} from 'lucide-react'
import { Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, XAxis, YAxis } from 'recharts'
import { api, type Summary } from './types'
import './lab.css'

type Cohort = 'nominal' | 'degraded'
type Results = Summary[Cohort]
type Unit = '%' | 's' | 'ms' | ''

const methods = [
  ['line_of_sight', 'Line-of-Sight', 'Line-of-Sight'],
  ['presence', 'Presence-Based', 'Presence'],
  ['chakshu', 'CHAKSHU', 'CHAKSHU'],
  ['chakshu_no_unknown', 'Without Unknown', 'No unknown'],
] as const

const overview = [
  ['conflict_recall', 'Conflict recall', '%'],
  ['false_warning_rate', 'False-warning rate', '%'],
  ['late_warning_rate', 'Late-warning rate', '%'],
  ['median_lead_s', 'Median warning lead', 's'],
  ['p25_lead_s', 'P25 warning lead', 's'],
  ['p50_latency_ms', 'P50 decision latency', 'ms'],
  ['p95_latency_ms', 'P95 decision latency', 'ms'],
  ['availability', 'Availability', '%'],
  ['caution_fraction', 'Caution burden', '%'],
] as const

const diagnostics = [
  ['hits', 'Conflicts warned', ''],
  ['misses', 'Missed conflicts', ''],
  ['false_warnings', 'False warnings', ''],
  ['late_warnings', 'Late warnings', ''],
  ['caution_episodes', 'Caution episodes', ''],
  ['caution_seconds', 'Caution duration', 's'],
  ['frames', 'Evaluated frames', ''],
] as const

const number = (value: number) => value.toLocaleString('en-US')

function format(value: unknown, unit: Unit, precise = false) {
  if (typeof value !== 'number') return '—'
  if (unit === '%') return (value * 100).toFixed(precise ? 4 : 1) + '%'
  if (unit === 's') return (precise ? value : value.toFixed(2)) + ' s'
  if (unit === 'ms') return value + ' ms'
  return number(value)
}

function Chart({ results, lead = false }: { results: Results; lead?: boolean }) {
  const series = lead
    ? ([
        ['median_lead_s', 'Median', '#38BDF8'],
        ['p25_lead_s', 'P25', '#F59E0B'],
      ] as const)
    : ([
        ['conflict_recall', 'Recall', '#38BDF8'],
        ['false_warning_rate', 'False warnings', '#EF4444'],
      ] as const)
  const data = methods.map(([key, , label]) => ({ ...results[key], label }))
  const unit = lead ? 's' : '%'
  return (
    <section className="lab-card lab-chart">
      <header>
        <h2>{lead ? 'Warning lead time' : 'Detection performance'}</h2>
        <div className="lab-legend">
          {series.map(([key, label, color]) => (
            <span key={key}>
              <i style={{ backgroundColor: color }} />
              {label}
            </span>
          ))}
        </div>
      </header>
      <div className="lab-plot" aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            layout="vertical"
            barGap={3}
            accessibilityLayer={false}
            margin={{ top: 2, right: 54, bottom: 0, left: 0 }}
          >
            <CartesianGrid horizontal={false} stroke="#263b57" strokeDasharray="3 4" />
            <XAxis
              type="number"
              domain={lead ? [0, 'auto'] : [0, 1]}
              tickCount={5}
              tickFormatter={(v) => (lead ? v + ' s' : Math.round(v * 100) + '%')}
              axisLine={false}
              tickLine={false}
              tick={{ fill: '#91a7c2', fontSize: 11 }}
              height={24}
            />
            <YAxis
              dataKey="label"
              type="category"
              width={112}
              interval={0}
              axisLine={false}
              tickLine={false}
              tickMargin={12}
              tick={{ fill: '#d4e2f3', fontSize: 11 }}
            />
            {series.map(([key, , color]) => (
              <Bar
                key={key}
                dataKey={key}
                fill={color}
                barSize={7}
                radius={[0, 1, 1, 0]}
                isAnimationActive={false}
              >
                <LabelList
                  dataKey={key}
                  position="right"
                  offset={6}
                  fill="#f1f5f9"
                  fontSize={11}
                  formatter={(value: unknown) => format(value, unit)}
                />
              </Bar>
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
}

function Matrix({ results }: { results: Results }) {
  const [expanded, setExpanded] = useState(false)
  const { conflicts, scenarios } = results.chakshu
  return (
    <section className="lab-card lab-matrix">
      <header>
        <h2>Method comparison</h2>
        <span>
          {conflicts} conflicts · {Number(scenarios) - Number(conflicts)} non-conflicts
        </span>
      </header>
      <div className="lab-scroll" tabIndex={0} role="region" aria-label="Benchmark comparison by method">
        <table>
          <thead>
            <tr>
              <th scope="col">Metric</th>
              {methods.map(([key, label]) => (
                <th key={key} scope="col">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {[...overview, ...(expanded ? diagnostics : [])].map(([key, name, unit]) => (
              <tr key={key}>
                <th scope="row">{name}</th>
                {methods.map(([method]) => (
                  <td key={method}>{format(results[method][key], unit, true)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <footer>
        <button type="button" onClick={() => setExpanded(!expanded)} aria-expanded={expanded}>
          {expanded ? 'Hide' : 'Show'} counts and duration <ChevronDown size={14} />
        </button>
        <span>Late warnings use detected conflicts as the denominator.</span>
      </footer>
    </section>
  )
}

type Method = 'chakshu' | 'line_of_sight' | 'presence' | 'without_unknown'
type Filter = 'all' | 'hit' | 'miss' | 'false_warning' | 'late_warning' | 'sensor_drop'
type Case = {
  case_id: number
  seed: number
  condition: Cohort
  motion: string
  method: string
  collision_s: number | null
  first_warning_s: number | null
  lead_s: number | null
  hit: boolean
  late: boolean
  false_warning: boolean
  kerb_sensor_dropped: boolean
  approach_sensor_dropped: boolean
  stale_packet_ms: number
  night_glare: boolean
  rain_intensity: number
}
type CasePage = { items: Case[]; total: number; page: number; page_size: number }
type Replay = (caseId: number) => void

function faults(row: Case) {
  return (
    [
      row.kerb_sensor_dropped && 'Kerb loss',
      row.approach_sensor_dropped && 'Radar loss',
      row.stale_packet_ms > 0 && 'Stale ' + row.stale_packet_ms + ' ms',
      row.night_glare && 'Night glare',
      row.rain_intensity > 0 && 'Rain ' + Math.round(100 * row.rain_intensity) + '%',
    ]
      .filter(Boolean)
      .join(' · ') || '—'
  )
}

function outcome(row: Case) {
  if (row.late) return <span className="lab-amber">Hit · late</span>
  if (row.hit) return <span className="lab-blue">Hit</span>
  if (row.false_warning) return <span className="lab-amber">False warning</span>
  if (row.collision_s !== null) return <span className="lab-red">Miss</span>
  return <span className="lab-muted">No conflict</span>
}

type Query = { cohort: Cohort; filter: Filter; method: Method; page: number }

function Cases({
  query,
  change,
  onReplay,
}: {
  query: Query
  change: (update: Partial<Query>) => void
  onReplay: Replay
}) {
  const { cohort, method, filter, page } = query
  const [data, setData] = useState<CasePage | null>(null)
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const filters: [Filter, string][] = [
    ['all', 'All'],
    ['hit', method === 'chakshu' ? 'CHAKSHU Hits' : 'Hits'],
    ['miss', method === 'chakshu' ? 'CHAKSHU Misses' : 'Misses'],
    ['false_warning', 'False Warnings'],
    ['late_warning', 'Late Warnings'],
    ['sensor_drop', 'Degraded Sensor Drop'],
  ]

  useEffect(() => {
    const controller = new AbortController()
    const params = new URLSearchParams({ condition: cohort, method, page: String(page), page_size: '10' })
    if (filter === 'sensor_drop') params.set('sensor_drop', 'true')
    else if (filter !== 'all') params.set('outcome', filter)
    setData(null)
    setFailed(false)
    api<CasePage>('benchmark/cases?' + params, undefined, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setData(result)
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true)
      })
    return () => controller.abort()
  }, [cohort, method, page, filter, attempt])

  const pages = data ? Math.ceil(data.total / data.page_size) : 0
  return (
    <section className="lab-card lab-cases">
      <header>
        <h2>Scenario case explorer</h2>
        <div className="lab-filters" role="group" aria-label="Case filters">
          {filters.map(([key, label]) => (
            <button
              type="button"
              key={key}
              aria-pressed={filter === key}
              onClick={() => change({ filter: key, cohort: key === 'sensor_drop' ? 'degraded' : cohort })}
            >
              {label}
            </button>
          ))}
        </div>
        <label className="lab-method">
          Method
          <select value={method} onChange={(e) => change({ method: e.target.value as Method })}>
            {methods.map(([key, label]) => (
              <option key={key} value={key === 'chakshu_no_unknown' ? 'without_unknown' : key}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </header>
      <div
        className="lab-scroll"
        role="region"
        tabIndex={0}
        aria-label="Saved benchmark cases"
        aria-busy={!data && !failed}
      >
        <table>
          <thead>
            <tr>
              {[
                'Case',
                'Scenario',
                'Injected faults',
                'Outcome',
                'Impact (s)',
                'First alert (s)',
                'Lead (s)',
                'Seed',
                'Replay',
              ].map((name) => (
                <th key={name} scope="col">
                  {name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data?.items.map((row) => (
              <tr key={row.case_id}>
                <th scope="row">#{String(row.case_id).padStart(3, '0')}</th>
                <td>{row.motion.replaceAll('_', ' ')}</td>
                <td>{faults(row)}</td>
                <td>{outcome(row)}</td>
                <td>{row.collision_s?.toFixed(3) ?? '—'}</td>
                <td>{row.first_warning_s?.toFixed(3) ?? '—'}</td>
                <td>{row.lead_s?.toFixed(3) ?? '—'}</td>
                <td>{row.seed}</td>
                <td>
                  <button
                    type="button"
                    className="lab-replay"
                    aria-label={'Replay in Workbench, case ' + row.case_id}
                    onClick={() => onReplay(row.case_id)}
                  >
                    <RotateCcw size={12} /> Replay in Workbench
                  </button>
                </td>
              </tr>
            ))}
            {!data?.items.length && (
              <tr>
                <td colSpan={9} className="lab-placeholder">
                  {failed ? (
                    <span role="alert">
                      The case log could not be loaded.{' '}
                      <button onClick={() => setAttempt(attempt + 1)}>Retry</button>
                    </span>
                  ) : data ? (
                    'No cases match these filters.'
                  ) : (
                    'Loading saved cases…'
                  )}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <footer>
        <span aria-live="polite">
          {data && (
            <>
              {data.total} {cohort} {data.total === 1 ? 'case' : 'cases'}
            </>
          )}
        </span>
        <div className="lab-paging">
          <button
            type="button"
            disabled={!data || page === 1}
            aria-label="Previous page"
            onClick={() => change({ page: page - 1 })}
          >
            <ChevronLeft size={14} />
          </button>
          {pages > 0 && (
            <label>
              Page
              <select value={page} onChange={(e) => change({ page: Number(e.target.value) })}>
                {Array.from({ length: pages }, (_, i) => (
                  <option key={i + 1}>{i + 1}</option>
                ))}
              </select>
              of {pages}
            </label>
          )}
          <button
            type="button"
            disabled={!data || page >= pages}
            aria-label="Next page"
            onClick={() => change({ page: page + 1 })}
          >
            <ChevronRight size={14} />
          </button>
        </div>
      </footer>
    </section>
  )
}

export default function Lab({ summary, onReplay }: { summary: Summary | null; onReplay: Replay }) {
  const [query, setQuery] = useState<Query>({ cohort: 'nominal', filter: 'all', method: 'chakshu', page: 1 })
  const { cohort } = query
  function change(update: Partial<Query>) {
    setQuery((prev) => ({ ...prev, page: 1, ...update }))
  }
  const [subset, setSubset] = useState<Summary | null>(null)
  const [live, setLive] = useState(false)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')
  const request = useRef<AbortController | null>(null)
  useEffect(() => () => request.current?.abort(), [])

  async function runSubset(seed: number) {
    const controller = new AbortController()
    request.current = controller
    setError('')
    setRunning(true)
    try {
      const response = await fetch('/api/benchmark/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scenarios: 100, seed }),
        signal: controller.signal,
      })
      if (response.status === 409) {
        setError('Another benchmark is running. Try again after it finishes.')
        return
      }
      if (!response.ok) throw new Error()
      const report: Summary = await response.json()
      if (!report.nominal?.chakshu || !report.degraded?.chakshu) throw new Error()
      setSubset(report)
      setLive(true)
    } catch {
      if (!controller.signal.aborted) setError('The subset run failed. Check the local API and try again.')
    } finally {
      if (!controller.signal.aborted) setRunning(false)
    }
  }

  if (!summary)
    return (
      <p className="lab-status" role="status">
        Waiting for the local benchmark summary…
      </p>
    )
  const report = live && subset ? subset : summary
  const results = report[cohort]
  return (
    <div className="lab">
      <section className="lab-controls" aria-label="Benchmark controls">
        <h1>Benchmark &amp; failure inspector</h1>
        <div className="lab-cohorts" role="group" aria-label="Conditions">
          {(['nominal', 'degraded'] as const).map((key) => (
            <button
              type="button"
              key={key}
              aria-pressed={cohort === key}
              onClick={() =>
                change({
                  cohort: key,
                  filter: query.filter === 'sensor_drop' && key === 'nominal' ? 'all' : query.filter,
                })
              }
            >
              {key === 'nominal' ? 'Nominal' : 'Degraded'} <span>{report[key].chakshu.scenarios}</span>
            </button>
          ))}
        </div>
        <div className="lab-source" aria-live="polite">
          {live ? <FlaskConical size={16} /> : <Database size={15} />}
          {subset ? (
            <label>
              <select
                aria-label="Benchmark source"
                value={live ? 'subset' : 'saved'}
                onChange={(e) => setLive(e.target.value === 'subset')}
              >
                <option value="saved">Saved · {number(summary.scenarios)} cases</option>
                <option value="subset">Live · {number(subset.scenarios)} cases</option>
              </select>
              <ChevronDown size={14} />
            </label>
          ) : (
            <span>{number(report.scenarios)} scenarios</span>
          )}
          <span className="lab-seed">Seed {report.seed}</span>
        </div>
        <button type="button" className="lab-run" disabled={running} onClick={() => runSubset(report.seed)}>
          {running ? (
            <LoaderCircle className="animate-spin" size={15} />
          ) : (
            <Play size={14} fill="currentColor" />
          )}
          {running ? 'Running subset…' : 'Run 100 scenarios'}
        </button>
      </section>
      {error && (
        <p className="lab-status" role="alert">
          {error}
        </p>
      )}
      <div className="lab-overview">
        <Matrix results={results} />
        <div className="lab-charts">
          <Chart results={results} />
          <Chart results={results} lead />
        </div>
      </div>
      {live ? (
        <section className="lab-card lab-return">
          <h2>Scenario case explorer</h2>
          <span>Case replay uses the saved benchmark.</span>
          <button type="button" onClick={() => setLive(false)}>
            View saved cases
          </button>
        </section>
      ) : (
        <Cases query={query} change={change} onReplay={onReplay} />
      )}
      <p className="lab-notes">
        {cohort === 'nominal'
          ? 'Nominal trials exclude injected weather and sensor faults.'
          : 'Degraded trials include rain, glare, sensor dropout or stale packets.'}{' '}
        Caution burden measures time in OCCLUDED or DEGRADED. Only CONFLICT and CRITICAL count as predictive
        alerts.
      </p>
    </div>
  )
}
