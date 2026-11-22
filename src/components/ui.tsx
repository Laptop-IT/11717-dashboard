// Các thành phần giao diện cơ bản theo phong cách shadcn/ui
import type { ComponentProps, ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import { Inbox } from 'lucide-react'
import { cn } from '@/lib/utils'

export function Card({ className, ...p }: ComponentProps<'div'>) {
  return <div className={cn('min-w-0 rounded-xl border border-line bg-surface p-4 shadow-[0_1px_2px_rgba(11,11,11,.04)] sm:px-5 sm:py-[18px] dark:shadow-none', className)} {...p} />
}

export function CardHeader({ title, description, children, className }: { title: ReactNode; description?: ReactNode; children?: ReactNode; className?: string }) {
  return (
    <div className={cn('mb-3.5 flex items-start justify-between gap-3', className)}>
      <div>
        <h2 className="text-[15px] font-semibold">{title}</h2>
        {description && <p className="mt-0.5 text-[12.5px] text-muted">{description}</p>}
      </div>
      {children}
    </div>
  )
}

export function Button({ className, ...p }: ComponentProps<'button'>) {
  return (
    <button
      className={cn(
        'inline-flex h-8 items-center gap-1 rounded-lg border border-line bg-surface px-2.5 text-ink-2 enabled:cursor-pointer enabled:hover:bg-hover enabled:hover:text-ink disabled:opacity-45',
        className,
      )}
      {...p}
    />
  )
}

export function IconButton({ className, ...p }: ComponentProps<'button'>) {
  return <button className={cn('grid size-9 shrink-0 cursor-pointer place-items-center rounded-lg border border-line bg-surface text-ink-2 hover:bg-hover hover:text-ink', className)} {...p} />
}

export function SearchInput({ className, icon: Icon, ...p }: ComponentProps<'input'> & { icon: LucideIcon }) {
  return (
    <label className={cn('relative block', className)}>
      <Icon className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted" />
      <input
        type="search"
        autoComplete="off"
        className="h-9 w-full rounded-lg border border-line bg-surface pr-3 pl-[34px] outline-none placeholder:text-muted focus:border-accent focus:ring-3 focus:ring-accent/20"
        {...p}
      />
    </label>
  )
}

export function Skeleton({ className, style }: { className?: string; style?: React.CSSProperties }) {
  return <div className={cn('skeleton', className)} style={style} />
}

export function EmptyState({ title, description, icon: Icon = Inbox }: { title: string; description?: string; icon?: LucideIcon }) {
  return (
    <div className="flex flex-col items-center justify-center gap-1.5 px-4 py-9 text-center text-muted">
      <div className="mb-1.5 grid size-11 place-items-center rounded-xl bg-surface-2 text-ink-2">
        <Icon className="size-[18px]" />
      </div>
      <b className="text-sm font-semibold text-ink">{title}</b>
      {description && <span className="max-w-[360px] text-[13px]">{description}</span>}
    </div>
  )
}

export function SkeletonRows({ n = 6 }: { n?: number }) {
  return (
    <div>
      {Array.from({ length: n }, (_, i) => (
        <div key={i} className="my-2.5 flex items-center gap-2.5">
          <Skeleton className="h-3 w-[30%]" />
          <Skeleton className="h-2.5" style={{ width: `${70 - i * 7}%` }} />
        </div>
      ))}
    </div>
  )
}

/** Hộp tooltip dùng chung cho các biểu đồ */
export function TooltipBox({ title, rows }: { title: ReactNode; rows: { key: string; label: ReactNode; value: ReactNode; swatch?: ReactNode }[] }) {
  return (
    <div className="min-w-[150px] rounded-lg border border-line bg-surface px-2.5 py-2 text-[12.5px] text-ink shadow-[0_6px_24px_rgba(0,0,0,.14)]">
      <div className="mb-1 font-semibold">{title}</div>
      {rows.map((r) => (
        <div key={r.key} className="flex items-center justify-between gap-2 text-ink-2">
          <span className="inline-flex items-center gap-1.5">
            {r.swatch}
            {r.label}
          </span>
          <b className="num font-semibold text-ink">{r.value}</b>
        </div>
      ))}
    </div>
  )
}

export const Swatch = ({ color }: { color: string }) => <i className="inline-block size-2.5 shrink-0 rounded-[3px]" style={{ background: color }} />
export const LineSwatch = ({ dashed }: { dashed?: boolean }) => (
  <i className="inline-block w-4" style={{ borderTop: dashed ? '2px dashed var(--prev)' : '2px solid var(--s1)' }} />
)
