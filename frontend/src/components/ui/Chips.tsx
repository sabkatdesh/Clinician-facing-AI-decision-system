import type { KeyboardEvent } from 'react'
import { Check } from 'lucide-react'

/** Arrow keys move between the chips of one row; Space or Enter picks one. */
function move(e: KeyboardEvent<HTMLDivElement>) {
  const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]
  if (!step) return
  const chips = [...e.currentTarget.querySelectorAll('button')]
  const at = chips.indexOf(document.activeElement as HTMLButtonElement)
  if (at < 0) return
  e.preventDefault()
  chips[(at + step + chips.length) % chips.length].focus()
}

/** One choice or none: a second tap clears it. The picked chip has a tick, not only a colour. */
export default function Chips<T extends string>({
  options,
  value,
  onChange,
  tone = () => 'bg-brand-700 border-brand-700 text-white',
  format = (option) => option,
}: {
  options: readonly T[]
  value: T | undefined
  onChange: (value: T | undefined) => void
  tone?: (option: T) => string
  format?: (option: T) => string
}) {
  return (
    <div className="flex flex-wrap gap-1.5" onKeyDown={move}>
      {options.map((option) => {
        const picked = value === option
        return (
          <button
            key={option}
            type="button"
            aria-pressed={picked}
            onClick={() => onChange(picked ? undefined : option)}
            className={`inline-flex min-h-11 min-w-11 items-center justify-center gap-1 rounded-xl border px-3 text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-1 ${
              picked ? `${tone(option)} font-medium` : 'border-slate-200 text-slate-600 hover:border-slate-400'
            }`}
          >
            {picked && <Check aria-hidden className="h-3.5 w-3.5" />}
            {format(option)}
          </button>
        )
      })}
    </div>
  )
}
