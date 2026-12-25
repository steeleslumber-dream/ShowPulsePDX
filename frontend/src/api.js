import VENUES from './venues.json'

// Two modes: talk to the FastAPI server, or (GitHub Pages) read a static data file and filter here.
const STATIC = import.meta.env.VITE_STATIC === '1'

async function getJson(url, signal) {
  const r = await fetch(url, { signal, cache: 'no-cache' })
  if (!r.ok) throw new Error(r.status)
  return r.json()
}

const addDays = (iso, n) => new Date(Date.parse(`${iso}T12:00:00Z`) + n * 864e5).toISOString().slice(0, 10)

// Portland date; before 3am still counts as the previous night (same rule as the server).
export const showDay = (now = new Date()) =>
  new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles' }).format(new Date(now - 3 * 36e5))

export function filterEvents(all, { when, venues, types }, today) {
  let start = today
  let end = '9999'
  if (when === 'tonight') end = today
  if (when === 'weekend') {
    const toSunday = (7 - new Date(`${today}T12:00:00Z`).getUTCDay()) % 7
    start = addDays(today, Math.max(0, toSunday - 2))
    end = addDays(today, toSunday)
  }
  return all.filter(e => e.date >= start && e.date <= end &&
    (!venues.length || venues.includes(e.venue_id)) && types.includes(e.event_type))
}

export const getVenues = () => STATIC ? Promise.resolve(VENUES) : getJson('/api/venues')

export async function getEvents(filters, signal) {
  if (!STATIC) {
    const q = new URLSearchParams({ when: filters.when })
    filters.venues.forEach(v => q.append('venue', v))
    filters.types.forEach(t => q.append('type', t))
    return getJson(`/api/events?${q}`, signal)
  }
  const data = await getJson('data/events.json', signal)
  const names = Object.fromEntries(VENUES.map(v => [v.id, v.name]))
  const today = showDay()
  const extras = await getJson('data/artists.json', signal).catch(() => ({}))
  const events = filterEvents(data.events, filters, today)
    .map(e => ({ ...e, ...extras[e.dedup_key], id: e.dedup_key, venue: names[e.venue_id] }))
  return { today, events, updatedAt: data.updated_at }
}
