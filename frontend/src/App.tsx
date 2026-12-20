import { lazy, Suspense, useState, useEffect } from 'react'
import {
  ChartNoAxesCombined,
  Gauge,
  MapPinned,
  MapPin,
  Maximize,
  Minimize,
  ScanLine,
  Radio,
  X,
} from 'lucide-react'
import '@fontsource/ibm-plex-mono/latin-400.css'
import '@fontsource/ibm-plex-mono/latin-500.css'
import '@fontsource/ibm-plex-mono/latin-600.css'
import './style.css'
import { api, type Summary, type Preset } from './types'
import Simulator from './Simulator'
import Physics from './Physics'
import Pilot from './Pilot'
const Lab = lazy(() => import('./Lab'))

const pages = [
  { name: 'Workbench', title: 'Occlusion simulator', icon: ScanLine, id: 'simulator' },
  { name: 'Benchmark lab', title: 'Benchmark & ablation lab', icon: ChartNoAxesCombined, id: 'benchmark' },
  { name: 'Physics lab', title: 'Stopping-distance explorer', icon: Gauge, id: 'physics' },
  { name: 'Pilot plan', title: 'Pilot plan & cost estimator', icon: MapPinned, id: 'pilot' },
]
const current = () => pages.find((p) => p.id === location.hash.slice(1)) ?? pages[0]

export default function App() {
  const [page, change] = useState(current)
  const [requestedCase, requestCase] = useState<{ id: number } | null>(null)
  const [full, fullscreen] = useState(false)
  const [health, setHealth] = useState<{ processing_hz: number; version: string } | null>(null)
  const [summary, setSummary] = useState<Summary | null>(null)
  const [presets, setPresets] = useState<Preset[]>([])
  const [error, fail] = useState('')
  const [attempt, retry] = useState(0)
  useEffect(() => {
    function nav() {
      change(current())
      window.scrollTo(0, 0)
    }
    function fs() {
      fullscreen(Boolean(document.fullscreenElement))
    }
    window.addEventListener('hashchange', nav)
    document.addEventListener('fullscreenchange', fs)
    return () => {
      window.removeEventListener('hashchange', nav)
      document.removeEventListener('fullscreenchange', fs)
    }
  }, [])
  useEffect(() => {
    fail('')
    const check = () =>
      api<{ processing_hz: number; version: string }>('health')
        .then(setHealth)
        .catch(() => setHealth(null))
    check()
    const id = setInterval(check, 10000)
    api<Preset[]>('presets')
      .then(setPresets)
      .catch(() => fail('Cannot load simulation presets. Check the local API.'))
    api<Summary>('benchmark/summary')
      .then(setSummary)
      .catch(() => fail('Benchmark unavailable. Check the local API and saved report.'))
    return () => clearInterval(id)
  }, [attempt])
  return (
    <div className="shell">
      <header className="mast">
        <a href="#simulator" className="brand">
          <img src="/eye.svg" alt="" />
          CHAKSHU <small>v2.0</small>
        </a>
        <nav aria-label="Workspaces">
          {pages.map(({ icon: Icon, id, name }) => (
            <a
              key={id}
              title={name}
              aria-label={name}
              aria-current={page.id === id ? 'page' : undefined}
              href={'#' + id}
            >
              <Icon size={16} />
              <span>{name}</span>
            </a>
          ))}
        </nav>
        <span className="location">
          <MapPin size={14} /> Balugaon · NH-16
        </span>
        <span className={'connect ' + (health ? 'blue' : 'amber')}>
          <Radio size={15} />
            {health
              ? (['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname) ? 'Local' : 'Hosted') +
                ' · ' + health.processing_hz + ' Hz'
              : 'API offline'}
        </span>
        <button
          className="iconbutton expand"
          title="Fullscreen"
          aria-label="Toggle fullscreen"
          onClick={() => (full ? document.exitFullscreen() : document.documentElement.requestFullscreen())}
        >
          {full ? <Minimize size={16} /> : <Maximize size={16} />}
        </button>
      </header>
      <main>
        {error && (
          <div role="alert" className="error">
            {error}
            <button onClick={() => retry(attempt + 1)}>Retry</button>
            <button aria-label="Dismiss" onClick={() => fail('')}>
              <X size={16} />
            </button>
          </div>
        )}
        {presets.length > 0 && (
          <div hidden={page.id !== 'simulator'}>
            <Simulator
              requestedCase={requestedCase}
              active={page.id === 'simulator'}
              presets={presets}
              summary={summary}
            />
          </div>
        )}
        {page.id === 'benchmark' && (
          <Suspense fallback={<p>Loading lab…</p>}>
            <Lab
              summary={summary}
              onReplay={(id) => {
                requestCase({ id })
                location.hash = 'simulator'
              }}
            />
          </Suspense>
        )}
        {page.id === 'physics' && <Physics />}
        {page.id === 'pilot' && <Pilot />}
      </main>
    </div>
  )
}
