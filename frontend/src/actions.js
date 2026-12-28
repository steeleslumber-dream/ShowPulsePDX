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

export function ics(e) {
  let when
  if (e.time) {
    // Plain clock arithmetic on Portland time; the zone is named separately.
    const start = new Date(`${e.date}T${e.time.slice(0, 5)}:00Z`)
    const end = new Date(start.getTime() + 3 * 3600_000)
    when = [`DTSTART;TZID=America/Los_Angeles:${stamp(start)}`, `DTEND;TZID=America/Los_Angeles:${stamp(end)}`]
  } else {
    when = [`DTSTART;VALUE=DATE:${e.date.replaceAll('-', '')}`] // start time unknown: all-day
  }
  const notes = [e.price && `Price: ${e.price}`, e.age_limit, e.source_url].filter(Boolean).join('\n')
  return [
    'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//PDX Show Pulse//EN', ...(e.time ? ZONE : []),
    'BEGIN:VEVENT', `UID:${encodeURIComponent(e.id)}@pdxshowpulse`, `DTSTAMP:${stamp(new Date())}Z`, ...when,
    `SUMMARY:${esc(e.title)}`, `LOCATION:${esc(`${e.venue}, Portland, OR`)}`, `DESCRIPTION:${esc(notes)}`,
    'END:VEVENT', 'END:VCALENDAR', '',
  ].join('\r\n')
}

export const icsHref = e => `data:text/calendar;charset=utf-8,${encodeURIComponent(ics(e))}`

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
