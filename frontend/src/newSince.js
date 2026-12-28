// Time of your previous visit. Reloads within 6 hours count as the same visit.
export default function newSince() {
  const now = Date.now()
  let since = now - 3 * 86400_000 // first visit: the last three days
  try {
    const v = JSON.parse(localStorage.getItem('visit'))
    if (v) since = now - v.last > 6 * 3600_000 ? v.last : v.since
    localStorage.setItem('visit', JSON.stringify({ since, last: now }))
  } catch { /* private mode */ }
  return since
}
