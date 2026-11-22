import { ArrowDownRight, ArrowUpRight, Banknote, CreditCard, Globe, Receipt, ShoppingCart, Wallet, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { Card, Skeleton } from '@/components/ui'
import { nf, pt, ptDau, so, tien, tienDu } from '@/lib/format'
import type { KyBaoCao } from '@/lib/types'
import { cn } from '@/lib/utils'

export function Delta({ cur, prev, laTyLe }: { cur: number | null | undefined; prev: number | null | undefined; laTyLe?: boolean }) {
  if (prev == null || cur == null) return <span>Chưa có dữ liệu cùng kỳ</span>
  let v: number
  let txt: string
  if (laTyLe) {
    v = (cur - prev) * 100
    txt = `${v > 0 ? '+' : ''}${nf(1).format(v)} điểm %`
  } else {
    if (!prev) return <span>Cùng kỳ năm trước: 0</span>
    v = ((cur - prev) / Math.abs(prev)) * 100
    txt = ptDau(v / 100)
  }
  const flat = Math.abs(v) < 0.05
  const Icon = v > 0 ? ArrowUpRight : ArrowDownRight
  return (
    <>
      <span
        className={cn(
          'inline-flex items-center gap-0.5 rounded-full py-px pr-[7px] pl-[5px] text-[11.5px] font-semibold whitespace-nowrap',
          flat ? 'bg-surface-2 text-ink-2' : v > 0 ? 'bg-good/12 text-good' : 'bg-bad/12 text-bad',
        )}
      >
        {!flat && <Icon className="size-[13px]" />}
        {txt}
      </span>
      <span>so với cùng kỳ</span>
    </>
  )
}

export interface TheKpi {
  ten: string
  icon: LucideIcon
  val: string
  title?: string
  sub?: ReactNode
  delta?: ReactNode
}

/** màu ô biểu tượng theo thứ tự thẻ */
export const MAU_CHIP = ['var(--s1)', 'var(--s3)', 'var(--s2)', '#7a5cf0', 'var(--s4)', '#e0457b']
export function KpiIcon({ icon: Icon, i }: { icon: LucideIcon; i: number }) {
  return (
    <span className="kpi-ic shrink-0" style={{ ['--chip' as string]: MAU_CHIP[i % MAU_CHIP.length] }}>
      <Icon />
    </span>
  )
}

/** Lưới thẻ KPI dùng chung cho mọi trang */
export function KpiGrid({ items, loading, n, cols = 6 }: { items: TheKpi[]; loading: boolean; n?: number; cols?: 4 | 6 }) {
  const grid = cols === 6 ? 'grid-cols-2 md:grid-cols-3 xl:grid-cols-6' : 'grid-cols-2 lg:grid-cols-4'
  if (loading)
    return (
      <div className={cn('grid gap-3', grid)}>
        {Array.from({ length: n ?? cols }, (_, i) => (
          <Card key={i} className="p-4 sm:p-4">
            <Skeleton className="h-3.5 w-3/5" />
            <Skeleton className="mt-3 h-[26px] w-4/5" />
            <Skeleton className="mt-2.5 h-3 w-[70%]" />
          </Card>
        ))}
      </div>
    )
  return (
    <div className={cn('grid gap-3', grid)}>
      {items.map((d, i) => (
        <Card key={d.ten} className="p-4 sm:p-4" title={d.title}>
          <div className="flex items-center justify-between gap-2 text-[13px] font-medium text-ink-2">
            <span>{d.ten}</span>
            <KpiIcon icon={d.icon} i={i} />
          </div>
          <div className="mt-2 truncate text-xl leading-tight font-semibold tracking-tight sm:text-2xl">{d.val}</div>
          {d.sub && <div className="mt-1.5 flex flex-wrap items-center gap-1 text-xs text-muted">{d.sub}</div>}
          {d.delta && <div className="mt-1.5 flex flex-wrap items-center gap-1 text-xs text-muted">{d.delta}</div>}
        </Card>
      ))}
    </div>
  )
}

/** tongChung: tổng doanh thu chung (khi đang lọc một nhóm hàng) để hiện tỷ trọng */
export function KpiCards({ ky, loading, tongChung }: { ky?: KyBaoCao; loading: boolean; tongChung?: number }) {
  if (loading || !ky) return <KpiGrid items={[]} loading />
  const a = ky.kpi
  const b = ky.kpiKyTruoc
  return (
    <KpiGrid
      loading={false}
      items={[
        { ten: 'Doanh thu', icon: Banknote, val: tien(a.doanhThu), title: tienDu(a.doanhThu), sub: tongChung ? `${pt(a.doanhThu / tongChung)} tổng doanh thu` : undefined, delta: <Delta cur={a.doanhThu} prev={b?.doanhThu} /> },
        { ten: 'Lãi gộp', icon: Wallet, val: tien(a.laiGop), title: tienDu(a.laiGop), sub: `Tỷ lệ lãi gộp ${pt(a.tyLeLaiGop)}`, delta: <Delta cur={a.laiGop} prev={b?.laiGop} /> },
        { ten: 'Số lượng bán', icon: ShoppingCart, val: so(a.soLuong), title: `${so(a.soLuong)} sản phẩm (đã trừ hàng trả)`, delta: <Delta cur={a.soLuong} prev={b?.soLuong} /> },
        { ten: 'Số đơn hàng', icon: Receipt, val: so(a.soDon), title: `${so(a.soDon)} đơn`, delta: <Delta cur={a.soDon} prev={b?.soDon} /> },
        { ten: 'Tỷ lệ trả góp', icon: CreditCard, val: pt(a.tyLeTraGop), title: 'Doanh thu bán trả góp / tổng doanh thu', delta: <Delta cur={a.tyLeTraGop} prev={b?.tyLeTraGop} laTyLe /> },
        { ten: 'Tỷ lệ online', icon: Globe, val: pt(a.tyLeOnline), title: 'Doanh thu kênh online / tổng doanh thu', delta: <Delta cur={a.tyLeOnline} prev={b?.tyLeOnline} laTyLe /> },
      ]}
    />
  )
}
