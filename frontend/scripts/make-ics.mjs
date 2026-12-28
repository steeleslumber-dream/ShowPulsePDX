// Writes one calendar file per show into the built static site.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { ics, icsName } from '../src/actions.js'

const out = process.env.OUT_DIR || 'dist'
const source = `${out}/data/events.json`
if (existsSync(source)) {
  const names = Object.fromEntries(JSON.parse(readFileSync('src/venues.json')).map(v => [v.id, v.name]))
  const { events } = JSON.parse(readFileSync(source))
  mkdirSync(`${out}/cal`, { recursive: true })
  for (const e of events) {
    writeFileSync(`${out}/cal/${icsName(e.dedup_key)}`, ics({ ...e, id: e.dedup_key, venue: names[e.venue_id] }))
  }
  console.log(`calendar files: ${events.length}`)
}
