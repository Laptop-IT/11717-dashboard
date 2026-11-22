// Nút chọn nhỏ trong thẻ + danh sách xếp hạng siêu thị
import { useFloatTip } from '@/components/float-tip'
import { EmptyState, SkeletonRows, TooltipBox } from '@/components/ui'
import type { SieuThi } from '@/lib/analytics'
import { nf, pt, ptDau, so, tien } from '@/lib/format'
import type { MucCoCau } from '@/lib/types'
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


/** Phân khúc giá: tỷ trọng từng khoảng giá (thấp → cao) và thay đổi tỷ trọng so với cùng kỳ (điểm %) */
export function PriceBands({ ds, thuTu, coTruoc, loading }: { ds?: MucCoCau[]; thuTu: string[]; coTruoc: boolean; loading: boolean }) {
  const tip = useFloatTip()
  if (loading || !ds) return <SkeletonRows n={7} />
  const map = Object.fromEntries(ds.map((d) => [d.ten, d]))
  const xs = thuTu.map((t) => map[t]).filter((d): d is MucCoCau => !!d && (d.doanhThu > 0 || (d.kyTruoc ?? 0) > 0))
  if (!xs.length) return <EmptyState title="Chưa có dữ liệu" description="Chưa có số liệu phân khúc giá cho kỳ này (cần cập nhật lại dữ liệu)." />
  const T = xs.reduce((s, d) => s + Math.max(0, d.doanhThu), 0)
  const Tt = xs.reduce((s, d) => s + (d.kyTruoc ?? 0), 0)
  const maxPt = Math.max(...xs.map((d) => (T ? d.doanhThu / T : 0)))
  const hang = 'grid grid-cols-[minmax(70px,1fr)_minmax(60px,1.1fr)_auto_auto] items-center gap-2.5'
  return (
    <div className="flex flex-col">
      <div className={cn(hang, 'border-b border-line px-1.5 py-1.5 text-[11.5px] font-semibold text-muted')}>
        <span>Khoảng giá</span>
        <span>Tỷ trọng</span>
        <span className="text-right">Doanh thu</span>
        <span className="min-w-[58px] text-right">So cùng kỳ</span>
      </div>
      {xs.map((d) => {
        const tl = T ? d.doanhThu / T : 0
        const tlT = coTruoc && Tt ? (d.kyTruoc ?? 0) / Tt : null
        const dd = tlT == null ? null : (tl - tlT) * 100
        return (
          <div
            key={d.ten}
            className={cn(hang, 'rounded-md border-b border-line px-1.5 py-1.5 text-[13px] last:border-b-0 hover:bg-hover')}
            onPointerMove={(e) =>
              tip.show(
                e,
                <TooltipBox
                  title={`Giá ${d.ten}`}
                  rows={[
                    { key: 'r', label: 'Doanh thu', value: tien(d.doanhThu) },
                    { key: 'p', label: 'Tỷ trọng', value: pt(tl) },
                    ...(tlT != null
                      ? [
                          { key: 'pt', label: 'Tỷ trọng cùng kỳ', value: pt(tlT) },
                          { key: 'rt', label: 'Doanh thu cùng kỳ', value: tien(d.kyTruoc ?? 0) },
                          { key: 'g', label: 'Tăng trưởng doanh thu', value: d.kyTruoc ? ptDau((d.doanhThu - d.kyTruoc) / d.kyTruoc) : '–' },
                        ]
                      : []),
                    { key: 'q', label: 'Số lượng', value: so(d.soLuong) },
                    ...(d.soLuong > 0 ? [{ key: 'gb', label: 'Giá bán TB', value: tien(d.doanhThu / d.soLuong) }] : []),
                  ]}
                />,
              )
            }
            onPointerLeave={tip.hide}
          >
            <span className="truncate text-ink-2">{d.ten}</span>
            <span className="num flex items-center gap-1.5 text-xs text-ink-2">
              <i className="block h-2 min-w-[2px] rounded-r-full bg-[linear-gradient(90deg,var(--h3),var(--s1))]" style={{ width: `${maxPt ? (tl / maxPt) * 60 : 0}%` }} />
              {pt(tl)}
            </span>
            <span className="num text-right font-medium whitespace-nowrap">{tien(d.doanhThu)}</span>
            <span className={cn('num min-w-[58px] text-right text-[12.5px] font-semibold', dd == null || Math.abs(dd) < 0.05 ? '' : dd > 0 ? 'text-good' : 'text-bad')}>
              {dd == null ? '–' : `${dd > 0 ? '+' : ''}${nf(1).format(dd)} đ%`}
            </span>
          </div>
        )
      })}
      <div className="mt-2 text-[11.5px] text-muted">"đ%" = điểm %: tỷ trọng kỳ này trừ tỷ trọng cùng kỳ năm trước</div>
      {tip.el}
    </div>
  )
}

/** Thương hiệu trong nhóm: tỷ trọng, doanh thu, tăng trưởng so với cùng kỳ */
export function BrandGrowth({ ds, coTruoc, loading }: { ds?: MucCoCau[]; coTruoc: boolean; loading: boolean }) {
  const tip = useFloatTip()
  if (loading || !ds) return <SkeletonRows />
  const xs = ds.filter((d) => d.doanhThu > 0 || (d.kyTruoc ?? 0) > 0)
  if (!xs.length) return <EmptyState title="Chưa có dữ liệu" description="Không có doanh thu trong kỳ này." />
  const T = xs.reduce((s, d) => s + Math.max(0, d.doanhThu), 0)
  const Tt = xs.reduce((s, d) => s + (d.kyTruoc ?? 0), 0)
  const maxPt = Math.max(...xs.map((d) => (T ? d.doanhThu / T : 0)))
  const hang = 'grid grid-cols-[minmax(70px,1fr)_minmax(60px,1.1fr)_auto_auto] items-center gap-2.5'
  return (
    <div className="flex flex-col">
      <div className={cn(hang, 'border-b border-line px-1.5 py-1.5 text-[11.5px] font-semibold text-muted')}>
        <span>Thương hiệu</span>
        <span>Tỷ trọng</span>
        <span className="text-right">Doanh thu</span>
        <span className="min-w-[58px] text-right">Tăng trưởng</span>
      </div>
      {xs.map((d) => {
        const tl = T ? d.doanhThu / T : 0
        const tg = coTruoc && d.kyTruoc ? (d.doanhThu - d.kyTruoc) / d.kyTruoc : null
        const tlT = Tt && d.kyTruoc != null ? d.kyTruoc / Tt : null
        return (
          <div
            key={d.ten}
            className={cn(hang, '-mx-0 rounded-md border-b border-line px-1.5 py-1.5 text-[13px] last:border-b-0 hover:bg-hover')}
            onPointerMove={(e) =>
              tip.show(
                e,
                <TooltipBox
                  title={d.ten}
                  rows={[
                    { key: 'r', label: 'Doanh thu', value: tien(d.doanhThu) },
                    ...(coTruoc ? [{ key: 't', label: 'Cùng kỳ năm trước', value: tien(d.kyTruoc ?? 0) }] : []),
                    { key: 'p', label: 'Tỷ trọng trong nhóm', value: pt(tl) },
                    ...(coTruoc && tlT != null
                      ? [
                          { key: 'pt', label: 'Tỷ trọng cùng kỳ', value: pt(tlT) },
                          { key: 'd', label: 'Thay đổi tỷ trọng', value: `${tl - tlT >= 0 ? '+' : ''}${nf(1).format((tl - tlT) * 100)} điểm %` },
                        ]
                      : []),
                    { key: 'q', label: 'Số lượng', value: so(d.soLuong) },
                    { key: 'g', label: 'Lãi gộp', value: tien(d.laiGop) },
                  ]}
                />,
              )
            }
            onPointerLeave={tip.hide}
          >
            <span className="truncate text-ink-2" title={d.ten}>
              {d.ten}
            </span>
            <span className="num flex items-center gap-1.5 text-xs text-ink-2">
              <i className="block h-2 min-w-[2px] rounded-r-full bg-[linear-gradient(90deg,var(--h3),var(--s1))]" style={{ width: `${maxPt ? (tl / maxPt) * 60 : 0}%` }} />
              {pt(tl)}
            </span>
            <span className="num text-right font-medium whitespace-nowrap">{tien(d.doanhThu)}</span>
            <span className={cn('num min-w-[58px] text-right text-[12.5px] font-semibold', tg == null ? '' : tg >= 0 ? 'text-good' : 'text-bad')}>
              {tg == null ? (coTruoc && d.doanhThu ? 'mới' : '–') : ptDau(tg)}
            </span>
          </div>
        )
      })}
      {tip.el}
    </div>
  )
}
const tienDau = (v: number) => `${v > 0 ? '+' : ''}${tien(v)}`

/** huyHieu: hiện huy hiệu vàng – bạc – đồng cho 3 vị trí đầu */
export function RankList({ ds, cach, loading, empty, huyHieu }: { ds?: SieuThi[]; cach: 'dt' | 'chenh'; loading: boolean; empty?: { title: string; desc: string }; huyHieu?: boolean }) {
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
          <span
            className={cn(
              'num text-right text-xs text-muted',
              i < 3 && huyHieu && 'grid size-[22px] place-items-center justify-self-end rounded-full font-bold text-white',
              i < 3 && huyHieu && ['bg-[linear-gradient(135deg,#f6c04a,#d99a0b)]', 'bg-[linear-gradient(135deg,#b9bec7,#8b93a0)]', 'bg-[linear-gradient(135deg,#e2a06b,#b8692f)]'][i],
            )}
          >
            {i + 1}
          </span>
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
