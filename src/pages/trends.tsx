import { ArrowUpRight, Calendar, Star, TrendingUp, Users } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { BarList } from '@/components/charts'
import { HeatLegend, Heatmap, MultiYearChart, MultiYearLegend, WeekdayChart, type TbThu } from '@/components/charts-extra'
import { KpiGrid } from '@/components/kpi-cards'
import { Card, CardHeader, EmptyState, Swatch } from '@/components/ui'
import { THU_T2, ngayStr, sum, type XuHuong } from '@/lib/analytics'
import { nf, so, tien } from '@/lib/format'

const ptDau = (r: number) => `${r > 0 ? '+' : ''}${nf(1).format(r * 100)}%`
const heSo = (v: number) => `×${nf(2).format(v)}`

interface MuaVu {
  ten: string
  hs: number
  tb: number
  n: number
}

function useWidth() {
  const ref = useRef<HTMLDivElement>(null)
  const [w, setW] = useState(800)
  useEffect(() => {
    if (!ref.current) return
    const ro = new ResizeObserver(([e]) => setW(e.contentRect.width))
    ro.observe(ref.current)
    return () => ro.disconnect()
  }, [])
  return [ref, w] as const
}

export function TrendsPage({ xh, nam }: { xh: XuHuong | null; nam: number | null }) {
  const [ref, width] = useWidth()
  const t = useMemo(() => {
    if (!xh || nam == null) return null
    const ngayNam = xh.ngay.filter((x) => x.y === nam)
    const tbThu: TbThu[] = [0, 1, 2, 3, 4, 5, 6].map((thu) => {
      const a = ngayNam.filter((x) => x.thu === thu)
      return { thu, n: a.length, tb: a.length ? sum(a, (x) => x.dt) / a.length : 0 }
    })
    const tbNam = ngayNam.length ? sum(ngayNam, (x) => x.dt) / ngayNam.length : 0
    const tbNgayThuong = sum(tbThu.slice(0, 5), (x) => x.tb) / 5
    const tbCuoiTuan = (tbThu[5].tb + tbThu[6].tb) / 2
    const manh = [...tbThu].sort((a, b) => b.tb - a.tb)[0]
    const thangNam = xh.thang[nam] ?? []
    let tMax = -1
    thangNam.forEach((v, i) => {
      if (v != null && (tMax < 0 || v > (thangNam[tMax] ?? 0))) tMax = i
    })
    const ngayMax = [...ngayNam].sort((a, b) => b.dt - a.dt)[0]
    const muaVu: MuaVu[] = []
    for (let mo = 0; mo < 12; mo++) {
      const a = ngayNam.filter((x) => x.m === mo)
      if (!a.length) continue
      const tb = sum(a, (x) => x.dt) / a.length
      muaVu.push({ ten: `Tháng ${mo + 1}`, hs: tbNam ? tb / tbNam : 0, tb, n: a.length })
    }
    return { ngayNam, tbThu, tbNgayThuong, tbCuoiTuan, manh, tMax, thangNam, ngayMax, muaVu }
  }, [xh, nam])

  if (!xh || !t || nam == null)
    return (
      <Card>
        <EmptyState title="Chưa có dữ liệu" />
      </Card>
    )
  const phanNam = xh.cuoi.y === nam ? ` (đến ${ngayStr(xh.cuoi)})` : ''

  return (
    <>
      <KpiGrid
        cols={4}
        loading={false}
        items={[
          {
            ten: 'Ngày bán mạnh nhất',
            icon: Star,
            val: t.manh ? THU_T2[t.manh.thu] : '–',
            sub:
              t.manh && t.tbNgayThuong ? (
                <>
                  <span className="inline-flex items-center gap-0.5 font-semibold text-good">
                    <ArrowUpRight className="size-3.5" />
                    {ptDau(t.manh.tb / t.tbNgayThuong - 1)}
                  </span>
                  <span>so với TB ngày thường</span>
                </>
              ) : undefined,
          },
          { ten: 'Cuối tuần so với ngày thường', icon: Users, val: t.tbNgayThuong ? heSo(t.tbCuoiTuan / t.tbNgayThuong) : '–', sub: 'Doanh thu TB T7–CN / TB T2–T6' },
          { ten: 'Tháng cao điểm', icon: Calendar, val: t.tMax >= 0 ? `Tháng ${t.tMax + 1}` : '–', sub: t.tMax >= 0 ? `${tien(t.thangNam[t.tMax])} · năm ${nam}` : undefined },
          { ten: 'Ngày doanh thu cao nhất', icon: TrendingUp, val: t.ngayMax ? ngayStr(t.ngayMax) : '–', sub: t.ngayMax ? `${THU_T2[t.ngayMax.thu]} · ${tien(t.ngayMax.dt)}` : undefined },
        ]}
      />

      <Card>
        <CardHeader
          title="Doanh thu theo tháng qua các năm"
          description={`So sánh cùng tháng giữa các năm${xh.cuoi.dd < 28 ? ` · tháng ${xh.cuoi.m + 1}/${xh.cuoi.y} mới có số đến ngày ${xh.cuoi.dd}` : ''}`}
        >
          <MultiYearLegend xh={xh} />
        </CardHeader>
        <MultiYearChart xh={xh} />
      </Card>

      <div className="grid grid-cols-1 items-start gap-4 md:grid-cols-2">
        <Card>
          <CardHeader title="Doanh thu trung bình theo thứ trong tuần" description={`Năm ${nam}${phanNam} · cột đậm là cuối tuần · tham khảo khi chọn ngày chạy chương trình`} />
          <WeekdayChart tbThu={t.tbThu} tbNgayThuong={t.tbNgayThuong} />
        </Card>
        <Card>
          <CardHeader title="Hệ số mùa vụ theo tháng" description="Doanh thu TB mỗi ngày của từng tháng so với TB cả năm · để lên kế hoạch hàng về và khuyến mãi" />
          <BarList<MuaVu>
            ds={t.muaVu}
            loading={false}
            keepOrder
            limit={12}
            gt={(d) => d.hs}
            fmt={heSo}
            tip={(d) => [
              { key: 'h', label: 'Hệ số', value: heSo(d.hs), swatch: <Swatch color="var(--s1)" /> },
              { key: 't', label: 'Doanh thu TB / ngày', value: tien(d.tb) },
              { key: 'n', label: 'Số ngày có dữ liệu', value: so(d.n) },
              { key: 'g', label: '', value: d.hs >= 1.15 ? 'Cao điểm: chuẩn bị hàng và ngân sách sớm' : d.hs <= 0.9 ? 'Thấp điểm: cân nhắc chương trình kích cầu' : 'Mức bình thường' },
            ]}
          />
        </Card>
      </div>

      <Card>
        <CardHeader className="flex-wrap" title="Bản đồ nhiệt doanh thu theo ngày" description={`Năm ${nam} · mỗi ô là một ngày, màu càng đậm doanh thu càng cao`}>
          <HeatLegend />
        </CardHeader>
        <div ref={ref}>
          <Heatmap ngayNam={t.ngayNam} nam={nam} width={width} />
        </div>
      </Card>
    </>
  )
}
