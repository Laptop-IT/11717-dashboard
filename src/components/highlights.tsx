// Thẻ KPI nổi bật (biểu đồ nhỏ, mục tiêu, số chạy lên) và ô "Điểm nhấn" tự động
import { ArrowDownRight, ArrowUpRight, Banknote, CreditCard, Info, Receipt, ShoppingCart, Sparkles, Wallet, type LucideIcon } from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Area, AreaChart, ResponsiveContainer, YAxis } from 'recharts'
import { Delta, KpiIcon } from '@/components/kpi-cards'
import { Card, Skeleton } from '@/components/ui'
import type { KyDaLoc } from '@/lib/analytics'
import { nf, ngayNgan, pt, ptDau, so, tien, tienDu } from '@/lib/format'
import type { ChiSoThang, DuLieu, KyBaoCao } from '@/lib/types'
import { cn } from '@/lib/utils'

const tg = (x: number, y: number | null | undefined) => (y ? (x - y) / Math.abs(y) : null)

/** số chạy lên khi giá trị thay đổi (tắt nếu người dùng chọn giảm chuyển động) */
function useDem(dich: number, dai = 650) {
  const [v, setV] = useState(dich)
  const truoc = useRef(0)
  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setV(dich)
      return
    }
    const t0 = performance.now()
    const tu = truoc.current
    let id = 0
    const buoc = (t: number) => {
      const p = Math.min(1, (t - t0) / dai)
      const e = 1 - Math.pow(1 - p, 3)
      setV(tu + (dich - tu) * e)
      if (p < 1) id = requestAnimationFrame(buoc)
      else truoc.current = dich
    }
    id = requestAnimationFrame(buoc)
    return () => cancelAnimationFrame(id)
  }, [dich, dai])
  return v
}
export function SoDem({ v, fmt }: { v: number; fmt: (x: number) => string }) {
  const d = useDem(v)
  return <>{fmt(d)}</>
}

/** biểu đồ nhỏ 12 tháng */
function Spark({ vals, thang, cao = 30, nhan }: { vals?: (number | null)[]; thang?: string[]; cao?: number; nhan?: boolean }) {
  if (!vals || vals.filter((x) => x != null).length < 2) return null
  const data = vals.map((v, i) => ({ v, t: thang?.[i] }))
  return (
    <div className="mt-2.5">
      <div style={{ height: cao }}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 2, right: 0, bottom: 2, left: 0 }}>
            <YAxis hide domain={['dataMin', 'dataMax']} />
            <Area type="monotone" dataKey="v" stroke="var(--s1)" strokeWidth={1.8} fill="var(--area)" fillOpacity={1} dot={false} isAnimationActive animationDuration={700} connectNulls />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      {nhan && thang && (
        <div className="mt-0.5 flex justify-between text-[10.5px] text-muted">
          <span>{ngayNgan(thang[0], 'thang')}</span>
          <span>12 tháng gần nhất</span>
          <span>{ngayNgan(thang[thang.length - 1], 'thang')}</span>
        </div>
      )}
    </div>
  )
}

/** mục tiêu năm (chỉ hiện ở kỳ "Từ đầu năm") */
export function mucTieuNam(data: DuLieu | undefined, ky: KyBaoCao | undefined, maKy: string, nhomLoc: string) {
  if (!data || !ky || maKy !== 'ytd') return null
  const nam = ky.denNgay.slice(0, 4)
  const dich = data.meta.mucTieu?.[nam]?.[nhomLoc || '']
  if (!dich) return null
  const soNgayNam = +nam % 4 === 0 ? 366 : 365
  const tienDo = ((Date.parse(ky.denNgay + 'T00:00:00Z') - Date.UTC(+nam, 0, 1)) / 864e5 + 1) / soNgayNam
  return { nam, dich, dat: ky.kpi.doanhThu / dich, tienDo }
}

function The({ ten, icon, i, children, className }: { ten: ReactNode; icon: LucideIcon; i: number; children: ReactNode; className?: string }) {
  return (
    <Card className={cn('p-4 sm:p-4', className)}>
      <div className="flex items-center justify-between gap-2 text-[13px] font-medium text-ink-2">
        <span>{ten}</span>
        <KpiIcon icon={icon} i={i} />
      </div>
      {children}
    </Card>
  )
}

export function HeroKpis({ data, ky, maKy, nhomLoc, loading }: { data?: DuLieu; ky?: KyDaLoc; maKy: string; nhomLoc: string; loading: boolean }) {
  if (loading || !ky)
    return (
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <Card className="col-span-2 p-4 sm:p-4">
          <Skeleton className="h-3.5 w-2/5" />
          <Skeleton className="mt-3.5 h-[34px] w-3/5" />
          <Skeleton className="mt-3.5 h-11" />
        </Card>
        {Array.from({ length: 4 }, (_, i) => (
          <Card key={i} className="p-4 sm:p-4">
            <Skeleton className="h-3.5 w-3/5" />
            <Skeleton className="mt-3 h-[26px] w-4/5" />
            <Skeleton className="mt-2.5 h-3 w-[70%]" />
          </Card>
        ))}
      </div>
    )
  const a = ky.kpi
  const b = ky.kpiKyTruoc
  const x = data?.xuHuongKpi
  const ds: ChiSoThang | undefined = x ? (nhomLoc ? x.nhom?.[nhomLoc] : x.tatCa) : undefined
  const mt = mucTieuNam(data, ky, maKy, nhomLoc)
  const lech = mt ? (mt.dat - mt.tienDo) * 100 : 0
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
      {/* thẻ doanh thu nổi bật */}
      <The
        ten={<>Doanh thu{nhomLoc ? ` · ${nhomLoc}` : ''}</>}
        icon={Banknote}
        i={0}
        className="col-span-2 bg-[linear-gradient(150deg,color-mix(in_srgb,var(--accent)_9%,var(--surface)),var(--surface)_70%)]"
      >
        <div className="mt-2 text-[32px] leading-tight font-bold tracking-tight" title={tienDu(a.doanhThu)}>
          <SoDem v={a.doanhThu} fmt={tien} />
        </div>
        <div className="mt-1.5 flex flex-wrap items-center gap-1 text-xs text-muted">
          <Delta cur={a.doanhThu} prev={b?.doanhThu} />
          {ky.loc && ky.tongChung ? <span>· {pt(a.doanhThu / ky.tongChung)} tổng doanh thu</span> : null}
        </div>
        <Spark vals={ds?.doanhThu} thang={x?.thang} cao={44} nhan />
        {mt && (
          <div className="mt-3">
            <div className="mb-1.5 flex justify-between gap-2 text-xs text-ink-2">
              <span>
                Mục tiêu năm {mt.nam}: <b className="text-ink">{tien(mt.dich)}</b>
              </span>
              <span>
                Đạt <b className="text-ink">{pt(mt.dat)}</b>
              </span>
            </div>
            <div className="relative h-2 rounded-full border border-line bg-surface-2" title={`Vạch đứng: tiến độ thời gian ${pt(mt.tienDo)}`}>
              <i className="absolute inset-y-0 left-0 rounded-full bg-[linear-gradient(90deg,var(--h3),var(--s1))]" style={{ width: `${Math.min(100, mt.dat * 100)}%` }} />
              <u className="absolute -inset-y-1 w-0.5 rounded bg-ink opacity-55" style={{ left: `${Math.min(100, mt.tienDo * 100)}%` }} />
            </div>
            <div className="mt-1.5 flex justify-between gap-2 text-xs text-ink-2">
              <span>Tiến độ thời gian {pt(mt.tienDo)}</span>
              <span className={lech >= 0 ? 'text-good' : 'text-bad'}>
                {lech >= 0 ? 'Nhanh hơn ' : 'Chậm hơn '}
                {nf(1).format(Math.abs(lech))} điểm %
              </span>
            </div>
          </div>
        )}
      </The>
      <The ten="Lãi gộp" icon={Wallet} i={1}>
        <div className="mt-2 truncate text-xl leading-tight font-semibold tracking-tight sm:text-2xl">
          <SoDem v={a.laiGop} fmt={tien} />
        </div>
        <div className="mt-1.5 text-xs text-muted">Tỷ lệ lãi gộp {pt(a.tyLeLaiGop)}</div>
        <div className="mt-1.5 flex flex-wrap items-center gap-1 text-xs text-muted">
          <Delta cur={a.laiGop} prev={b?.laiGop} />
        </div>
        <Spark vals={ds?.laiGop} />
      </The>
      <The ten="Số lượng bán" icon={ShoppingCart} i={2}>
        <div className="mt-2 truncate text-xl leading-tight font-semibold tracking-tight sm:text-2xl">
          <SoDem v={a.soLuong} fmt={(v) => so(Math.round(v))} />
        </div>
        <div className="mt-1.5 flex flex-wrap items-center gap-1 text-xs text-muted">
          <Delta cur={a.soLuong} prev={b?.soLuong} />
        </div>
        <Spark vals={ds?.soLuong} />
      </The>
      <The ten="Số đơn hàng" icon={Receipt} i={3}>
        <div className="mt-2 truncate text-xl leading-tight font-semibold tracking-tight sm:text-2xl">
          <SoDem v={a.soDon} fmt={(v) => so(Math.round(v))} />
        </div>
        <div className="mt-1.5 flex flex-wrap items-center gap-1 text-xs text-muted">
          <Delta cur={a.soDon} prev={b?.soDon} />
        </div>
        <Spark vals={ds?.soDon} />
      </The>
      <The ten="Trả góp · Online" icon={CreditCard} i={4}>
        <div className="mt-2 grid grid-cols-2 gap-2.5">
          {(
            [
              ['Trả góp', a.tyLeTraGop, b?.tyLeTraGop],
              ['Online', a.tyLeOnline, b?.tyLeOnline],
            ] as const
          ).map(([ten, v, p]) => (
            <div key={ten}>
              <div className="text-xs font-medium text-ink-2">{ten}</div>
              <div className="mt-0.5 text-xl font-semibold">{pt(v)}</div>
              <div className="mt-1 text-[10.5px]">
                <DeltaDiem cur={v} prev={p} />
              </div>
            </div>
          ))}
        </div>
        <div className="mt-2 text-xs text-muted">Tỷ trọng doanh thu · so với cùng kỳ</div>
      </The>
    </div>
  )
}

function DeltaDiem({ cur, prev }: { cur: number | null; prev: number | null | undefined }) {
  if (cur == null || prev == null) return <span className="text-muted">–</span>
  const v = (cur - prev) * 100
  const flat = Math.abs(v) < 0.05
  const Icon = v > 0 ? ArrowUpRight : ArrowDownRight
  return (
    <span className={cn('inline-flex items-center gap-0.5 rounded-full px-1.5 py-px font-semibold whitespace-nowrap', flat ? 'bg-surface-2 text-ink-2' : v > 0 ? 'bg-good/12 text-good' : 'bg-bad/12 text-bad')}>
      {!flat && <Icon className="size-3" />}
      {`${v > 0 ? '+' : ''}${nf(1).format(v)} điểm %`}
    </span>
  )
}

/** ô "Điểm nhấn": vài câu nhận xét tự động từ số liệu kỳ đang xem */
export function DiemNhan({ data, ky, kyGoc, maKy, nhomLoc, loading }: { data?: DuLieu; ky?: KyDaLoc; kyGoc?: KyBaoCao; maKy: string; nhomLoc: string; loading: boolean }) {
  if (loading || !ky || !kyGoc || !data)
    return (
      <Card className="py-3.5">
        <Skeleton className="h-3.5 w-1/5" />
        <Skeleton className="mt-2.5 h-3 w-[90%]" />
        <Skeleton className="mt-2 h-3 w-[70%]" />
      </Card>
    )
  const a = ky.kpi
  const b = ky.kpiKyTruoc
  const dong: { loai: 'up' | 'down' | 'info'; nd: ReactNode }[] = []
  const Pt = ({ v }: { v: number }) => <b className={v >= 0 ? 'text-good' : 'text-bad'}>{ptDau(v)}</b>
  const tenKy = data.dsKy?.find((k) => k.ma === maKy)?.ten ?? kyGoc.ten
  // 1. doanh thu
  const t1 = b ? tg(a.doanhThu, b.doanhThu) : null
  dong.push({
    loai: t1 == null ? 'info' : t1 >= 0 ? 'up' : 'down',
    nd: (
      <>
        Doanh thu {nhomLoc && <b className="text-ink">{nhomLoc} </b>}
        {tenKy.toLowerCase()} đạt <b className="text-ink">{tien(a.doanhThu)}</b>
        {t1 == null ? '.' : <>, <Pt v={t1} /> so với cùng kỳ năm trước.</>}
      </>
    ),
  })
  // 2. nhóm (khi xem tất cả) hoặc thương hiệu (khi lọc) tăng / giảm mạnh nhất
  const ung: { ten: string; g: number; loai: string }[] = []
  if (b && !nhomLoc)
    Object.entries(kyGoc.nhom ?? {}).forEach(([n, x]) => {
      if (!x.kpiKyTruoc || x.kpi.doanhThu < a.doanhThu * 0.01) return
      const g = tg(x.kpi.doanhThu, x.kpiKyTruoc.doanhThu)
      if (g != null) ung.push({ ten: n, g, loai: 'Nhóm' })
    })
  if (b && nhomLoc)
    ky.coCau.thuongHieu.forEach((x) => {
      if (x.ten === 'Khác' || !x.kyTruoc || x.doanhThu < a.doanhThu * 0.03) return
      ung.push({ ten: x.ten, g: tg(x.doanhThu, x.kyTruoc) ?? 0, loai: 'Thương hiệu' })
    })
  if (ung.length > 1) {
    ung.sort((p, q) => q.g - p.g)
    const cao = ung[0]
    const thap = ung[ung.length - 1]
    dong.push({
      loai: cao.g >= 0 ? 'up' : 'down',
      nd: (
        <>
          {cao.loai} tăng mạnh nhất: <b className="text-ink">{cao.ten}</b> <Pt v={cao.g} />; yếu nhất: <b className="text-ink">{thap.ten}</b> <Pt v={thap.g} />.
        </>
      ),
    })
  }
  // 3. khu vực (cộng từ siêu thị)
  if (b) {
    const kv: Record<string, { nay: number; truoc: number }> = {}
    for (const [ma, dt, , , truoc] of ky.sieuThi) {
      const i = data.cuaHang?.[ma]
      if (!i || truoc == null || !i[2]) continue
      const x = (kv[i[2]] ??= { nay: 0, truoc: 0 })
      x.nay += dt
      x.truoc += truoc
    }
    const ds = Object.entries(kv)
      .filter(([, x]) => x.truoc > 0)
      .map(([ten, x]) => ({ ten, g: (x.nay - x.truoc) / x.truoc }))
      .sort((p, q) => q.g - p.g)
    if (ds.length > 1) {
      const kc = ds[0]
      const kt = ds[ds.length - 1]
      dong.push({
        loai: kt.g < 0 ? 'down' : 'up',
        nd: (
          <>
            Khu vực tốt nhất: <b className="text-ink">{kc.ten}</b> <Pt v={kc.g} />; yếu nhất: <b className="text-ink">{kt.ten}</b> <Pt v={kt.g} />.
          </>
        ),
      })
    }
  }
  // 4. tỷ lệ lãi gộp
  if (b && a.tyLeLaiGop != null && b.tyLeLaiGop != null) {
    const dl = (a.tyLeLaiGop - b.tyLeLaiGop) * 100
    dong.push({
      loai: dl >= 0 ? 'up' : 'down',
      nd: (
        <>
          Tỷ lệ lãi gộp <b className="text-ink">{pt(a.tyLeLaiGop)}</b>, {dl >= 0 ? 'tăng' : 'giảm'} <b className="text-ink">{nf(1).format(Math.abs(dl))} điểm %</b> so với cùng kỳ.
        </>
      ),
    })
  }
  // 5. mục tiêu
  const mt = mucTieuNam(data, ky, maKy, nhomLoc)
  if (mt) {
    const lc = (mt.dat - mt.tienDo) * 100
    dong.push({
      loai: lc >= 0 ? 'up' : 'down',
      nd: (
        <>
          Đã đạt <b className="text-ink">{pt(mt.dat)}</b> mục tiêu năm {mt.nam}, {lc >= 0 ? 'nhanh hơn' : 'chậm hơn'} tiến độ thời gian <b className="text-ink">{nf(1).format(Math.abs(lc))} điểm %</b>.
        </>
      ),
    })
  }
  return (
    <Card className="border-l-[3px] border-l-accent py-3.5 sm:py-3.5">
      <div className="mb-2 flex items-center gap-2 text-sm font-semibold">
        <Sparkles className="size-[17px] text-accent" />
        Điểm nhấn
      </div>
      <ul className="m-0 grid list-none grid-cols-[repeat(auto-fit,minmax(260px,1fr))] gap-x-4.5 gap-y-2 p-0">
        {dong.map((d, i) => {
          const Icon = d.loai === 'up' ? ArrowUpRight : d.loai === 'down' ? ArrowDownRight : Info
          return (
            <li key={i} className="flex items-start gap-2.5 text-[13px] leading-snug text-ink-2">
              <span className={cn('-mt-px grid size-[22px] shrink-0 place-items-center rounded-[7px]', d.loai === 'up' ? 'bg-good/12 text-good' : d.loai === 'down' ? 'bg-bad/12 text-bad' : 'bg-accent/12 text-accent')}>
                <Icon className="size-3.5" />
              </span>
              <span>{d.nd}</span>
            </li>
          )
        })}
      </ul>
    </Card>
  )
}
