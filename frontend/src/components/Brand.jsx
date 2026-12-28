import logo from '../assets/logo.png'

export default function Brand() {
  return (
    <div className="flex items-center justify-center gap-3 px-4 pb-1 pt-[max(1.25rem,env(safe-area-inset-top))]">
      <img src={logo} alt="" className="w-24 shrink-0" />
      <div className="min-w-0">
        <h1 className="whitespace-nowrap font-[Inter,Helvetica,Arial,sans-serif] text-[clamp(1.1rem,6vw,1.6rem)] font-bold leading-tight">PDX SHOW PULSE</h1>
        <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[0.65rem] font-semibold">
          <span className="rounded-md bg-linear-to-r from-pulse-pink to-pulse-cyan p-px">
            <span className="block rounded-[5px] bg-navy px-1.5 py-0.5">
              <span className="bg-linear-to-r from-pulse-pink to-pulse-cyan bg-clip-text text-transparent">LIVE VENUE TRACKER</span>
            </span>
          </span>
          <span className="flex items-center gap-0.5 text-zinc-400">
            <svg viewBox="0 0 24 24" className="size-3" fill="currentColor" aria-hidden="true"><path d="M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6a2.5 2.5 0 0 1 0 5.5z" /></svg>
            PORTLAND, OREGON
          </span>
        </div>
      </div>
    </div>
  )
}
