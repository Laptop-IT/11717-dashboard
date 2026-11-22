import { Banknote, Search, Store, TrendingDown, TrendingUp } from 'lucide-react'
import { useMemo, useState } from 'react'
import { BarList } from '@/components/charts'
import { DataTable, type Cot, type TableState } from '@/components/data-table'
import { Delta, KpiGrid } from '@/components/kpi-cards'
import { Card, CardHeader, EmptyState, SearchInput, Swatch } from '@/components/ui'
import { MiniSeg, RankList } from '@/components/ui-extra'
import { dsSieuThi, sum, type SieuThi } from '@/lib/analytics'
import { nf, pt, so, tien, tienDu } from '@/lib/format'
import type { DuLieu, KyBaoCao } from '@/lib/types'
import { cn } from '@/lib/utils'

const ptDau = (r: number) => `${r > 0 ? '+' : ''}${nf(1).format(r * 100)}%`

const COT_ST: Cot<SieuThi>[] = [
  {
    ten: 'Siêu thị',
    chu: true,
    gt: (r) => r.ten,
    render: (r) => (
      <>
        <div className="max-w-[320px] truncate font-medium text-ink" title={r.ten}>
          {r.ten}
        </div>
        <div className="text-[11.5px] text-muted">{r.tinh}</div>
      </>
    ),
  },
  { ten: 'Loại shop', chu: true, gt: (r) => r.loai, render: (r) => <span className="inline-block rounded-full border border-line bg-surface-2 px-2 py-px text-[11.5px] whitespace-nowrap text-ink-2">{r.loai}</span> },
  { ten: 'Khu vực', chu: true, an: true, gt: (r) => r.kv, render: (r) => r.kv || '–' },
  { ten: 'Doanh thu', r: true, gt: (r) => r.dt, render: (r) => <span title={tienDu(r.dt)}>{tien(r.dt)}</span> },
  { ten: 'Cùng kỳ', r: true, an: true, gt: (r) => r.truoc, render: (r) => (r.truoc == null ? '–' : tien(r.truoc)) },
  { ten: 'Tăng trưởng', r: true, gt: (r) => r.pct, render: (r) => (r.pct == null ? '–' : <span className={r.pct >= 0 ? 'text-good' : 'text-bad'}>{ptDau(r.pct)}</span>) },
  { ten: 'Lãi gộp', r: true, an: true, gt: (r) => r.lg, render: (r) => <span className={cn(r.lg < 0 && 'text-bad')}>{tien(r.lg)}</span> },
]
const timST = (r: SieuThi) => `${r.ma} ${r.ten} ${r.loai} ${r.kv} ${r.tinh}`

interface LoaiShop {
  ten: string
  n: number
  tong: number
  tb: number
  tbTruoc: number | null
}

export function StoresPage({ data, ky, loading, search, onSearch, table, onTable }: { data?: DuLieu; ky?: KyBaoCao; loading: boolean; search: string; onSearch: (v: string) => void; table: TableState; onTable: (s: TableState) => void }) {
  const [xepHang, setXepHang] = useState<'top' | 'bottom'>('top')
  const [bienDong, setBienDong] = useState<'tang' | 'giam'>('tang')
  const ds = useMemo(() => (data && ky ? dsSieuThi(data, ky) : undefined), [data, ky])
  const tinh = useMemo(() => {
    if (!ds || !data || !ky) return null
    const hd = ds.filter((r) => r.dt > 0)
    const hdTruoc = ds.filter((r) => (r.truoc ?? 0) > 0)
    const ss = ds.filter((r) => r.dt > 0 && (r.truoc ?? 0) > 0)
    const loai: LoaiShop[] = (data.loaiShop ?? []).map((ten) => {
      const a = hd.filter((r) => r.loai === ten)
      const p = hdTruoc.filter((r) => r.loai === ten)
      const t = sum(a, (r) => r.dt)
      return { ten, n: a.length, tong: t, tb: a.length ? t / a.length : 0, tbTruoc: p.length ? sum(p, (r) => r.truoc ?? 0) / p.length : null }
    })
    return {
      coTruoc: !!ky.kyTruocTu,
      hd,
      hdTruoc,
      ss,
      tb: hd.length ? sum(hd, (r) => r.dt) / hd.length : null,
      tbTruoc: hdTruoc.length ? sum(hdTruoc, (r) => r.truoc ?? 0) / hdTruoc.length : null,
      tang: ss.filter((r) => r.dt > (r.truoc ?? 0)).length,
      giam: ss.filter((r) => r.dt < (r.truoc ?? 0)).length,
      loai,
    }
  }, [ds, data, ky])

  const t = loading ? null : tinh
  const xh = t ? [...t.hd].sort((a, b) => (xepHang === 'top' ? b.dt - a.dt : a.dt - b.dt)).slice(0, 20) : undefined
  const bd =
    t && ds
      ? ds
          .filter((r) => r.chenh != null && (bienDong === 'tang' ? r.chenh > 0 : r.chenh < 0))
          .sort((a, b) => (bienDong === 'tang' ? (b.chenh ?? 0) - (a.chenh ?? 0) : (a.chenh ?? 0) - (b.chenh ?? 0)))
          .slice(0, 20)
      : undefined

  return (
    <>
      <KpiGrid
        cols={4}
        loading={!t}
        items={
          t
            ? [
                { ten: 'Siêu thị có doanh thu', icon: Store, val: so(t.hd.length), delta: <Delta cur={t.hd.length} prev={t.coTruoc ? t.hdTruoc.length : null} /> },
                { ten: 'Doanh thu TB mỗi siêu thị', icon: Banknote, val: tien(t.tb), title: t.tb ? tienDu(t.tb) : '', delta: <Delta cur={t.tb} prev={t.coTruoc ? t.tbTruoc : null} /> },
                {
                  ten: 'Siêu thị tăng trưởng',
                  icon: TrendingUp,
                  val: t.coTruoc ? so(t.tang) : '–',
                  sub: t.coTruoc ? `${pt(t.ss.length ? t.tang / t.ss.length : null)} trong ${so(t.ss.length)} siêu thị so sánh được` : 'Chưa có dữ liệu cùng kỳ',
                },
                {
                  ten: 'Siêu thị giảm doanh thu',
                  icon: TrendingDown,
                  val: t.coTruoc ? so(t.giam) : '–',
                  sub: t.coTruoc ? `${pt(t.ss.length ? t.giam / t.ss.length : null)} trong ${so(t.ss.length)} siêu thị so sánh được` : 'Chưa có dữ liệu cùng kỳ',
                },
              ]
            : []
        }
      />

      <div className="grid grid-cols-1 items-start gap-4 md:grid-cols-2 xl:grid-cols-3">
        <Card className="md:col-span-2 xl:col-span-1">
          <CardHeader title="Doanh thu ngành hàng TB mỗi siêu thị" description="Theo loại shop · chỉ tính siêu thị có doanh thu" />
          <BarList<LoaiShop>
            ds={t?.loai}
            loading={!t}
            keepOrder
            limit={20}
            gt={(d) => d.tb}
            tip={(d) => [
              { key: 'tb', label: 'TB mỗi siêu thị', value: tien(d.tb), swatch: <Swatch color="var(--s1)" /> },
              { key: 'n', label: 'Số siêu thị', value: so(d.n) },
              { key: 't', label: 'Tổng doanh thu', value: tien(d.tong) },
              ...(d.tbTruoc ? [{ key: 'p', label: 'TB cùng kỳ', value: tien(d.tbTruoc) }, { key: 'd', label: 'Thay đổi', value: ptDau((d.tb - d.tbTruoc) / d.tbTruoc) }] : []),
            ]}
          />
        </Card>
        <Card>
          <CardHeader className="flex-wrap" title="Siêu thị bán tốt / bán yếu" description="Doanh thu ngành hàng kỳ này · tham khảo phân bổ hàng, trưng bày">
            <MiniSeg
              value={xepHang}
              onChange={setXepHang}
              options={[
                ['top', 'Top 20'],
                ['bottom', 'Bottom 20'],
              ]}
            />
          </CardHeader>
          <RankList ds={xh} cach="dt" loading={!t} />
        </Card>
        <Card>
          <CardHeader className="flex-wrap" title="Biến động so với cùng kỳ" description="Siêu thị tăng / giảm doanh thu ngành hàng nhiều nhất">
            <MiniSeg
              value={bienDong}
              onChange={setBienDong}
              options={[
                ['tang', 'Tăng mạnh'],
                ['giam', 'Giảm mạnh'],
              ]}
            />
          </CardHeader>
          {t && !t.coTruoc ? <EmptyState title="Chưa có dữ liệu cùng kỳ" description="Kỳ này chưa có số liệu năm trước để so sánh." /> : <RankList ds={bd} cach="chenh" loading={!t} />}
        </Card>
      </div>

      <Card id="ds-sieu-thi" className="scroll-mt-[76px]">
        <CardHeader className="flex-wrap" title="Danh sách siêu thị" description={ds && !loading ? `${so(ds.length)} siêu thị` : ' '}>
          <SearchInput icon={Search} className="w-full sm:w-[280px]" placeholder="Tìm siêu thị, mã, tỉnh…" aria-label="Tìm siêu thị" value={search} onChange={(e) => onSearch(e.target.value)} />
        </CardHeader>
        <DataTable
          rows={loading ? undefined : ds}
          cols={COT_ST}
          search={search}
          timTrong={timST}
          rowKey={(r) => r.ma}
          state={table}
          onState={onTable}
          loading={loading}
          emptyTitle="Chưa có dữ liệu"
          emptyDesc="Không có siêu thị nào phát sinh doanh thu trong kỳ này."
        />
      </Card>
    </>
  )
}
