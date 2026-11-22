// Bảng dữ liệu dùng chung: tìm kiếm, sắp xếp, phân trang
import { ArrowUpDown, ChevronLeft, ChevronRight, SearchX } from 'lucide-react'
import { useMemo, type ReactNode } from 'react'
import { Button, EmptyState, Skeleton } from '@/components/ui'
import { boDau, so } from '@/lib/format'
import { cn } from '@/lib/utils'

const KICH_THUOC_TRANG = 10

export interface Cot<T> {
  ten: string
  gt: (r: T) => string | number | null
  render: (r: T) => ReactNode
  /** căn phải (cột số) */
  r?: boolean
  /** ẩn trên màn hình hẹp */
  an?: boolean
  /** cột chữ: lần bấm đầu sắp xếp A→Z */
  chu?: boolean
}

export interface TableState {
  trang: number
  cot: number
  giam: boolean
}

export function DataTable<T>({
  rows,
  cols,
  search,
  timTrong,
  rowKey,
  state,
  onState,
  loading,
  emptyTitle,
  emptyDesc,
}: {
  rows?: T[]
  cols: Cot<T>[]
  search: string
  timTrong: (r: T) => string
  rowKey: (r: T) => string
  state: TableState
  onState: (s: TableState) => void
  loading: boolean
  emptyTitle: string
  emptyDesc: string
}) {
  const ds = useMemo(() => {
    if (!rows) return []
    const q = boDau(search.trim())
    const xs = q ? rows.filter((r) => boDau(timTrong(r)).includes(q)) : rows
    const col = cols[state.cot] ?? cols[0]
    const h = state.giam ? -1 : 1
    return [...xs].sort((a, b) => {
      const x = col.gt(a)
      const y = col.gt(b)
      if (x == null && y == null) return 0
      if (x == null) return 1
      if (y == null) return -1
      if (typeof x === 'string') return x.localeCompare(String(y), 'vi') * h
      return ((x as number) - (y as number)) * h
    })
  }, [rows, search, cols, timTrong, state.cot, state.giam])

  if (loading || !rows)
    return (
      <div>
        {Array.from({ length: 8 }, (_, i) => (
          <div key={i} className="flex gap-4 border-b border-line py-3">
            <Skeleton className="h-3.5 w-2/5" />
            <Skeleton className="h-3.5 w-[15%]" />
            <Skeleton className="h-3.5 w-[15%]" />
            <Skeleton className="h-3.5 w-[15%]" />
          </div>
        ))}
      </div>
    )
  if (!rows.length) return <EmptyState title={emptyTitle} description={emptyDesc} />
  if (!ds.length) return <EmptyState icon={SearchX} title="Không tìm thấy kết quả phù hợp" description="Thử từ khóa khác, ví dụ mã hoặc tên." />

  const soTrang = Math.max(1, Math.ceil(ds.length / KICH_THUOC_TRANG))
  const trang = Math.min(Math.max(1, state.trang), soTrang)
  const dau = (trang - 1) * KICH_THUOC_TRANG
  const page = ds.slice(dau, dau + KICH_THUOC_TRANG)
  const sapXep = (i: number) => onState({ trang: 1, cot: i, giam: state.cot === i ? !state.giam : !cols[i].chu })

  return (
    <>
      <div className="-mx-4 overflow-x-auto px-4 sm:-mx-5 sm:px-5">
        <table className="w-full border-collapse text-[13px]">
          <thead>
            <tr>
              {cols.map((c, i) => {
                const on = state.cot === i
                return (
                  <th
                    key={c.ten}
                    aria-sort={on ? (state.giam ? 'descending' : 'ascending') : 'none'}
                    className={cn('border-b border-line px-2.5 py-2 text-xs font-semibold whitespace-nowrap text-muted', c.r ? 'text-right' : 'text-left', c.an && 'max-[900px]:hidden')}
                  >
                    <button onClick={() => sapXep(i)} className={cn('inline-flex cursor-pointer items-center gap-1 hover:text-ink', on && 'text-ink')}>
                      {c.ten}
                      <ArrowUpDown className={cn('size-[13px]', on ? 'opacity-100' : 'opacity-50')} />
                    </button>
                  </th>
                )
              })}
            </tr>
          </thead>
          <tbody>
            {page.map((r) => (
              <tr key={rowKey(r)} className="[&>td]:border-b [&>td]:border-line [&>td]:p-2.5 hover:[&>td]:bg-hover">
                {cols.map((c) => (
                  <td key={c.ten} className={cn(c.r && 'num text-right', c.an && 'max-[900px]:hidden')}>
                    {c.render(r)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-[12.5px] text-ink-2">
        <span>
          Hiển thị {so(dau + 1)}–{so(dau + page.length)} trên {so(ds.length)}
        </span>
        <div className="flex items-center gap-1.5">
          <Button disabled={trang <= 1} onClick={() => onState({ ...state, trang: trang - 1 })}>
            <ChevronLeft className="size-4" />
            Trước
          </Button>
          <span className="num">
            Trang {trang} / {soTrang}
          </span>
          <Button disabled={trang >= soTrang} onClick={() => onState({ ...state, trang: trang + 1 })}>
            Sau
            <ChevronRight className="size-4" />
          </Button>
        </div>
      </div>
    </>
  )
}
