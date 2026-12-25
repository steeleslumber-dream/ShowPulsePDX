import { useCallback, useEffect, useState } from 'react'
import useSaved from './useSaved.js'
import EventList from './components/EventList.jsx'
import VenueSheet from './components/VenueSheet.jsx'
import { getEvents, getVenues } from './api.js'

const WHEN = [['tonight', 'Tonight'], ['weekend', 'This Weekend'], ['all', 'All Upcoming']]
const TYPES = [['music', 'Music', 'bg-fuchsia-400'], ['art', 'Art', 'bg-teal-300']]

function load() {
  try { return JSON.parse(localStorage.getItem('filters')) || {} } catch { return {} }
}

export default function App() {
  const [when, setWhen] = useState(() => load().when || 'all')
  const [types, setTypes] = useState(() => load().types || ['music', 'art'])
  const [selected, setSelected] = useState(() => load().selected || []) // empty = all venues
  const [venues, setVenues] = useState([])
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)
  const [sheet, setSheet] = useState(false)
  const [tick, setTick] = useState(0)
  const [genre, setGenre] = useState('')
  const [savedOnly, setSavedOnly] = useState(false)
  const [saved, toggleSaved] = useSaved()

  useEffect(() => {
    try { localStorage.setItem('filters', JSON.stringify({ when, types, selected })) } catch { /* private mode */ }
  }, [when, types, selected])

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
    if (!types.length && !savedOnly) return
    const controller = new AbortController()
    setError(false)
    const filters = savedOnly // saved shows ignore the other filters
      ? { when: 'all', venues: [], types: ['music', 'art'] }
      : { when, venues: selected, types }
    getEvents(filters, controller.signal)
      .then(setData)
      .catch(e => e.name !== 'AbortError' && setError(true))
    return () => controller.abort()
  }, [when, types, selected, savedOnly, tick])

  const toggleType = t => setTypes(now => now.includes(t) ? now.filter(x => x !== t) : [...now, t])
  const closeSheet = useCallback(() => setSheet(false), [])
  const genres = [...new Set((data?.events || []).map(e => e.genre).filter(Boolean))].sort()
  if (genre && !genres.includes(genre)) genres.unshift(genre)
  const loaded = types.length || savedOnly ? data?.events : []
  const events = loaded?.filter(e => savedOnly ? saved.has(e.id) : !genre || e.genre === genre)
  const reset = () => { setWhen('all'); setTypes(['music', 'art']); setSelected([]); setGenre(''); setSavedOnly(false) }

  return (
    <div className="mx-auto min-h-dvh max-w-xl pb-16">
      <header className="sticky top-0 z-10 space-y-3 border-b border-white/10 bg-[#0c0b10]/95 px-4 pb-3 pt-[max(1rem,env(safe-area-inset-top))] backdrop-blur">
        <h1 className="text-2xl font-black uppercase tracking-tight">
          PDX <span className="text-amber-300">Show Pulse</span>
        </h1>

        <div className="grid grid-cols-3 gap-1 rounded-xl bg-white/5 p-1" role="group" aria-label="When">
          {WHEN.map(([id, label]) => (
            <button key={id} onClick={() => setWhen(id)} aria-pressed={when === id}
              className={`min-h-11 rounded-lg text-sm font-semibold ${when === id ? 'bg-amber-300 text-zinc-950' : 'text-zinc-400'}`}>
              {label}
            </button>
          ))}
        </div>

        <div className="flex gap-2">
          {TYPES.map(([id, label, dot]) => (
            <button key={id} onClick={() => toggleType(id)} aria-pressed={types.includes(id)}
              className={`flex min-h-11 items-center gap-2 rounded-full border px-4 text-sm font-semibold ${types.includes(id) ? 'border-white/30 bg-white/10' : 'border-white/10 text-zinc-500'}`}>
              <span className={`size-2 rounded-full ${types.includes(id) ? dot : 'bg-zinc-600'}`} />
              {label}
            </button>
          ))}
          <button onClick={() => setSheet(true)} aria-haspopup="dialog"
            className={`ml-auto min-h-11 rounded-full border px-4 text-sm font-semibold ${selected.length ? 'border-amber-300 text-amber-300' : 'border-white/10'}`}>
            Venues{selected.length ? ` · ${selected.length}` : ''} ▾
          </button>
        </div>

        <div className="flex gap-2">
          <select value={genre} onChange={e => setGenre(e.target.value)} disabled={savedOnly} aria-label="Genre"
            className={`min-h-11 min-w-0 flex-1 rounded-full border bg-[#0c0b10] px-4 text-sm font-semibold disabled:opacity-40 ${genre ? 'border-amber-300 text-amber-300' : 'border-white/10'}`}>
            <option value="">All genres</option>
            {genres.map(g => <option key={g} value={g}>{g}</option>)}
          </select>
          <button onClick={() => setSavedOnly(v => !v)} aria-pressed={savedOnly}
            className={`min-h-11 rounded-full border px-4 text-sm font-semibold ${savedOnly ? 'border-rose-400 bg-rose-400/15 text-rose-300' : 'border-white/10'}`}>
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
          <p className="mt-4 rounded-lg border border-dashed border-amber-300/50 p-3 text-sm text-amber-200">
            Sample data: entries marked DEMO are made up.
          </p>
        )}
        <EventList events={events} today={data?.today} onReset={reset} saved={saved} onSave={toggleSaved}
          empty={savedOnly ? 'No saved shows yet. Tap ♡ on a show to keep it here.' : undefined} />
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
