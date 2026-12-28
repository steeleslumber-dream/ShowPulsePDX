import { useState } from 'react'
import { appleHref, googleHref, share } from '../actions.js'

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

const q = encodeURIComponent
const listenLinks = e => e.artist && [
  e.apple && ['Apple Music', e.apple],
  ['Spotify', `https://open.spotify.com/search/${q(e.artist)}`],
  ['Bandcamp', `https://bandcamp.com/search?q=${q(e.artist)}&item_type=b`],
  ['YouTube', `https://www.youtube.com/results?search_query=${q(`${e.artist} band`)}`],
].filter(Boolean)

const outside = { target: '_blank', rel: 'noopener noreferrer' }

function Card({ e, saved, onSave }) {
  const art = e.event_type === 'art'
  const meta = [clock(e.time), e.age_limit].filter(Boolean).join(' · ')
  const links = listenLinks(e)
  const [copied, setCopied] = useState(false)
  const [picking, setPicking] = useState(false)
  const onShare = async () => {
    if (await share(e) === 'copied') {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }
  const action = 'flex min-h-11 flex-1 items-center justify-center rounded-full bg-white/5 px-3 text-sm font-semibold'
  return (
    <li className={`rounded-xl border-l-4 bg-white/5 px-4 py-3 ${art ? 'border-pulse-cyan' : 'border-pulse-pink'}`}>
      <div className="flex items-start justify-between gap-2">
        <h3 className="min-w-0 break-words text-lg font-bold leading-snug">{e.title}</h3>
        <button onClick={() => onSave(e.id)} aria-pressed={saved} aria-label={`${saved ? 'Unsave' : 'Save'} ${e.title}`}
          className={`-mr-2 -mt-2 size-11 shrink-0 text-2xl ${saved ? 'text-pulse-pink' : 'text-zinc-500'}`}>
          {saved ? '♥' : '♡'}
        </button>
      </div>
      <p className="text-sm text-zinc-300">{e.venue}{e.genre && <span className="text-zinc-500"> · {e.genre}</span>}</p>
      {meta && <p className="text-sm text-zinc-500">{meta}</p>}
      <div className="mt-1 flex items-center justify-between gap-3">
        <span className={`text-base font-bold ${e.price ? 'text-pulse-cyan' : 'text-zinc-500'}`}>{e.price || 'Price not listed'}</span>
        {e.source_url && <a href={e.source_url} {...outside} className="flex min-h-11 items-center rounded-full border border-white/20 px-4 text-sm font-semibold">Show info ↗</a>}
      </div>
      <div className="mt-2 flex gap-2">
        <button onClick={() => setPicking(v => !v)} aria-expanded={picking} className={action}>+ Calendar</button>
        <button onClick={onShare} className={action}>{copied ? 'Copied ✓' : 'Share'}</button>
      </div>
      {picking && (
        <div className="mt-2 flex gap-2">
          <a href={googleHref(e)} {...outside} onClick={() => setPicking(false)} className={`${action} border border-pulse-cyan/50`}>Google</a>
          <a href={appleHref(e)} onClick={() => setPicking(false)} className={`${action} border border-pulse-cyan/50`}>Apple</a>
        </div>
      )}
      {links && (
        <p className="flex flex-wrap items-center gap-x-4 text-sm">
          <span className="text-zinc-500">Listen:</span>
          {links.map(([name, href]) => <a key={name} href={href} {...outside} className="flex min-h-11 items-center underline decoration-white/30">{name}</a>)}
        </p>
      )}
    </li>
  )
}

export default function EventList({ events, today, onReset, saved, onSave, empty }) {
  if (!events) return <p className="mt-8 text-center text-zinc-500">Loading shows…</p>
  if (!events.length) {
    return (
      <div className="mt-12 text-center text-zinc-400">
        <p>{empty || 'No shows match these filters.'}</p>
        <button onClick={onReset} className="mt-3 min-h-11 rounded-full border border-white/20 px-5 text-sm font-semibold">Reset filters</button>
      </div>
    )
  }
  const days = events.reduce((map, e) => map.set(e.date, [...(map.get(e.date) || []), e]), new Map())
  return [...days].map(([date, list]) => (
    <section key={date} className="mt-6">
      <h2 className="mb-2 text-xs font-bold uppercase tracking-widest text-pulse-cyan">{dayLabel(date, today)}</h2>
      <ul className="space-y-2">{list.map(e => <Card key={e.id} e={e} saved={saved.has(e.id)} onSave={onSave} />)}</ul>
    </section>
  ))
}
