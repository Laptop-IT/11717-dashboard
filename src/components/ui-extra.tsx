// Nút chọn nhỏ trong thẻ + danh sách xếp hạng siêu thị
import { useFloatTip } from '@/components/float-tip'
import { EmptyState, SkeletonRows, TooltipBox } from '@/components/ui'
import type { SieuThi } from '@/lib/analytics'
import { nf, so, tien } from '@/lib/format'
import { cn } from '@/lib/utils'

export function MiniSeg<V extends string>({ value, options, onChange }: { value: V; options: [V, string][]; onChange: (v: V) => void }) {
  return (
    <div className="inline-flex rounded-lg border border-line bg-surface-2 p-0.5">
      {options.map(([v, ten]) => (
        <button
          key={v}
          onClick={() => onChange(v)}
          className={cn('cursor-pointer rounded-md px-2.5 py-[3px] text-[12.5px] font-medium whitespace-nowrap text-ink-2 hover:text-ink', value === v && 'bg-surface text-ink shadow-[0_1px_2px_rgba(0,0,0,.12)]')}
        >
          {ten}
        </button>
      ))}
    </div>
  )
}

const ptDau = (r: number) => `${r > 0 ? '+' : ''}${nf(1).format(r * 100)}%`
const tienDau = (v: number) => `${v > 0 ? '+' : ''}${tien(v)}`

export function RankList({ ds, cach, loading, empty }: { ds?: SieuThi[]; cach: 'dt' | 'chenh'; loading: boolean; empty?: { title: string; desc: string } }) {
  const tip = useFloatTip()
  if (loading || !ds) return <SkeletonRows n={8} />
  if (!ds.length) return <EmptyState title={empty?.title ?? 'Chưa có dữ liệu'} description={empty?.desc ?? 'Không có doanh thu trong kỳ này.'} />
  return (
    <div className="flex flex-col">
      {ds.map((r, i) => (
        <div
          key={r.ma}
          className="-mx-1.5 grid grid-cols-[26px_minmax(0,1fr)_auto] items-center gap-2.5 rounded-md border-b border-line px-1.5 py-[7px] last:border-b-0 hover:bg-hover"
          onPointerMove={(e) =>
            tip.show(
              e,
              <TooltipBox
                title={r.ten}
                rows={[
                  { key: 'l', label: 'Loại shop', value: r.loai },
                  { key: 'k', label: 'Khu vực', value: r.kv || '–' },
                  { key: 'd', label: 'Doanh thu', value: tien(r.dt) },
                  ...(r.truoc != null
                    ? [
                        { key: 't', label: 'Cùng kỳ năm trước', value: tien(r.truoc) },
                        { key: 'p', label: 'Tăng trưởng', value: r.pct != null ? ptDau(r.pct) : '–' },
                      ]
                    : []),
                  { key: 'g', label: 'Lãi gộp', value: tien(r.lg) },
                  { key: 's', label: 'Số lượng', value: so(r.sl) },
                ]}
              />,
            )
          }
          onPointerLeave={tip.hide}
        >
          <span className="num text-right text-xs text-muted">{i + 1}</span>
          <div className="min-w-0">
            <div className="truncate text-[13px] font-medium">{r.ten}</div>
            <div className="truncate text-[11.5px] text-muted">{[r.loai, r.tinh].filter(Boolean).join(' · ')}</div>
          </div>
          <div className="num text-right text-[13px] font-semibold whitespace-nowrap">
            {cach === 'dt' ? (
              <>
                {tien(r.dt)}
                {r.pct != null && <small className={cn('block text-[11.5px]', r.pct >= 0 ? 'text-good' : 'text-bad')}>{ptDau(r.pct)}</small>}
              </>
            ) : (
              <>
                <span className={(r.chenh ?? 0) >= 0 ? 'text-good' : 'text-bad'}>{tienDau(r.chenh ?? 0)}</span>
                <small className={cn('block text-[11.5px]', (r.chenh ?? 0) >= 0 ? 'text-good' : 'text-bad')}>{r.truoc ? ptDau(r.pct ?? 0) : 'mới mở / mới có số'}</small>
              </>
            )}
          </div>
        </div>
      ))}
      {tip.el}
    </div>
  )
}
