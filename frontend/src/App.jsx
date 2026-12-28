import { useCallback, useEffect, useState } from 'react'
import useSaved from './useSaved.js'
import newSince from './newSince.js'
import EventList from './components/EventList.jsx'
import CalendarView from './components/CalendarView.jsx'
import VenueSheet from './components/VenueSheet.jsx'
import Brand from './components/Brand.jsx'
import { filterEvents, getEvents, getVenues } from './api.js'

const WHEN = [['tonight', 'Tonight'], ['weekend', 'Weekend'], ['all', 'Upcoming'], ['calendar', 'Calendar']]
const TYPES = ['music'] // art tracking is off for now

function load() {
  try { return JSON.parse(localStorage.getItem('filters')) || {} } catch { return {} }
}

export default function App() {
  const [when, setWhen] = useState(() => load().when || 'all')
  const [selected, setSelected] = useState(() => load().selected || []) // empty = all venues
  const [venues, setVenues] = useState([])
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)
  const [sheet, setSheet] = useState(false)
  const [tick, setTick] = useState(0)
  const [genre, setGenre] = useState('')
  const [savedOnly, setSavedOnly] = useState(false)
  const [saved, toggleSaved] = useSaved()
  const [query, setQuery] = useState('')
  const [newOnly, setNewOnly] = useState(false)
  const [since] = useState(newSince)
  const words = query.toLowerCase().split(/\s+/).filter(Boolean)
  const calendar = when === 'calendar'
  const anyDate = calendar || words.length > 0 || newOnly // these look through every date

  useEffect(() => {
    try { localStorage.setItem('filters', JSON.stringify({ when, selected })) } catch { /* private mode */ }
  }, [when, selected])

  useEffect(() => {
    getVenues().then(setVenues).catch(() => setError(true))
  }, [tick])

  // Refetch when the phone app is reopened, so "Tonight" never shows yesterday.
  useEffect(() => {
    const wake = () => document.visibilityState === 'visible' && setTick(t => t + 1)
    document.addEventListener('visibilitychange', wake)
    return () => document.removeEventListener('visibilitychange', wake)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    setError(false)
    const filters = savedOnly // saved shows ignore the other filters
      ? { when: 'all', venues: [], types: TYPES }
      : { when: 'all', venues: selected, types: TYPES } // every date, so each tab can show its count
    getEvents(filters, controller.signal)
      .then(setData)
      .catch(e => e.name !== 'AbortError' && setError(true))
    return () => controller.abort()
  }, [selected, savedOnly, tick])

  const closeSheet = useCallback(() => setSheet(false), [])
  const inRange = range => filterEvents(data?.events || [], { when: range, venues: [], types: TYPES }, data?.today)
  const ranged = data && (savedOnly || anyDate ? data.events : inRange(when))
  const genres = [...new Set((ranged || []).map(e => e.genre).filter(Boolean))].sort()
  if (genre && !genres.includes(genre)) genres.unshift(genre)
  const matches = e => {
    const text = `${e.title} ${e.venue}`.toLowerCase()
    return words.every(w => text.includes(w))
  }
  const View = calendar ? CalendarView : EventList
  const passes = e => (!genre || e.genre === genre) && (!newOnly || Date.parse(e.added) > since)
  const events = ranged?.filter(e => matches(e) && (savedOnly ? saved.has(e.id) : passes(e)))
  // How many shows each tab holds under the current filters.
  const counts = data && !savedOnly ? Object.fromEntries(['tonight', 'weekend', 'all']
    .map(range => [range, inRange(range).filter(e => matches(e) && passes(e)).length])) : {}
  const reset = () => { setWhen('all'); setSelected([]); setGenre(''); setSavedOnly(false); setQuery(''); setNewOnly(false) }

  return (
    <div className="mx-auto min-h-dvh max-w-xl pb-16">
      <Brand />
      <header className="sticky top-0 z-10 space-y-3 border-b border-white/10 bg-navy/95 px-4 pb-3 pt-[max(0.75rem,env(safe-area-inset-top))] backdrop-blur">
        <div className="grid grid-cols-4 gap-1 rounded-xl bg-white/5 p-1" role="group" aria-label="When">
          {WHEN.map(([id, label]) => (
            <button key={id} onClick={() => setWhen(id)} aria-pressed={when === id}
              className={`flex min-h-11 flex-col items-center justify-center rounded-lg text-sm font-semibold leading-tight ${when === id ? 'bg-linear-to-r from-pulse-pink to-pulse-cyan text-navy' : 'text-zinc-400'}`}>
              {label}
              {counts[id] !== undefined && <span className="text-[11px] font-normal tabular-nums opacity-70">{counts[id].toLocaleString('en-US')}</span>}
            </button>
          ))}
        </div>

        <div className="flex gap-2">
          <input type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder="Search bands or venues"
            aria-label="Search bands or venues" enterKeyHint="search"
            className="min-h-11 min-w-0 flex-1 rounded-full border border-white/10 bg-white/5 px-4 text-base placeholder:text-zinc-500" />
          <button onClick={() => setNewOnly(v => !v)} aria-pressed={newOnly} disabled={savedOnly}
            className={`min-h-11 whitespace-nowrap rounded-full border px-3 text-sm font-semibold disabled:opacity-40 ${newOnly ? 'border-pulse-cyan bg-pulse-cyan/15 text-pulse-cyan' : 'border-white/10'}`}>
            Just added
          </button>
        </div>

        <div className="flex gap-2">
          <select value={genre} onChange={e => setGenre(e.target.value)} disabled={savedOnly} aria-label="Genre"
            className={`min-h-11 min-w-0 flex-1 rounded-full border bg-navy px-4 text-sm font-semibold disabled:opacity-40 ${genre ? 'border-pulse-cyan text-pulse-cyan' : 'border-white/10'}`}>
            <option value="">All genres</option>
            {genres.map(g => <option key={g} value={g}>{g}</option>)}
          </select>
          <button onClick={() => setSheet(true)} aria-haspopup="dialog"
            className={`min-h-11 whitespace-nowrap rounded-full border px-3 text-sm font-semibold ${selected.length ? 'border-pulse-cyan text-pulse-cyan' : 'border-white/10'}`}>
            Venues{selected.length ? ` · ${selected.length}` : ''} ▾
          </button>
          <button onClick={() => setSavedOnly(v => !v)} aria-pressed={savedOnly}
            className={`min-h-11 whitespace-nowrap rounded-full border px-3 text-sm font-semibold ${savedOnly ? 'border-pulse-pink bg-pulse-pink/15 text-pulse-pink' : 'border-white/10'}`}>
            ♥ Saved{saved.size ? ` · ${saved.size}` : ''}
          </button>
        </div>
      </header>

      <main className="px-4">
        {error && (
          <p role="alert" className="mt-4 rounded-lg bg-red-500/15 p-3 text-sm text-red-200">
            Couldn't load shows. <button className="font-semibold underline" onClick={() => setTick(t => t + 1)}>Try again</button>
          </p>
        )}
        {events?.some(e => e.is_demo) && (
          <p className="mt-4 rounded-lg border border-dashed border-pulse-cyan/50 p-3 text-sm text-amber-200">
            Sample data: entries marked DEMO are made up.
          </p>
        )}
        <View events={events} today={data?.today} onReset={reset} saved={saved} onSave={toggleSaved}
          empty={savedOnly && !saved.size ? 'No saved shows yet. Tap ♡ on a show to keep it here.'
            : newOnly ? 'Nothing new since your last visit. New shows are picked up each morning.' : undefined} />
        {data?.updatedAt && (
          <p className="mt-8 text-center text-xs text-zinc-500">
            Updated {new Date(data.updatedAt).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}. Check the venue before you go.
          </p>
        )}
      </main>

      {sheet && <VenueSheet venues={venues} selected={selected} onChange={setSelected} onClose={closeSheet} />}
    </div>
  )
}
