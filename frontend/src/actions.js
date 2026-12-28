// "Add to calendar" and "Share" for one show.

const ZONE = [
  'BEGIN:VTIMEZONE', 'TZID:America/Los_Angeles',
  'BEGIN:DAYLIGHT', 'DTSTART:20070311T020000', 'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU',
  'TZOFFSETFROM:-0800', 'TZOFFSETTO:-0700', 'END:DAYLIGHT',
  'BEGIN:STANDARD', 'DTSTART:20071104T020000', 'RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU',
  'TZOFFSETFROM:-0700', 'TZOFFSETTO:-0800', 'END:STANDARD', 'END:VTIMEZONE',
]

const esc = s => String(s).replace(/[\\;,]/g, '\\$&').replace(/\r?\n/g, '\\n')
const stamp = d => d.toISOString().slice(0, 19).replace(/[-:]/g, '')

// Portland clock times as [start, end], or whole-day dates when the start time is unknown.
function span(e) {
  if (e.time) {
    // Plain clock arithmetic on Portland time; the zone is named separately.
    const start = new Date(`${e.date}T${e.time.slice(0, 5)}:00Z`)
    const end = new Date(start.getTime() + 3 * 3600_000)
    return [stamp(start), stamp(end)]
  }
  const next = new Date(Date.parse(`${e.date}T12:00:00Z`) + 86400_000)
  return [e.date.replaceAll('-', ''), stamp(next).slice(0, 8)]
}

const details = e => [e.price && `Price: ${e.price}`, e.age_limit, e.source_url].filter(Boolean).join('\n')

export function googleHref(e) {
  return `https://calendar.google.com/calendar/render?${new URLSearchParams({
    action: 'TEMPLATE', text: e.title, dates: span(e).join('/'), ctz: 'America/Los_Angeles',
    location: `${e.venue}, Portland, OR`, details: details(e),
  })}`
}

// One .ics file per show is written when the site is built (see scripts/make-ics.mjs).
export function icsName(id) {
  let h = 0xcbf29ce484222325n
  for (const c of new TextEncoder().encode(id)) h = BigInt.asUintN(64, (h ^ BigInt(c)) * 0x100000001b3n)
  return `${h.toString(16)}.ics`
}

export function ics(e) {
  const [start, end] = span(e)
  const when = e.time
    ? [`DTSTART;TZID=America/Los_Angeles:${start}`, `DTEND;TZID=America/Los_Angeles:${end}`]
    : [`DTSTART;VALUE=DATE:${start}`, `DTEND;VALUE=DATE:${end}`]
  const notes = details(e)
  return [
    'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//PDX Show Pulse//EN', ...(e.time ? ZONE : []),
    'BEGIN:VEVENT', `UID:${encodeURIComponent(e.id)}@pdxshowpulse`, `DTSTAMP:${stamp(new Date())}Z`, ...when,
    `SUMMARY:${esc(e.title)}`, `LOCATION:${esc(`${e.venue}, Portland, OR`)}`, `DESCRIPTION:${esc(notes)}`,
    'END:VEVENT', 'END:VCALENDAR', '',
  ].join('\r\n')
}

// A real file link (not a download) lets iPhone and iPad offer to add it to Calendar.
export const appleHref = e => import.meta.env.VITE_STATIC === '1'
  ? `cal/${icsName(e.id)}`
  : `data:text/calendar;charset=utf-8,${encodeURIComponent(ics(e))}`

export async function share(e) {
  const day = new Date(`${e.date}T12:00:00`).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })
  const text = `${e.title} at ${e.venue}, ${day}`
  const url = e.source_url || window.location.href
  try {
    if (navigator.share) {
      await navigator.share({ title: e.title, text, url })
      return 'shared'
    }
    await navigator.clipboard.writeText(`${text} ${url}`)
    return 'copied'
  } catch {
    return null // closed the share sheet, or the browser said no
  }
}
