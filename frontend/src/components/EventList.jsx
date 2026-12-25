const asDate = iso => new Date(`${iso}T12:00:00`) // noon avoids time-zone day shifts

function dayLabel(iso, today) {
  const diff = Math.round((asDate(iso) - asDate(today)) / 86400000)
  const date = asDate(iso).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })
  return diff === 0 ? `Tonight · ${date}` : diff === 1 ? `Tomorrow · ${date}` : date
}

const clock = t => {
  if (!t) return null
  const [h, m] = t.split(':').map(Number)
  return `${h % 12 || 12}${m ? `:${String(m).padStart(2, '0')}` : ''} ${h < 12 ? 'AM' : 'PM'}`
}

function Card({ e }) {
  const art = e.event_type === 'art'
  const meta = [clock(e.time), e.price, e.age_limit].filter(Boolean).join(' · ')
  const Tag = e.source_url ? 'a' : 'div'
  const link = e.source_url ? { href: e.source_url, target: '_blank', rel: 'noopener noreferrer' } : {}
  return (
    <li>
      <Tag {...link} className={`block rounded-xl border-l-4 bg-white/5 px-4 py-3 ${art ? 'border-teal-300' : 'border-fuchsia-400'} ${e.source_url ? 'active:bg-white/10' : ''}`}>
        <div className="flex items-start justify-between gap-3">
          <h3 className="min-w-0 break-words text-lg font-bold leading-snug">{e.title}</h3>
          <span className={`shrink-0 text-xs font-bold uppercase ${art ? 'text-teal-300' : 'text-fuchsia-300'}`}>{e.event_type}</span>
        </div>
        <p className="text-sm text-zinc-300">{e.venue}</p>
        <p className="mt-1 text-sm text-zinc-500">{meta || 'Time and price not listed'}{e.source_url && ' ↗'}</p>
      </Tag>
    </li>
  )
}

export default function EventList({ events, today, onReset }) {
  if (!events) return <p className="mt-8 text-center text-zinc-500">Loading shows…</p>
  if (!events.length) {
    return (
      <div className="mt-12 text-center text-zinc-400">
        <p>No shows match these filters.</p>
        <button onClick={onReset} className="mt-3 min-h-11 rounded-full border border-white/20 px-5 text-sm font-semibold">Reset filters</button>
      </div>
    )
  }
  const days = events.reduce((map, e) => map.set(e.date, [...(map.get(e.date) || []), e]), new Map())
  return [...days].map(([date, list]) => (
    <section key={date} className="mt-6">
      <h2 className="mb-2 text-xs font-bold uppercase tracking-widest text-amber-300">{dayLabel(date, today)}</h2>
      <ul className="space-y-2">{list.map(e => <Card key={e.id} e={e} />)}</ul>
    </section>
  ))
}
