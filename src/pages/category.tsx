// Trang Chuyên sâu nhóm hàng: chọn nhóm hàng ở tiêu đề trang
import { Banknote, Cpu, Search, ShoppingCart, Tag, Wallet } from 'lucide-react'
import { useMemo, useState } from 'react'
import { BarList, ShareBars } from '@/components/charts'
import { MonthlyTotal, StackedLegend, StackedMonthly } from '@/components/charts-extra'
import { DataTable, type TableState } from '@/components/data-table'
import { Delta, KpiGrid, type TheKpi } from '@/components/kpi-cards'
import { Card, CardHeader, SearchInput, Swatch } from '@/components/ui'
import { MiniSeg } from '@/components/ui-extra'
import { pt, so, tien, tienDu } from '@/lib/format'
import type { ChiTietNhom, DuLieu, KyBaoCao, MucCoCau } from '@/lib/types'
import { COT_SP, timSP } from '@/pages/overview'

type ChiSo = 'doanhThu' | 'soLuong'
const OPT: [ChiSo, string][] = [
  ['doanhThu', 'Doanh thu'],
  ['soLuong', 'Số lượng'],
]
const hopLe = (d: MucCoCau) => d.ten !== 'Chưa phân loại' && d.ten !== 'Khác'
const RONG: ChiTietNhom = {
  kpi: { doanhThu: 0, soLuong: 0, laiGop: 0, soDon: 0, giaBanTB: null, tyLeLaiGop: null, tyLeTraGop: null, tyLeOnline: null },
  kpiKyTruoc: null,
  chuoi: [],
  thuongHieu: [],
  kichThuoc: [],
  khuVuc: [],
  kenh: [],
  thanhToan: [],
  sieuThi: [],
}

export function CategoryPage({
  data,
  ky,
  nhom,
  loading,
  search,
  onSearch,
  table,
  onTable,
}: {
  data?: DuLieu
  ky?: KyBaoCao
  nhom: string | null
  loading: boolean
  search: string
  onSearch: (v: string) => void
  table: TableState
  onTable: (s: TableState) => void
}) {
  const [cdTh, setCdTh] = useState<ChiSo>('doanhThu')
  const [cdTong, setCdTong] = useState<ChiSo>('doanhThu')
  const [cdAi, setCdAi] = useState<ChiSo>('doanhThu')
  const [cdPk, setCdPk] = useState<ChiSo>('doanhThu')
  const laLaptop = (nhom ?? '').toLowerCase() === 'laptop'
  const ct = (nhom && ky?.nhom?.[nhom]) || RONG
  const xu = nhom ? data?.nhomTheoThang?.[nhom] : undefined
  const sanPham = useMemo(() => (ky && nhom ? ky.sanPham.filter((d) => d[7] === nhom) : undefined), [ky, nhom])
  const a = ct.kpi
  const b = ct.kpiKyTruoc
  const size = ct.kichThuoc.filter(hopLe)
  const moTa = `Nhóm hàng: ${nhom ?? '–'}`

  const the: TheKpi[] = ky
    ? [
        { ten: 'Doanh thu', icon: Banknote, val: tien(a.doanhThu), title: tienDu(a.doanhThu), sub: ky.kpi.doanhThu ? `${pt(a.doanhThu / ky.kpi.doanhThu)} tổng doanh thu` : undefined, delta: <Delta cur={a.doanhThu} prev={b?.doanhThu} /> },
        { ten: 'Số lượng bán', icon: ShoppingCart, val: so(a.soLuong), delta: <Delta cur={a.soLuong} prev={b?.soLuong} /> },
        { ten: 'Giá bán TB', icon: Tag, val: tien(a.giaBanTB), title: a.giaBanTB ? tienDu(a.giaBanTB) : '', sub: 'Doanh thu / số lượng', delta: <Delta cur={a.giaBanTB} prev={b?.giaBanTB} /> },
        laLaptop && ky.laptop
          ? { ten: 'Tỷ trọng laptop AI', icon: Cpu, val: pt(ky.laptop.tyLeAI), sub: `Tỷ lệ lãi gộp ${pt(a.tyLeLaiGop)}`, delta: <Delta cur={ky.laptop.tyLeAI} prev={ky.laptopKyTruoc?.tyLeAI} laTyLe /> }
          : { ten: 'Tỷ lệ lãi gộp', icon: Wallet, val: pt(a.tyLeLaiGop), sub: `Lãi gộp ${tien(a.laiGop)}`, delta: <Delta cur={a.tyLeLaiGop} prev={b?.tyLeLaiGop} laTyLe /> },
      ]
    : []

  const coCau: { ten: string; ds?: MucCoCau[] }[] = [{ ten: 'Thương hiệu', ds: ky ? ct.thuongHieu : undefined }]
  if (laLaptop)
    coCau.push(
      { ten: 'Phân khúc', ds: ky?.coCau.phanKhuc },
      { ten: 'Laptop AI', ds: ky?.coCau.ai },
      { ten: 'Chip', ds: ky?.coCau.chip },
      { ten: 'RAM', ds: ky?.coCau.ram },
    )

  return (
    <>
      <KpiGrid cols={4} loading={loading || !ky} items={the} />

      <div className="grid grid-cols-1 items-start gap-4 md:grid-cols-2">
        <Card>
          <CardHeader className="flex-wrap" title="Tỷ trọng thương hiệu theo tháng" description={moTa}>
            <MiniSeg value={cdTh} onChange={setCdTh} options={OPT} />
          </CardHeader>
          <StackedLegend xu={xu} />
          <StackedMonthly xu={xu} chiSo={cdTh} loading={loading} />
        </Card>
        <Card>
          <CardHeader className="flex-wrap" title="Doanh thu theo tháng" description={moTa}>
            <MiniSeg value={cdTong} onChange={setCdTong} options={OPT} />
          </CardHeader>
          <MonthlyTotal xu={xu} chiSo={cdTong} loading={loading} />
        </Card>
      </div>

      {laLaptop && (
        <div className="grid grid-cols-1 items-start gap-4 md:grid-cols-2">
          <Card>
            <CardHeader className="flex-wrap" title="Tỷ trọng laptop AI theo tháng" description="Non AI · AI PC · Copilot+ PC">
              <MiniSeg value={cdAi} onChange={setCdAi} options={OPT} />
            </CardHeader>
            <StackedLegend xu={data?.laptopTheoThang?.ai} />
            <StackedMonthly xu={data?.laptopTheoThang?.ai} chiSo={cdAi} loading={loading} />
          </Card>
          <Card>
            <CardHeader className="flex-wrap" title="Gaming và Non Gaming theo tháng" description="Theo phân khúc sản phẩm">
              <MiniSeg value={cdPk} onChange={setCdPk} options={OPT} />
            </CardHeader>
            <StackedLegend xu={data?.laptopTheoThang?.phanKhuc} />
            <StackedMonthly xu={data?.laptopTheoThang?.phanKhuc} chiSo={cdPk} loading={loading} />
          </Card>
        </div>
      )}

      <div className="grid grid-cols-1 items-start gap-4 md:grid-cols-2 xl:grid-cols-3">
        <Card className="md:col-span-2 xl:col-span-1">
          <CardHeader title="Cơ cấu kỳ này" description="Tỷ trọng doanh thu" />
          <ShareBars loading={loading} nhom={coCau} />
        </Card>
        {(loading || size.length > 0) && (
          <Card>
            <CardHeader title="Kích thước màn hình" description="Xếp theo doanh thu" />
            <BarList
              ds={ky ? size : undefined}
              loading={loading}
              tip={(d) => [
                { key: 'r', label: 'Doanh thu', value: tien(d.doanhThu), swatch: <Swatch color="var(--s1)" /> },
                { key: 'q', label: 'Số lượng', value: so(d.soLuong) },
                { key: 'g', label: 'Giá bán TB', value: d.soLuong > 0 ? tien(d.doanhThu / d.soLuong) : '–' },
              ]}
            />
          </Card>
        )}
        <Card>
          <CardHeader title="Giá bán trung bình mỗi sản phẩm" description="Theo thương hiệu · doanh thu / số lượng" />
          <BarList
            ds={ky ? ct.thuongHieu.filter((d) => d.soLuong > 0 && hopLe(d)) : undefined}
            loading={loading}
            limit={12}
            gt={(d) => d.doanhThu / d.soLuong}
            tip={(d) => [
              { key: 'g', label: 'Giá bán TB', value: tien(d.doanhThu / d.soLuong), swatch: <Swatch color="var(--s1)" /> },
              { key: 'q', label: 'Số lượng', value: so(d.soLuong) },
              { key: 'r', label: 'Doanh thu', value: tien(d.doanhThu) },
            ]}
          />
        </Card>
      </div>

      <Card>
        <CardHeader className="flex-wrap" title="Sản phẩm trong nhóm" description={sanPham && !loading ? `${so(sanPham.length)} sản phẩm thuộc nhóm có phát sinh trong kỳ` : ' '}>
          <SearchInput icon={Search} className="w-full sm:w-[280px]" placeholder="Tìm trong bảng…" aria-label="Tìm sản phẩm trong nhóm" value={search} onChange={(e) => onSearch(e.target.value)} />
        </CardHeader>
        <DataTable
          rows={loading ? undefined : sanPham}
          cols={COT_SP}
          search={search}
          timTrong={timSP}
          rowKey={(d) => d[0]}
          state={table}
          onState={onTable}
          loading={loading}
          emptyTitle="Chưa có dữ liệu"
          emptyDesc="Nhóm hàng này không có sản phẩm nào phát sinh trong kỳ."
        />
      </Card>
    </>
  )
}
