import { Search } from 'lucide-react'
import { BarList, RevenueChart, RevenueLegend, ShareBars } from '@/components/charts'
import { DataTable, type Cot, type TableState } from '@/components/data-table'
import { DiemNhan, HeroKpis } from '@/components/highlights'
import { BrandGrowth, PriceBands } from '@/components/ui-extra'
import { Card, CardHeader, SearchInput } from '@/components/ui'
import { ngay, pt, so, tien, tienDu } from '@/lib/format'
import { useMemo } from 'react'
import { tinhTheoKhuVuc, type KyDaLoc } from '@/lib/analytics'
import type { DongSanPham, DuLieu, KyBaoCao } from '@/lib/types'
import { cn } from '@/lib/utils'

export const COT_SP: Cot<DongSanPham>[] = [
  {
    ten: 'Sản phẩm',
    chu: true,
    gt: (d) => d[1],
    render: (d) => (
      <>
        <div className="max-w-[320px] truncate font-medium text-ink" title={d[1]}>
          {d[1]}
        </div>
        <div className="num text-[11.5px] text-muted">{d[0]}</div>
      </>
    ),
  },
  { ten: 'Ngành', chu: true, an: true, gt: (d) => d[2], render: (d) => <span className="inline-block rounded-full border border-line bg-surface-2 px-2 py-px text-[11.5px] whitespace-nowrap text-ink-2">{d[2] || '–'}</span> },
  { ten: 'Thương hiệu', chu: true, an: true, gt: (d) => d[3], render: (d) => d[3] || '–' },
  { ten: 'Số lượng', r: true, gt: (d) => d[4], render: (d) => so(d[4]) },
  { ten: 'Doanh thu', r: true, gt: (d) => d[5], render: (d) => <span title={tienDu(d[5])}>{tien(d[5])}</span> },
  { ten: 'Lãi gộp', r: true, gt: (d) => d[6], render: (d) => <span className={cn(d[6] < 0 && 'text-bad')} title={tienDu(d[6])}>{tien(d[6])}</span> },
  {
    ten: '% lãi gộp',
    r: true,
    gt: (d) => (d[5] ? d[6] / d[5] : null),
    render: (d) => {
      const t = d[5] ? d[6] / d[5] : null
      return <span className={cn(t != null && t < 0 && 'text-bad')}>{pt(t)}</span>
    },
  },
]
export const timSP = (d: DongSanPham) => `${d[0]} ${d[1]} ${d[2]} ${d[3]}`

export function OverviewPage({
  data,
  ky,
  kyGoc,
  maKy,
  nhomLoc,
  loading,
  search,
  onSearch,
  table,
  onTable,
}: {
  data?: DuLieu
  ky?: KyDaLoc
  kyGoc?: KyBaoCao
  maKy: string
  nhomLoc: string
  loading: boolean
  search: string
  onSearch: (v: string) => void
  table: TableState
  onTable: (s: TableState) => void
}) {
  const tinh = useMemo(() => tinhTheoKhuVuc(data, ky), [data, ky])
  return (
    <>
      <DiemNhan data={data} ky={ky} kyGoc={kyGoc} maKy={maKy} nhomLoc={nhomLoc} loading={loading} />
      <HeroKpis data={data} ky={ky} maKy={maKy} nhomLoc={nhomLoc} loading={loading} />

      <Card id="doanh-thu" className="scroll-mt-[76px]">
        <CardHeader title="Doanh thu theo thời gian" description={ky ? `${ky.donVi === 'thang' ? 'Doanh thu theo tháng' : 'Doanh thu theo ngày'} · ${ngay(ky.tuNgay)} – ${ngay(ky.denNgay)}` : ' '}>
          <RevenueLegend ky={ky} loading={loading} />
        </CardHeader>
        <RevenueChart ky={ky} loading={loading} />
      </Card>

      <section id="phan-bo" className="grid grid-cols-1 items-start gap-4 md:grid-cols-2 xl:grid-cols-3">
        <Card className="md:col-span-2 xl:col-span-1">
          {/* thẻ 1 — Tất cả: nhóm hàng (bấm xổ ra thương hiệu); lọc 1 nhóm: thương hiệu so với cùng kỳ */}
          {ky?.loc ? (
            <>
              <CardHeader title="Thương hiệu so với cùng kỳ" description="Doanh thu, tỷ trọng trong nhóm và tăng trưởng" />
              <BrandGrowth ds={ky.coCau.thuongHieu} coTruoc={!!ky.kyTruocTu} loading={loading} />
            </>
          ) : (
            <>
              <CardHeader title="Doanh thu theo nhóm hàng" description="Tỷ trọng trên tổng doanh thu kỳ này" />
              <BarList ds={ky?.coCau.nhom} loading={loading} showPct con={(d) => ky?.nhom?.[d.ten]?.thuongHieu} />
            </>
          )}
        </Card>
        <Card>
          {/* thẻ 2 — phân khúc giá: không phụ thuộc vào mã sản phẩm (mã đổi ~6 tháng) nên so được với năm trước */}
          <CardHeader title="Phân khúc giá" description="Theo giá bán mỗi sản phẩm · tỷ trọng và thay đổi so với cùng kỳ" />
          <PriceBands ds={ky?.coCau.khoangGia} thuTu={data?.khoangGia ?? []} coTruoc={!!ky?.kyTruocTu} loading={loading} />
        </Card>
        <Card>
          <CardHeader title="Doanh thu theo khu vực" description="Xếp theo doanh thu" />
          {/* bấm vào khu vực → xổ ra tỉnh/thành */}
          <BarList ds={ky?.coCau.khuVuc} loading={loading} showPct hint="Bấm vào tên khu vực để xem tỉnh/thành" con={(d) => tinh[d.ten]} />
        </Card>
      </section>

      <section id="co-cau" className="grid grid-cols-1 items-start gap-4 md:grid-cols-2">
        <Card>
          <CardHeader title="Cơ cấu doanh thu" description="Theo ngành hàng, kênh bán và hình thức thanh toán" />
          <ShareBars
            loading={loading}
            nhom={[
              ky?.loc ? { ten: 'Thương hiệu', ds: ky.coCau.thuongHieu } : { ten: 'Ngành hàng', ds: ky?.coCau.nganh },
              { ten: 'Kênh bán', ds: ky?.coCau.kenh },
              { ten: 'Hình thức thanh toán', ds: ky?.coCau.thanhToan },
            ]}
          />
        </Card>
        {!(ky?.loc && !ky.laLaptop) && (
          <Card>
            <CardHeader title="Cơ cấu laptop" description="Chỉ tính các sản phẩm thuộc ngành Laptop" />
            <ShareBars
              loading={loading}
              nhom={[
                { ten: 'Chip', ds: ky?.coCau.chip },
                { ten: 'RAM', ds: ky?.coCau.ram },
                { ten: 'Laptop AI', ds: ky?.coCau.ai },
              ]}
            />
          </Card>
        )}
      </section>

      <Card id="san-pham" className="scroll-mt-[76px]">
        <CardHeader className="flex-wrap" title="Chi tiết theo sản phẩm" description={ky && !loading ? `${so(ky.sanPham.length)} sản phẩm có phát sinh trong kỳ` : ' '}>
          <SearchInput icon={Search} className="w-full sm:w-[280px]" placeholder="Tìm trong bảng…" aria-label="Tìm sản phẩm" value={search} onChange={(e) => onSearch(e.target.value)} />
        </CardHeader>
        <DataTable
          rows={ky?.sanPham}
          cols={COT_SP}
          search={search}
          timTrong={timSP}
          rowKey={(d) => d[0]}
          state={table}
          onState={onTable}
          loading={loading}
          emptyTitle="Chưa có dữ liệu"
          emptyDesc="Không có sản phẩm nào phát sinh trong kỳ này."
        />
      </Card>
    </>
  )
}
