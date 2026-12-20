const blue = '#38BDF8',
  amber = '#F59E0B'
const series = (length: number) => Array.from({ length }, (_, i) => i)

export function Bus({ x, y, w, h }: { x: number; y: number; w: number; h: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${w / 120} ${h / 44})`}>
      <rect x="-2" y="3" width="123" height="45" rx="8" fill="#030914" opacity=".65" />
      <rect width="120" height="44" rx="6" fill="#e89516" stroke="#050e1e" strokeWidth="1.5" />
      <rect x="3" y="2" width="114" height="40" rx="5" fill="#ffc24f" />
      {[2, 37].map((y) => (
        <g key={y}>
          {series(8).map((i) => (
            <rect key={i} x={8 + 12 * i} y={y} width="10" height="5" rx="1" fill="#183049" />
          ))}
        </g>
      ))}
      <path d="M106 4L116 7V37L106 40L108 31V13Z" fill="#163047" />
      <path d="M112 7L113 36" stroke="#577187" strokeWidth="2" />
      <rect x="8" y="8" width="96" height="28" rx="4" fill="#ffcc66" stroke="#ffe5a3" />
      <rect x="15" y="12" width="24" height="20" rx="2" fill="#bc7418" />
      {series(5).map((i) => (
        <path key={i} d={`M${18 + i * 4} 14v16`} stroke="#f5b84f" strokeWidth="2" />
      ))}
      <rect x="48" y="14" width="18" height="16" rx="2" fill="#f7b141" stroke="#d39231" />
      <rect x="80" y="14" width="16" height="16" rx="2" fill="#f7b141" stroke="#d39231" />
      <path d="M111 5V-3h4M111 39v8h4" stroke="#a1b2c5" strokeWidth="2" fill="none" />
      <path d="M2 5v7m0 20v7" stroke="#f43f43" strokeWidth="3" />
    </g>
  )
}
export function Bike({ x, y, small = false }: { x: number; y: number; small?: boolean }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${small ? 0.69 : 1})`}>
      <ellipse rx="26" ry="15" fill="#0a1629" opacity=".43" />
      <rect x="-22" y="-5" width="44" height="10" rx="4" fill="#060b13" stroke="#a1b3c8" />
      <rect x="-18" y="-6" width="32" height="12" rx="4" fill="#098bc6" stroke="#8bdbff" />
      <path d="M-12 -7H8L15 0L8 7H-12" stroke="#152c41" strokeWidth="3" />
      <path d="M10 -10V10" stroke="#d7e3ed" strokeWidth="2" />
      <path
        d="M10 -9L-5 -8Q-9 0 -5 8L10 9"
        stroke={blue}
        fill="#147cae"
        strokeWidth="3"
        strokeLinejoin="round"
      />
      <circle r="7.5" cx="1" fill="#09243d" stroke="#0c182a" strokeWidth="2" />
      <circle r="6" cx="1" fill="#e4f3fd" />
      <path d="M4 -5Q8 0 4 5" stroke="#35516c" strokeWidth="3" fill="none" />
      <path d="M15 -3V3" stroke="#fffce0" strokeWidth="3" />
      <path d="M-19 -3V3" stroke="#ef4444" strokeWidth="3" />
    </g>
  )
}
export function Person({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <circle r="12" fill="#f59e0b30" stroke={amber} strokeDasharray="3 2" />
      <path d="M-4 -5v6m8-3v7" stroke="#fff" strokeWidth="3" strokeLinecap="round" />
      <ellipse rx="7" ry="4.8" fill="#f59e0b" stroke="#592f08" />
      <circle r="4" fill="#ffe1b2" stroke="#502e11" strokeWidth="1.4" />
    </g>
  )
}
