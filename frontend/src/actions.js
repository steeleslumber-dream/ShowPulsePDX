// "Share" for one show.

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
