// Biểu đồ cho các trang Xu hướng & mùa vụ và Laptop chuyên sâu
import { Bar, BarChart, CartesianGrid, Cell, LabelList, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { MAU, type TipProps, type TipRow } from '@/components/charts'
import { useFloatTip } from '@/components/float-tip'
import { EmptyState, Skeleton, Swatch, TooltipBox } from '@/components/ui'
import { THU_NGAN, THU_T2, ngayStr, thangChuaDu, type NgayXH, type XuHuong } from '@/lib/analytics'
import { ngay, ngayNgan, pt, ptDau, so, tien } from '@/lib/format'
import type { XuHuongThang } from '@/lib/types'

const LineSw = ({ color }: { color: string }) => <i className="inline-block w-4" style={{ borderTop: `2px solid ${color}` }} />

// ------------------------------------------------------------ doanh thu theo tháng – mỗi năm một đường
export function MultiYearChart({ xh }: { xh: XuHuong }) {
  const nam = xh.nam.slice(-4).reverse() // mới nhất trước → màu s1
  const thangDo = thangChuaDu(xh)
  const moi = xh.cuoi.y
  const data = Array.from({ length: 12 }, (_, i) => {
    const r: Record<string, number | string | null> = { thang: `T${i + 1}`, i }
    nam.forEach((y) => {
      const v = xh.thang[y]?.[i] ?? null
      r[`r${y}`] = v
      // đường liền không gồm tháng chưa đủ ngày; đoạn nét đứt nối tháng trước với tháng chưa đủ
      r[`y${y}`] = y === moi && i === thangDo ? null : v
      if (y === moi && thangDo >= 0) r.p = i === thangDo || i === thangDo - 1 ? v : null
    })
    return r
  })
  // tháng chưa đủ ngày: các năm trước so cùng khoảng ngày 1–dd để công bằng
  const dd = xh.cuoi.dd
  const cungKy = (y: number, m: number) => xh.ngay.reduce((s, x) => (x.y === y && x.m === m && x.dd <= dd ? s + x.dt : s), 0)
  const Tip = ({ active, payload }: TipProps) => {
    if (!active || !payload?.length) return null
    const r = payload[0].payload
    const doDang = r.i === thangDo
    const rows: TipRow[] = nam.map((y, k) => {
      const v = r[`r${y}`]
      const value = v == null ? '–' : doDang && y !== moi ? `1–${dd}/${r.i + 1}: ${tien(cungKy(y, r.i))} · cả tháng ${tien(v)}` : tien(v)
      return { key: String(y), label: `Năm ${y}`, value, swatch: <LineSw color={MAU[k]} /> }
    })
    const a = r[`r${nam[0]}`]
    let b = nam[1] ? r[`r${nam[1]}`] : null
    if (doDang && nam[1] && a != null) b = cungKy(nam[1], r.i)
    if (a != null && b) rows.push({ key: 'yoy', label: `${nam[0]} so với ${nam[1]}${doDang ? ` (cùng 1–${dd}/${r.i + 1})` : ''}`, value: ptDau((a - b) / b) })
    return <TooltipBox title={`Tháng ${r.i + 1}${r.i === thangDo ? ` (năm ${moi} mới đến ngày ${xh.cuoi.dd})` : ''}`} rows={rows} />
  }
  return (
    <div className="h-[230px] w-full sm:h-[290px]">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 12, right: 12, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis dataKey="thang" tickLine={false} axisLine={{ stroke: 'var(--axis)' }} tickMargin={8} interval={0} />
          <YAxis tickFormatter={(v: number) => (v === 0 ? '0' : tien(v))} tickLine={false} axisLine={false} width={58} />
          <Tooltip content={<Tip />} cursor={{ stroke: 'var(--axis)' }} isAnimationActive={false} />
          {[...nam].reverse().map((y) => {
            const k = nam.indexOf(y)
            return <Line key={y} type="linear" dataKey={`y${y}`} stroke={MAU[k]} strokeWidth={k === 0 ? 2.5 : 2} dot={false} activeDot={{ r: 4, stroke: 'var(--surface)', strokeWidth: 2 }} connectNulls={false} isAnimationActive={false} />
          })}
          {thangDo >= 0 && (
            <Line
              type="linear"
              dataKey="p"
              stroke={MAU[0]}
              strokeWidth={2.5}
              strokeDasharray="4 4"
              isAnimationActive={false}
              activeDot={false}
              dot={(p: { cx?: number; cy?: number; index?: number }) =>
                p.index === thangDo && p.cx != null && p.cy != null ? <circle key="do" cx={p.cx} cy={p.cy} r={4} fill="var(--surface)" stroke={MAU[0]} strokeWidth={2} /> : <g key={`k${p.index}`} />
              }
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function MultiYearLegend({ xh }: { xh: XuHuong }) {
  const nam = xh.nam.slice(-4).reverse()
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1.5 text-[12.5px] text-ink-2">
      {nam.map((y, k) => (
        <span key={y} className="inline-flex items-center gap-1.5">
          <LineSw color={MAU[k]} />
          {y}
        </span>
      ))}
    </div>
  )
}

// ------------------------------------------------------------ doanh thu TB theo thứ (cột đứng)
export interface TbThu {
  thu: number
  n: number
  tb: number
}
export function WeekdayChart({ tbThu, tbNgayThuong }: { tbThu: TbThu[]; tbNgayThuong: number }) {
  if (!tbThu.some((t) => t.tb)) return <EmptyState title="Chưa có dữ liệu" />
  const data = tbThu.map((t) => ({ ...t, ten: THU_NGAN[t.thu] }))
  const Tip = ({ active, payload }: TipProps) => {
    if (!active || !payload?.length) return null
    const t = payload[0].payload as TbThu
    return (
      <TooltipBox
        title={THU_T2[t.thu]}
        rows={[
          { key: 'tb', label: 'Doanh thu TB / ngày', value: tien(t.tb), swatch: <Swatch color={t.thu >= 5 ? 'var(--s1)' : 'var(--h2)'} /> },
          { key: 'ss', label: 'So với TB ngày thường', value: tbNgayThuong ? ptDau(t.tb / tbNgayThuong - 1) : '–' },
          { key: 'n', label: 'Số ngày', value: so(t.n) },
        ]}
      />
    )
  }
  return (
    <div className="h-[240px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 22, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis dataKey="ten" tickLine={false} axisLine={{ stroke: 'var(--axis)' }} />
          <YAxis tickFormatter={(v: number) => (v === 0 ? '0' : tien(v))} tickLine={false} axisLine={false} width={58} />
          <Tooltip content={<Tip />} cursor={{ fill: 'var(--hover)' }} isAnimationActive={false} />
          <Bar dataKey="tb" radius={[4, 4, 0, 0]} maxBarSize={44} isAnimationActive={false}>
            {data.map((t) => (
              <Cell key={t.thu} fill={t.thu >= 5 ? 'var(--s1)' : 'var(--h2)'} />
            ))}
            <LabelList dataKey="tb" position="top" formatter={(v: unknown) => tien(Number(v))} style={{ fill: 'var(--ink)', fontSize: 11.5, fontWeight: 600 }} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

// ------------------------------------------------------------ bản đồ nhiệt: hàng = thứ, cột = tuần trong năm
export function Heatmap({ ngayNam, nam, width }: { ngayNam: NgayXH[]; nam: number; width: number }) {
  const tip = useFloatTip()
  if (!ngayNam.length) return <EmptyState title="Chưa có dữ liệu" />
  const dauNam = Date.UTC(nam, 0, 1)
  const lech = (new Date(dauNam).getUTCDay() + 6) % 7
  const vals = ngayNam.map((x) => x.dt).filter((v) => v > 0).sort((a, b) => a - b)
  const q = [0.2, 0.4, 0.6, 0.8].map((p) => (vals.length ? vals[Math.floor(p * (vals.length - 1))] : 0))
  const buoc = (v: number) => {
    if (!(v > 0)) return 0
    for (let i = 0; i < 4; i++) if (v <= q[i]) return i + 1
    return 5
  }
  const soTuan = Math.ceil((lech + (nam % 4 === 0 ? 366 : 365)) / 7)
  const oTrai = 28
  const gap = 2
  const o = Math.max(9, Math.min(16, Math.floor((width - oTrai) / soTuan) - 2))
  const W = oTrai + soTuan * (o + gap)
  const H = 18 + 7 * (o + gap)
  return (
    <div className="overflow-x-auto">
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Bản đồ nhiệt doanh thu">
        <g fill="var(--muted)" fontSize={11.5}>
          {[0, 2, 4, 6].map((t) => (
            <text key={t} x={0} y={18 + t * (o + gap) + o - 2}>
              {THU_NGAN[t]}
            </text>
          ))}
          {Array.from({ length: 12 }, (_, mo) => {
            const dn = Math.round((Date.UTC(nam, mo, 1) - dauNam) / 864e5)
            return (
              <text key={mo} x={oTrai + Math.floor((dn + lech) / 7) * (o + gap)} y={11}>
                T{mo + 1}
              </text>
            )
          })}
        </g>
        {ngayNam.map((x) => {
          const dn = Math.round((x.ms - dauNam) / 864e5)
          const cot = Math.floor((dn + lech) / 7)
          return (
            <rect
              key={x.ms}
              x={oTrai + cot * (o + gap)}
              y={18 + x.thu * (o + gap)}
              width={o}
              height={o}
              rx={2}
              fill={`var(--h${buoc(x.dt)})`}
              className="hover:stroke-ink hover:[stroke-width:1.5]"
              onPointerMove={(e) =>
                tip.show(
                  e,
                  <TooltipBox
                    title={`${THU_T2[x.thu]}, ${ngayStr(x)}`}
                    rows={[
                      { key: 'r', label: 'Doanh thu', value: tien(x.dt), swatch: <Swatch color={`var(--h${Math.max(1, buoc(x.dt))})`} /> },
                      { key: 'q', label: 'Số lượng', value: so(x.sl) },
                    ]}
                  />,
                )
              }
              onPointerLeave={tip.hide}
            />
          )
        })}
      </svg>
      {tip.el}
    </div>
  )
}

export const HeatLegend = () => (
  <div className="flex items-center gap-1 text-xs text-muted">
    Thấp
    {[1, 2, 3, 4, 5].map((i) => (
      <i key={i} className="inline-block size-3 rounded-[3px]" style={{ background: `var(--h${i})` }} />
    ))}
    Cao
  </div>
)

// ------------------------------------------------------------ cột chồng 100% theo tháng
export function StackedMonthly({ xu, chiSo, loading }: { xu?: XuHuongThang; chiSo: 'doanhThu' | 'soLuong'; loading: boolean }) {
  if (loading) return <Skeleton className="h-[240px]" />
  if (!xu?.nhom.length) return <EmptyState title="Chưa có dữ liệu" />
  const mau = (ten: string, i: number) => (ten === 'Khác' ? 'var(--other)' : MAU[i])
  const data = xu.thang.map((t, j) => {
    const r: Record<string, number | string> = { thang: t }
    xu.nhom.forEach((g, i) => (r[`k${i}`] = Math.max(0, g[chiSo][j])))
    return r
  })
  const Tip = ({ active, payload }: TipProps) => {
    if (!active || !payload?.length) return null
    const r = payload[0].payload
    const T = xu.nhom.reduce((s, _, i) => s + (r[`k${i}`] as number), 0)
    return (
      <TooltipBox
        title={ngay(r.thang)}
        rows={xu.nhom.map((g, i) => ({
          key: g.ten,
          label: g.ten,
          value: `${T ? pt(r[`k${i}`] / T) : '–'} · ${chiSo === 'doanhThu' ? tien(r[`k${i}`]) : so(r[`k${i}`]) + ' sp'}`,
          swatch: <Swatch color={mau(g.ten, i)} />,
        }))}
      />
    )
  }
  return (
    <div className="h-[240px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} stackOffset="expand" margin={{ top: 8, right: 4, bottom: 0, left: 0 }} barCategoryGap="18%">
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis dataKey="thang" tickFormatter={(v: string) => ngayNgan(v, 'thang')} tickLine={false} axisLine={{ stroke: 'var(--axis)' }} minTickGap={16} />
          <YAxis tickFormatter={(v: number) => `${Math.round(v * 100)}%`} tickLine={false} axisLine={false} width={40} ticks={[0, 0.25, 0.5, 0.75, 1]} />
          <Tooltip content={<Tip />} cursor={{ fill: 'var(--hover)' }} isAnimationActive={false} />
          {xu.nhom.map((g, i) => (
            <Bar key={g.ten} dataKey={`k${i}`} stackId="a" fill={mau(g.ten, i)} stroke="var(--surface)" strokeWidth={1} isAnimationActive={false} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

// ------------------------------------------------------------ tổng theo tháng (cột đứng)
export function MonthlyTotal({ xu, chiSo, loading }: { xu?: XuHuongThang; chiSo: 'doanhThu' | 'soLuong'; loading: boolean }) {
  if (loading) return <Skeleton className="h-[240px]" />
  if (!xu?.nhom.length) return <EmptyState title="Chưa có dữ liệu" />
  const fmt = chiSo === 'doanhThu' ? tien : (v: number) => so(v)
  const data = xu.thang.map((t, j) => ({ thang: t, v: xu.nhom.reduce((s, g) => s + g[chiSo][j], 0) }))
  const theoThang = Object.fromEntries(data.map((d) => [d.thang, d.v]))
  const Tip = ({ active, payload }: TipProps) => {
    if (!active || !payload?.length) return null
    const d = payload[0].payload as { thang: string; v: number }
    const [y, m] = d.thang.split('-')
    const truoc = theoThang[`${+y - 1}-${m}`]
    const rows: TipRow[] = [{ key: 'v', label: chiSo === 'doanhThu' ? 'Doanh thu' : 'Số lượng', value: fmt(d.v), swatch: <Swatch color="var(--s1)" /> }]
    if (truoc) rows.push({ key: 't', label: 'Cùng tháng năm trước', value: fmt(truoc) }, { key: 'd', label: 'Thay đổi', value: ptDau((d.v - truoc) / truoc) })
    return <TooltipBox title={ngay(d.thang)} rows={rows} />
  }
  return (
    <div className="h-[240px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 4, bottom: 0, left: 0 }} barCategoryGap="18%">
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis dataKey="thang" tickFormatter={(v: string) => ngayNgan(v, 'thang')} tickLine={false} axisLine={{ stroke: 'var(--axis)' }} minTickGap={16} />
          <YAxis tickFormatter={(v: number) => (v === 0 ? '0' : fmt(v))} tickLine={false} axisLine={false} width={58} />
          <Tooltip content={<Tip />} cursor={{ fill: 'var(--hover)' }} isAnimationActive={false} />
          <Bar dataKey="v" fill="var(--s1)" radius={[3, 3, 0, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function StackedLegend({ xu }: { xu?: XuHuongThang }) {
  if (!xu) return null
  return (
    <div className="mb-2 flex flex-wrap gap-x-4 gap-y-1.5 text-[12.5px] text-ink-2">
      {xu.nhom.map((g, i) => (
        <span key={g.ten} className="inline-flex items-center gap-1.5">
          <Swatch color={g.ten === 'Khác' ? 'var(--other)' : MAU[i]} />
          {g.ten}
        </span>
      ))}
    </div>
  )
}
