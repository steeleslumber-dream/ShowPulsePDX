import { useState } from 'react'
import EventList from './EventList.jsx'

const utc = iso => new Date(`${iso}T12:00:00Z`)
const label = (iso, options) => utc(iso).toLocaleDateString('en-US', { timeZone: 'UTC', ...options })

// Month grid with a show count on each day; tap a day to list its shows underneath.
export default function CalendarView({ events, today, onReset, saved, onSave, empty }) {
  const [month, setMonth] = useState(null)
  const [day, setDay] = useState(null)
  if (!events) return <EventList events={events} />

  const counts = new Map()
  const hearts = new Set()
  for (const e of events) {
    counts.set(e.date, (counts.get(e.date) || 0) + 1)
    if (saved.has(e.id)) hearts.add(e.date)
  }
  const dates = [...counts.keys()].sort()
  const first = today.slice(0, 7)
  const last = dates.at(-1)?.slice(0, 7) || first
  // Until a month is picked, show the first one with a match (so a search jumps to it).
  const shown = month || dates[0]?.slice(0, 7) || first
  const inMonth = dates.filter(d => d.startsWith(shown))
  const picked = day?.startsWith(shown) ? day : inMonth[0]

  const start = utc(`${shown}-01`)
  const length = new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth() + 1, 0)).getUTCDate()
  const step = n => {
    const d = new Date(start)
    d.setUTCMonth(d.getUTCMonth() + n)
    setMonth(d.toISOString().slice(0, 7))
  }
  const arrow = 'size-11 rounded-full border border-white/10 text-xl disabled:opacity-25'

  return (
    <>
      <div className="mt-4 flex items-center justify-between">
        <button onClick={() => step(-1)} disabled={shown <= first} aria-label="Previous month" className={arrow}>‹</button>
        <h2 className="text-lg font-bold" aria-live="polite">{label(`${shown}-01`, { month: 'long', year: 'numeric' })}</h2>
        <button onClick={() => step(1)} disabled={shown >= last} aria-label="Next month" className={arrow}>›</button>
      </div>

      <div className="mt-3 grid grid-cols-7 gap-1 text-center">
        {['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'].map(d => <span key={d} className="text-xs font-semibold text-zinc-500">{d}</span>)}
        {Array.from({ length: start.getUTCDay() }, (_, i) => <span key={`blank${i}`} />)}
        {Array.from({ length }, (_, i) => {
          const iso = `${shown}-${String(i + 1).padStart(2, '0')}`
          const n = counts.get(iso)
          const on = iso === picked
          return (
            <button key={iso} disabled={!n} onClick={() => setDay(iso)} aria-pressed={on}
              aria-label={`${label(iso, { month: 'long', day: 'numeric' })}, ${n || 'no'} shows`}
              className={`relative flex min-h-13 flex-col items-center justify-center rounded-lg leading-tight ${on ? 'bg-linear-to-br from-pulse-pink to-pulse-cyan text-navy' : n ? 'bg-white/5' : 'text-zinc-600'} ${iso === today && !on ? 'ring-1 ring-pulse-cyan' : ''}`}>
              <span className="text-sm font-bold">{i + 1}</span>
              {n && <span className={`text-[0.7rem] font-semibold ${on ? '' : 'text-pulse-cyan'}`}>{n}</span>}
              {hearts.has(iso) && <span className={`absolute right-0.5 top-0 text-[0.65rem] ${on ? '' : 'text-pulse-pink'}`}>♥</span>}
            </button>
          )
        })}
      </div>
      <p className="mt-2 text-center text-xs text-zinc-500">Small numbers are how many shows that day. ♥ marks a saved show.</p>

      <EventList events={events.filter(e => e.date === picked)} today={today} onReset={onReset} saved={saved} onSave={onSave}
        empty={events.length ? 'No shows this month match.' : empty} />
    </>
  )
}
