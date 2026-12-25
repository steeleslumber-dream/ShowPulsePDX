import { useState } from 'react'

// Saved shows live on this phone/browser only.
function load() {
  try { return new Set(JSON.parse(localStorage.getItem('saved')) || []) } catch { return new Set() }
}

export default function useSaved() {
  const [saved, setSaved] = useState(load)
  const toggle = id => setSaved(now => {
    const next = new Set(now)
    next.delete(id) || next.add(id)
    try { localStorage.setItem('saved', JSON.stringify([...next])) } catch { /* private mode */ }
    return next
  })
  return [saved, toggle]
}
