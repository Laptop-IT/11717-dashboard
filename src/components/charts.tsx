import { useId, useState, type ReactNode } from 'react'
import { Area, Bar, BarChart, CartesianGrid, Cell, ComposedChart, LabelList, Line, ReferenceDot, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { EmptyState, LineSwatch, Skeleton, SkeletonRows, Swatch, TooltipBox } from '@/components/ui'
import { ngayDai, ngayNgan, pt, ptDau, so, tien } from '@/lib/format'
import type { KyBaoCao, MucCoCau } from '@/lib/types'

export const MAU = ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--s4)']

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type TipProps = { active?: boolean; payload?: any[] }
export type TipRow = { key: string; label: ReactNode; value: ReactNode; swatch?: ReactNode }

// ------------------------------------------------------------ doanh thu theo thời gian
export function RevenueChart({ ky, loading }: { ky?: KyBaoCao; loading: boolean }) {
  if (loading || !ky) return <Skeleton className="h-[290px]" />
  const c = ky.chuoi
  if (!c.length || !c.some((d) => d.doanhThu)) return <EmptyState title="Chưa có doanh thu trong kỳ này" description="Hãy chọn khoảng thời gian khác." />
  const coTruoc = c.some((d) => d.kyTruoc != null)

  const Tip = ({ active, payload }: TipProps) => {
    if (!active || !payload?.length) return null
    const d = payload[0].payload as KyBaoCao['chuoi'][number]
    const rows: TipRow[] = [{ key: 'c', label: 'Kỳ này', value: tien(d.doanhThu), swatch: <LineSwatch /> }]
    if (d.kyTruoc != null) {
      rows.push({ key: 'p', label: 'Cùng kỳ năm trước', value: tien(d.kyTruoc), swatch: <LineSwatch dashed /> })
      if (d.kyTruoc) {
        const p = ((d.doanhThu - d.kyTruoc) / Math.abs(d.kyTruoc)) * 100
        rows.push({ key: 'd', label: 'Chênh lệch', value: ptDau(p / 100) })
      }
    }
    return <TooltipBox title={ngayDai(d.ngay, ky.donVi)} rows={rows} />
  }

  // điểm cao nhất / thấp nhất (tháng cuối chưa đủ ngày không tính là thấp nhất)
  const [y, mo, dd] = ky.denNgay.split('-').map(Number)
  const conThieu = ky.donVi === 'thang' && dd < new Date(Date.UTC(y, mo, 0)).getUTCDate()
  let iMax = 0
  let iMin = 0
  c.forEach((d, i) => {
    if (d.doanhThu > c[iMax].doanhThu) iMax = i
    if (i < (conThieu ? c.length - 1 : c.length) && d.doanhThu < c[iMin].doanhThu) iMin = i
  })
  const nhanDiem = (i: number) => `${ngayNgan(c[i].ngay, ky.donVi)}: ${tien(c[i].doanhThu)}`
  const neo = (i: number) => (i > c.length * 0.8 ? 'end' : i < c.length * 0.15 ? 'start' : 'middle')

  return (
    <div className="h-[230px] w-full sm:h-[290px]">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={c} margin={{ top: 22, right: 12, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="gd-dt" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="var(--s1)" stopOpacity={0.32} />
              <stop offset="1" stopColor="var(--s1)" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis dataKey="ngay" tickFormatter={(v: string) => ngayNgan(v, ky.donVi)} tickLine={false} axisLine={{ stroke: 'var(--axis)' }} minTickGap={24} tickMargin={8} />
          <YAxis tickFormatter={(v: number) => (v === 0 ? '0' : tien(v))} tickLine={false} axisLine={false} width={58} />
          <Tooltip content={<Tip />} cursor={{ stroke: 'var(--axis)' }} isAnimationActive={false} />
          <Area type="linear" dataKey="doanhThu" stroke="none" fill="url(#gd-dt)" fillOpacity={1} isAnimationActive animationDuration={800} activeDot={false} />
          {coTruoc && <Line type="linear" dataKey="kyTruoc" stroke="var(--prev)" strokeWidth={2} strokeDasharray="5 4" dot={false} activeDot={{ r: 4, fill: 'var(--prev)', stroke: 'var(--surface)', strokeWidth: 2 }} isAnimationActive={false} />}
          <Line type="linear" dataKey="doanhThu" stroke="var(--s1)" strokeWidth={2} dot={c.length === 1} activeDot={{ r: 4.5, fill: 'var(--s1)', stroke: 'var(--surface)', strokeWidth: 2 }} isAnimationActive animationDuration={900} />
          {c.length >= 3 && (
            <ReferenceDot
              x={c[iMax].ngay}
              y={c[iMax].doanhThu}
              r={5}
              fill="var(--surface)"
              stroke="var(--s1)"
              strokeWidth={2.5}
              label={{ value: `▲ Cao nhất ${nhanDiem(iMax)}`, position: 'top', offset: 10, fill: 'var(--ink)', fontSize: 11.5, fontWeight: 650, textAnchor: neo(iMax) }}
            />
          )}
          {c.length >= 3 && iMin !== iMax && (
            <ReferenceDot
              x={c[iMin].ngay}
              y={c[iMin].doanhThu}
              r={4}
              fill="var(--surface)"
              stroke="var(--muted)"
              strokeWidth={2}
              label={{ value: `▼ Thấp nhất ${nhanDiem(iMin)}`, position: 'bottom', offset: 10, fill: 'var(--ink-2)', fontSize: 11.5, fontWeight: 550, textAnchor: neo(iMin) }}
            />
          )}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}

export function RevenueLegend({ ky, loading }: { ky?: KyBaoCao; loading: boolean }) {
  if (loading || !ky) return null
  const coTruoc = ky.chuoi.some((d) => d.kyTruoc != null)
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1.5 text-[12.5px] text-ink-2">
      <span className="inline-flex items-center gap-1.5">
        <LineSwatch />
        Kỳ này
      </span>
      {coTruoc && (
        <span className="inline-flex items-center gap-1.5">
          <LineSwatch dashed />
          Cùng kỳ năm trước
        </span>
      )}
    </div>
  )
}

// ------------------------------------------------------------ thanh ngang xếp hạng (dùng chung)
interface BarListProps<T extends { ten: string }> {
  ds?: T[]
  loading: boolean
  limit?: number
  /** giá trị độ dài thanh (mặc định: doanh thu) */
  gt?: (d: T) => number
  fmt?: (v: number) => string
  /** dòng tooltip; mặc định hiển thị doanh thu, tỷ trọng, số lượng, lãi gộp */
  tip?: (d: T, tong: number) => TipRow[]
  /** giữ nguyên thứ tự (không sắp xếp theo giá trị) */
  keepOrder?: boolean
  /** danh sách con (vd. thương hiệu của nhóm hàng): bấm vào dòng để xổ ra / thu lại */
  con?: (d: T) => MucCoCau[] | undefined
  /** hiện tỷ trọng cạnh giá trị (dòng chính: % tổng; dòng con: % trên tổng các dòng con) */
  showPct?: boolean
  /** dòng gợi ý dưới biểu đồ khi có danh sách con */
  hint?: string
}

type MucCon = MucCoCau & { soST?: number }
type DongBar<T> = { key: string; ten: string; v: number; raw: T | MucCon; cap: 0 | 1; coCon: boolean; cha?: T; tongCon?: number; nhan?: string }

export function BarList<T extends { ten: string }>({ ds, loading, limit = 10, gt, fmt = tien, tip, keepOrder, con, showPct, hint }: BarListProps<T>) {
  const [mo, setMo] = useState<Record<string, boolean>>({})
  const gid = useId().replace(/:/g, '') // id riêng cho màu chuyển của từng biểu đồ
  if (loading || !ds) return <SkeletonRows />
  const lay = gt ?? ((d: T) => (d as unknown as MucCoCau).doanhThu)
  const tong = ds.reduce((s, d) => s + Math.max(0, lay(d)), 0)
  let xs = ds.filter((d) => lay(d) > 0)
  if (!keepOrder) xs = [...xs].sort((a, b) => lay(b) - lay(a))
  xs = xs.slice(0, limit)
  if (!xs.length) return <EmptyState title="Chưa có dữ liệu" description="Không có doanh thu trong kỳ này." />
  const rows: DongBar<T>[] = []
  xs.forEach((d) => {
    const ds2 = (con?.(d) ?? []).filter((c) => c.doanhThu > 0)
    const tongCon = ds2.reduce((s, c) => s + c.doanhThu, 0)
    rows.push({ key: d.ten, ten: d.ten, v: lay(d), raw: d, cap: 0, coCon: ds2.length > 0 })
    if (ds2.length && mo[d.ten]) ds2.forEach((c) => rows.push({ key: `${d.ten}›${c.ten}`, ten: c.ten, v: c.doanhThu, raw: c, cap: 1, coCon: false, cha: d, tongCon }))
  })
  rows.forEach((r) => {
    const mau = r.cap ? (r.tongCon ?? 0) : tong
    r.nhan = fmt(r.v) + (showPct && mau ? ` · ${pt(r.v / mau)}` : '')
  })
  const bat = (r?: DongBar<T>) => r?.coCon && setMo((m) => ({ ...m, [r.ten]: !m[r.ten] }))

  const macDinh = (d: T): TipRow[] => {
    const m = d as unknown as MucCoCau
    return [
      { key: 'r', label: 'Doanh thu', value: tien(m.doanhThu), swatch: <Swatch color="var(--s1)" /> },
      { key: 't', label: 'Tỷ trọng', value: pt(tong ? m.doanhThu / tong : null) },
      { key: 'q', label: 'Số lượng', value: so(m.soLuong) },
      { key: 'p', label: 'Lãi gộp', value: tien(m.laiGop) },
    ]
  }
  const Tip = ({ active, payload }: TipProps) => {
    if (!active || !payload?.length) return null
    const r = payload[0].payload as DongBar<T>
    if (r.cap === 1 && r.cha) {
      const c = r.raw as MucCon
      const ds4: TipRow[] = [
        { key: 'r', label: 'Doanh thu', value: tien(c.doanhThu), swatch: <Swatch color="var(--h2)" /> },
        { key: 't', label: `Tỷ trọng trong ${r.cha.ten}`, value: pt(r.tongCon ? c.doanhThu / r.tongCon : null) },
        { key: 'q', label: 'Số lượng', value: so(c.soLuong) },
        { key: 'p', label: 'Lãi gộp', value: tien(c.laiGop) },
      ]
      if (c.soST) ds4.push({ key: 's', label: 'Số siêu thị', value: so(c.soST) })
      return <TooltipBox title={`${r.cha.ten} › ${r.ten}`} rows={ds4} />
    }
    const ds3 = tip ? tip(r.raw as T, tong) : macDinh(r.raw as T)
    if (r.coCon) ds3.push({ key: 'mo', label: mo[r.ten] ? 'Bấm để thu lại' : 'Bấm để xem chi tiết', value: '' })
    return <TooltipBox title={r.ten} rows={ds3} />
  }
  return (
    <div>
      <div style={{ height: rows.length * 32 + 8 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={rows}
            layout="vertical"
            margin={{ top: 4, right: showPct ? 104 : 64, bottom: 4, left: 0 }}
            barCategoryGap={11}
            onClick={(s: { activeTooltipIndex?: number | string | null }) => s?.activeTooltipIndex != null && bat(rows[Number(s.activeTooltipIndex)])}
            style={{ cursor: con ? 'pointer' : undefined }}
          >
            <defs>
              <linearGradient id={`${gid}-cha`} x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stopColor="var(--h3)" />
                <stop offset="1" stopColor="var(--s1)" />
              </linearGradient>
              <linearGradient id={`${gid}-con`} x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stopColor="var(--h1)" />
                <stop offset="1" stopColor="var(--h2)" />
              </linearGradient>
            </defs>
            <XAxis type="number" hide domain={[0, 'dataMax']} />
            <YAxis
              type="category"
              dataKey="key"
              width={130}
              tickLine={false}
              axisLine={false}
              tick={({ y, index }: { y?: number | string; index?: number }) => {
                const r = rows[index ?? 0]
                if (!r) return <g />
                const ten = r.ten.length > (r.cap ? 16 : 17) ? r.ten.slice(0, r.cap ? 15 : 16) + '…' : r.ten
                return (
                  <g onClick={() => bat(r)} style={{ cursor: r.coCon ? 'pointer' : undefined }}>
                    <title>{r.ten}</title>
                    <text x={r.cap ? 20 : 2} y={y} dy={4} textAnchor="start" fill={r.cap ? 'var(--ink-2)' : r.coCon ? 'var(--ink)' : 'var(--ink-2)'} fontSize={r.cap ? 12.5 : 13} fontWeight={r.coCon ? 550 : 400}>
                      {r.coCon ? (mo[r.ten] ? '▾ ' : '▸ ') : ''}
                      {ten}
                    </text>
                  </g>
                )
              }}
            />
            <Tooltip content={<Tip />} cursor={{ fill: 'var(--hover)' }} isAnimationActive={false} />
            <Bar dataKey="v" radius={[0, 99, 99, 0]} barSize={10} isAnimationActive animationDuration={600} minPointSize={2}>
              {rows.map((r) => (
                <Cell key={r.key} fill={`url(#${gid}-${r.cap ? 'con' : 'cha'})`} />
              ))}
              <LabelList dataKey="nhan" position="right" style={{ fill: 'var(--ink)', fontSize: 12.5, fontWeight: 550 }} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      {con && <div className="mt-2 text-[11.5px] text-muted">{hint ?? 'Bấm vào tên nhóm để xem thương hiệu'}</div>}
    </div>
  )
}

// ------------------------------------------------------------ thanh tỷ trọng 100%
type MucGop = MucCoCau & { khac?: boolean }
function gopTop(ds: MucCoCau[], n: number): MucGop[] {
  const xs = ds.filter((d) => d.doanhThu > 0)
  const chinh: MucGop[] = xs.filter((d) => d.ten !== 'Khác').slice(0, n)
  const con = xs.filter((d) => !chinh.includes(d))
  if (con.length)
    chinh.push({ ten: 'Khác', doanhThu: con.reduce((s, d) => s + d.doanhThu, 0), soLuong: con.reduce((s, d) => s + d.soLuong, 0), laiGop: con.reduce((s, d) => s + d.laiGop, 0), khac: true })
  return chinh
}

function ShareBar({ ten, ds }: { ten: string; ds: MucCoCau[] }) {
  const xs = gopTop(ds, 4)
  const tong = xs.reduce((s, d) => s + d.doanhThu, 0)
  if (!tong) return null
  const mau = (d: MucGop, i: number) => (d.khac ? 'var(--other)' : MAU[i])
  const row = Object.fromEntries(xs.map((d, i) => [`k${i}`, d.doanhThu]))

  const Tip = ({ active, payload }: TipProps) => {
    if (!active || !payload?.length) return null
    const i = Number(String(payload[0].dataKey).slice(1))
    const d = xs[i]
    const rows: TipRow[] = [
      { key: 't', label: 'Tỷ trọng', value: pt(d.doanhThu / tong), swatch: <Swatch color={mau(d, i)} /> },
      { key: 'r', label: 'Doanh thu', value: tien(d.doanhThu) },
      { key: 'q', label: 'Số lượng', value: so(d.soLuong) },
    ]
    if (d.soLuong > 0) rows.push({ key: 'g', label: 'Giá bán TB', value: tien(d.doanhThu / d.soLuong) })
    return <TooltipBox title={`${ten}: ${d.ten}`} rows={rows} />
  }
  return (
    <div className="mb-4 last:mb-0">
      <div className="mb-1.5 text-[12.5px] font-semibold text-ink-2">{ten}</div>
      <div className="h-[14px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={[row]} layout="vertical" margin={{ top: 0, right: 0, bottom: 0, left: 0 }} barCategoryGap={0}>
            <XAxis type="number" hide domain={[0, tong]} />
            <YAxis type="category" hide />
            <Tooltip content={<Tip />} cursor={false} shared={false} isAnimationActive={false} allowEscapeViewBox={{ x: true, y: true }} />
            {xs.map((d, i) => (
              <Bar key={i} dataKey={`k${i}`} stackId="a" fill={mau(d, i)} stroke="var(--surface)" strokeWidth={2} radius={3} isAnimationActive={false} />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-2 flex flex-wrap gap-x-3.5 gap-y-1 text-xs text-ink-2">
        {xs.map((d, i) => (
          <span key={d.ten} className="inline-flex items-center gap-1.5">
            <Swatch color={mau(d, i)} />
            {d.ten} <b className="num font-semibold text-ink">{pt(d.doanhThu / tong)}</b>
          </span>
        ))}
      </div>
    </div>
  )
}

export function ShareBars({ nhom, loading }: { nhom: { ten: string; ds?: MucCoCau[] }[]; loading: boolean }) {
  if (loading || nhom.some((g) => !g.ds))
    return (
      <div>
        {nhom.map((g) => (
          <div key={g.ten} className="mb-4">
            <Skeleton className="h-3 w-[30%]" />
            <Skeleton className="mt-2 h-3.5" />
          </div>
        ))}
      </div>
    )
  const co = nhom.some((g) => g.ds!.some((d) => d.doanhThu > 0))
  if (!co) return <EmptyState title="Chưa có dữ liệu" description="Không có doanh thu trong kỳ này." />
  return (
    <div>
      {nhom.map((g) => (
        <ShareBar key={g.ten} ten={g.ten} ds={g.ds!} />
      ))}
    </div>
  )
}
