import { useState } from 'react'
import {
  MapPin,
  Radar,
  ScanLine,
  Cpu,
  Monitor,
  Wrench,
  Minus,
  Plus,
  Milestone,
  IndianRupee,
  ChartNoAxesColumn,
} from 'lucide-react'
import './secondary.css'

const costs = [
  { label: 'Approach radar', low: 70, high: 140, Icon: Radar },
  { label: 'Kerb sensing', low: 20, high: 45, Icon: ScanLine },
  { label: 'Edge processing', low: 15, high: 30, Icon: Cpu },
  { label: 'Warning displays', low: 40, high: 90, Icon: Monitor },
  { label: 'Installation', low: 55, high: 110, Icon: Wrench },
]
const phases = [
  ['Site survey', 'Verify sightlines, bus stopping positions, sensor coverage and mounting access.'],
  ['Shadow-mode observation', 'Log detections and predictions locally with public warnings disabled.'],
  [
    'Independent annotated audit',
    'Compare warnings with independently labeled conflicts. Review misses, delays and false alarms.',
  ],
  ['Controlled warning trial', 'Activate advisories only after the audit and road-authority approval.'],
  [
    'Impact evaluation',
    'Compare approach speeds, yielding and near-conflict rates, adjusted for traffic exposure.',
  ],
]
const lower = costs.reduce((sum, item) => sum + item.low, 0)
const upper = costs.reduce((sum, item) => sum + item.high, 0)
const lakh = (amount: number) => (amount / 100).toFixed(2)
const range = (low: number, high: number) => '₹' + lakh(low) + '–' + lakh(high)
const counts = [1, 2, 3, 4, 5, 6]

export default function Pilot() {
  const [count, setCount] = useState(1)
  return (
    <section className="cx-lab">
      <div className="cx-heading">
        <h1>
          Balugaon <b>NH-16</b> pilot &amp; cost architecture
        </h1>
        <span>[PRELIMINARY ESTIMATE]</span>
      </div>
      <div className="cx-pilot">
        <div className="cx-stack">
          <div className="cx-panel">
            <div className="cx-head">
              <h2>
                <IndianRupee />
                Installation estimate
              </h2>
              <span className="cx-micro">INR · lakh</span>
            </div>
            <div className="cx-counter">
              <div>
                <span>Carriageways</span>
                <div role="group" aria-label="Carriageway count">
                  <button
                    aria-label="Remove a carriageway"
                    disabled={count === 1}
                    onClick={() => setCount(count - 1)}
                  >
                    <Minus size={13} />
                  </button>
                  {counts.map((n) => (
                    <button key={n} aria-pressed={n === count} onClick={() => setCount(n)}>
                      {n}
                    </button>
                  ))}
                  <button
                    aria-label="Add a carriageway"
                    disabled={count === 6}
                    onClick={() => setCount(count + 1)}
                  >
                    <Plus size={13} />
                  </button>
                </div>
              </div>
              <div>
                <span>Estimated total</span>
                <output>{range(count * lower, count * upper)} lakh</output>
              </div>
            </div>
            <div className="cx-table-wrap">
              <table className="cx-cost">
                <thead>
                  <tr>
                    <th>Component</th>
                    <th>Per carriageway</th>
                    <th>Low × {count}</th>
                    <th>High × {count}</th>
                  </tr>
                </thead>
                <tbody>
                  {costs.map(({ label, low, high, Icon }) => (
                    <tr key={label}>
                      <th>
                        <span>
                          <Icon size={15} />
                          {label}
                        </span>
                      </th>
                      <td>{range(low, high)}</td>
                      <td>₹{lakh(low * count)}</td>
                      <td>₹{lakh(high * count)}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr>
                    <th>Total (lakh)</th>
                    <td>{range(lower, upper)}</td>
                    <td>₹{lakh(lower * count)}</td>
                    <td>₹{lakh(upper * count)}</td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>
          <div className="cx-panel">
            <div className="cx-head">
              <h2>
                <ChartNoAxesColumn />
                Deployment scale
              </h2>
              <span className="cx-micro">Total cost range · ₹ lakh</span>
            </div>
            <div className="cx-scale">
              {counts.map((n) => (
                <div key={n} className={n === count ? 'cx-selected' : ''}>
                  <span>{n}×</span>
                  <div>
                    <i
                      style={{
                        left: (100 * lower * n) / (6 * upper) + '%',
                        width: (100 * (upper - lower) * n) / (6 * upper) + '%',
                      }}
                    />
                  </div>
                  <span>{range(n * lower, n * upper)}</span>
                </div>
              ))}
            </div>
            <p className="cx-note">
              Each carriageway uses the same equipment and installation assumptions. Site measurements and
              supplier quotations are pending.
            </p>
          </div>
        </div>
        <div className="cx-panel cx-plan">
          <div className="cx-head">
            <h2>
              <Milestone />
              Shadow-mode pilot
            </h2>
            <span className="cx-micro">05 phases</span>
          </div>
          <div className="cx-location">
            <MapPin size={19} />
            <div>
              <strong>
                Balugaon · <b>NH-16</b>
              </strong>
              <p>Proposed service-road crossing, Khordha, Odisha</p>
            </div>
          </div>
          <ol>
            {phases.map(([title, detail], i) => (
              <li key={title}>
                <span>0{i + 1}</span>
                <div>
                  <h3>{title}</h3>
                  <p>{detail}</p>
                </div>
              </li>
            ))}
          </ol>
          <p className="cx-note">
            Potential deployment partners include NHAI and the Odisha Works Department. Field approval is
            pending.
          </p>
        </div>
      </div>
    </section>
  )
}
