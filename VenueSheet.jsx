import { useEffect, useRef } from 'react'

export default function VenueSheet({ venues, selected, onChange, onClose }) {
  const ref = useRef(null)
  // A native modal dialog gives focus trapping and Escape for free.
  useEffect(() => { if (!ref.current.open) ref.current.showModal() }, [])
  const toggle = id => onChange(selected.includes(id) ? selected.filter(v => v !== id) : [...selected, id])

  return (
    <dialog ref={ref} onClose={onClose} onClick={e => e.target === ref.current && onClose()} aria-label="Choose venues"
      className="m-0 mt-auto h-auto max-h-[80dvh] w-full max-w-xl overflow-hidden rounded-t-2xl bg-[#17151e] p-0 text-zinc-100 backdrop:bg-black/70 sm:mx-auto">
      <div className="flex max-h-[80dvh] flex-col">
        <div className="flex items-center justify-between border-b border-white/10 px-4 py-2">
          <h2 className="font-bold">Venues</h2>
          <button onClick={() => onChange([])} className="min-h-11 px-3 text-sm text-amber-300">Show all</button>
        </div>
        <ul className="overflow-y-auto px-2">
          {venues.map(v => (
            <li key={v.id}>
              <label className="flex min-h-12 items-center gap-3 px-2">
                <input type="checkbox" checked={selected.includes(v.id)} onChange={() => toggle(v.id)} className="size-5 accent-amber-300" />
                {v.name}
              </label>
            </li>
          ))}
        </ul>
        <div className="p-3 pb-[max(.75rem,env(safe-area-inset-bottom))]">
          <button onClick={onClose} className="min-h-12 w-full rounded-xl bg-amber-300 font-bold text-zinc-950">
            {selected.length ? `Show ${selected.length} selected` : 'Show all venues'}
          </button>
        </div>
      </div>
    </dialog>
  )
}
