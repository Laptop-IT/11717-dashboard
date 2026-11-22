import { ArrowDownRight, ArrowUpRight, Calendar, ChevronDown, Info } from 'lucide-react'
import { SoDem } from '@/components/highlights'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { TableState } from '@/components/data-table'
import { Header, NHOM_DIEU_HUONG, Sidebar, type Trang } from '@/components/layout'
import { Card, EmptyState } from '@/components/ui'
import { chuanBiXuHuong, kyLoc, ngayStr } from '@/lib/analytics'
import { nf, ngay, tien } from '@/lib/format'
import type { DuLieu, MaKy } from '@/lib/types'
import { cn } from '@/lib/utils'
import { CategoryPage } from '@/pages/category'
import { OverviewPage } from '@/pages/overview'
import { StoresPage } from '@/pages/stores'
import { TrendsPage } from '@/pages/trends'

const KY: [MaKy, string][] = [
  ['7d', '7 ngày'],
  ['30d', '30 ngày'],
  ['90d', '90 ngày'],
  ['ytd', 'Từ đầu năm'],
  ['12m', '12 tháng'],
]
const TIEU_DE: Record<Trang, string> = {
  'tong-quan': 'Tổng quan bán hàng',
  'sieu-thi': 'Ngành hàng theo siêu thị',
  'xu-huong': 'Xu hướng & mùa vụ',
  'chuyen-sau': 'Chuyên sâu nhóm hàng',
}
const DUONG_DAN_DU_LIEU = `${import.meta.env.BASE_URL}data/du-lieu-mau.json`
const TAT_CA_MUC = NHOM_DIEU_HUONG.flatMap((n) => n.muc)

function useTheme() {
  const [theme, setTheme] = useState<'light' | 'dark'>(() => (document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light'))
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    try {
      localStorage.setItem('giao-dien', theme)
    } catch {
      /* trình duyệt chặn lưu trữ: bỏ qua */
    }
  }, [theme])
  return [theme, () => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))] as const
}

function Seg<V extends string | number>({ value, options, onChange, disabled, label }: { value: V; options: [V, string][]; onChange: (v: V) => void; disabled?: boolean; label: string }) {
  return (
    <div role="tablist" aria-label={label} className="inline-flex w-full rounded-[10px] border border-white/20 bg-white/12 p-[3px] sm:w-auto">
      {options.map(([k, ten]) => (
        <button
          key={k}
          role="tab"
          aria-selected={value === k}
          disabled={disabled}
          onClick={() => onChange(k)}
          className={cn(
            'flex-1 cursor-pointer rounded-[7px] px-0.5 py-1.5 text-[12.5px] font-medium whitespace-nowrap text-white/80 hover:text-white sm:flex-none sm:px-3 sm:text-sm',
            value === k && 'bg-white text-[#0f2f5c] shadow-[0_2px_6px_rgba(0,0,0,.18)] hover:text-[#0f2f5c]',
          )}
        >
          {ten}
        </button>
      ))}
    </div>
  )
}

export default function App() {
  const [data, setData] = useState<DuLieu | null>(null)
  const [trangThai, setTrangThai] = useState<'dang-tai' | 'xong' | 'loi'>('dang-tai')
  const [maKy, setMaKy] = useState<MaKy>('ytd')
  const [doiKy, setDoiKy] = useState(false)
  const [menu, setMenu] = useState(false)
  const [theme, toggleTheme] = useTheme()
  const [nav, setNav] = useState<{ trang: Trang; sec: string }>(() => {
    const h = location.hash.slice(1)
    const m = TAT_CA_MUC.find((x) => x.sec === h)
    return m ? { trang: m.trang, sec: m.sec } : { trang: 'tong-quan', sec: 'tong-quan' }
  })
  const [timSP, setTimSP] = useState('')
  const [timST, setTimST] = useState('')
  const [bangSP, setBangSP] = useState<TableState>({ trang: 1, cot: 4, giam: true })
  const [bangST, setBangST] = useState<TableState>({ trang: 1, cot: 3, giam: true })
  const [nam, setNam] = useState<number | null>(null)
  /** bộ lọc nhóm hàng dùng chung cho mọi trang ('' = tất cả) */
  const [nhomLoc, setNhomLoc] = useState('')
  const [nhomCS, setNhomCS] = useState<string | null>(null)
  const [timNH, setTimNH] = useState('')
  const [bangNH, setBangNH] = useState<TableState>({ trang: 1, cot: 4, giam: true })
  const hen = useRef<number | undefined>(undefined)

  useEffect(() => {
    let huy = false
    fetch(DUONG_DAN_DU_LIEU)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((d: DuLieu) => {
        if (huy) return
        if (!d?.ky || !d?.meta) throw new Error('sai cấu trúc')
        setData(d)
        setTrangThai('xong')
      })
      .catch(() => !huy && setTrangThai('loi'))
    return () => {
      huy = true
    }
  }, [])

  const xh = useMemo(() => (data ? chuanBiXuHuong(data, nhomLoc) : null), [data, nhomLoc])
  const namChon = nam != null && xh?.nam.includes(nam) ? nam : xh ? xh.nam[xh.nam.length - 1] : null
  const dsNhom = data?.danhSachNhom ?? []
  // trang Chuyên sâu: đang lọc nhóm nào thì mở nhóm đó, không lọc thì mặc định Laptop
  const nhomChon = nhomLoc || nhomCS || dsNhom.find((n) => n.toLowerCase() === 'laptop') || dsNhom[0] || null
  const datNhomLoc = (n: string) => {
    setNhomLoc(n)
    if (n) setNhomCS(n)
    setBangSP((b) => ({ ...b, trang: 1 }))
    setBangST((b) => ({ ...b, trang: 1 }))
    setBangNH((b) => ({ ...b, trang: 1 }))
  }

  // cuộn tới mục sau khi đổi trang / bấm menu
  useEffect(() => {
    try {
      history.replaceState(null, '', `#${nav.sec}`)
    } catch {
      /* bỏ qua */
    }
    if (nav.sec === nav.trang) window.scrollTo(0, 0)
    else requestAnimationFrame(() => document.getElementById(nav.sec)?.scrollIntoView({ behavior: 'smooth' }))
  }, [nav])

  const chonKy = (k: MaKy) => {
    if (k === maKy || !data) return
    setMaKy(k)
    setBangSP((b) => ({ ...b, trang: 1 }))
    setBangST((b) => ({ ...b, trang: 1 }))
    setDoiKy(true)
    window.clearTimeout(hen.current)
    hen.current = window.setTimeout(() => setDoiKy(false), 220)
  }
  const datTimSP = (v: string) => {
    setTimSP(v)
    setBangSP((b) => ({ ...b, trang: 1 }))
  }
  const datTimST = (v: string) => {
    setTimST(v)
    setBangST((b) => ({ ...b, trang: 1 }))
  }
  const dongMenu = useCallback(() => setMenu(false), [])
  const diToi = useCallback((trang: Trang, sec: string) => setNav({ trang, sec }), [])

  const loading = trangThai === 'dang-tai' || doiKy
  const kyNhanh: [MaKy, string][] = data?.dsKy ? data.dsKy.filter((k) => k.loai === 'nhanh').map((k) => [k.ma, k.ten]) : KY
  const kyKhac = (data?.dsKy ?? []).filter((k) => k.loai === 'khac' && data?.ky[k.ma])
  const dangKyKhac = kyKhac.some((k) => k.ma === maKy)
  const gio = new Date().getHours()
  const loiChao = gio < 11 ? 'Chào buổi sáng' : gio < 14 ? 'Chào buổi trưa' : gio < 18 ? 'Chào buổi chiều' : 'Chào buổi tối'
  const ky = data?.ky[maKy]
  const kyXem = useMemo(() => (ky ? kyLoc(ky, nhomLoc) : undefined), [ky, nhomLoc]) // theo bộ lọc nhóm hàng
  // số doanh thu lớn trên dải đầu trang
  const soDau = (() => {
    if (!ky || !kyXem || nav.trang === 'xu-huong') return null
    const tenKy = data?.dsKy?.find((k) => k.ma === maKy)?.ten ?? ky.ten
    const n = nav.trang === 'chuyen-sau' && nhomChon ? ky.nhom?.[nhomChon] : null
    if (nav.trang === 'chuyen-sau' && !n) return null
    const a = n ? n.kpi.doanhThu : kyXem.kpi.doanhThu
    const b = n ? n.kpiKyTruoc?.doanhThu : kyXem.kpiKyTruoc?.doanhThu
    const tenNhom = n ? nhomChon : nhomLoc
    return { a, g: b ? (a - b) / Math.abs(b) : null, nhan: `Doanh thu · ${tenKy}${tenNhom ? ` · ${tenNhom}` : ''}` }
  })()
  const khongCoDuLieu = trangThai === 'loi'
  const laSieuThi = nav.trang === 'sieu-thi'

  return (
    <div className="flex min-h-screen">
      <Sidebar open={menu} onClose={dongMenu} meta={data?.meta} sec={nav.sec} onNavigate={diToi} />
      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          onMenu={() => setMenu(true)}
          search={laSieuThi ? timST : timSP}
          onSearch={(v) => {
            if (laSieuThi) return datTimST(v)
            if (nav.trang !== 'tong-quan') diToi('tong-quan', 'san-pham')
            datTimSP(v)
          }}
          placeholder={laSieuThi ? 'Tìm siêu thị, mã, tỉnh…' : 'Tìm sản phẩm, mã, thương hiệu…'}
          onEnter={() => document.getElementById(laSieuThi ? 'ds-sieu-thi' : 'san-pham')?.scrollIntoView({ behavior: 'smooth' })}
          theme={theme}
          onToggleTheme={toggleTheme}
        />

        <main className="mx-auto flex w-full max-w-[1440px] flex-col gap-4 p-4 pb-8 sm:p-6">
          {/* đầu trang: dải gradient xanh đậm, lời chào, độ mới của số liệu, số doanh thu lớn */}
          <section
            id="tong-quan"
            className="dai-dau relative grid grid-cols-1 items-end gap-3.5 overflow-hidden rounded-2xl bg-[radial-gradient(120%_140%_at_100%_0%,#3a8dff_0%,rgba(58,141,255,0)_55%),linear-gradient(120deg,#0f2f5c_0%,#1a4f9a_55%,#2a78d6_100%)] px-5 py-[18px] text-white shadow-[0_10px_30px_-12px_rgba(16,47,92,.55)] after:pointer-events-none after:absolute after:-top-20 after:-right-16 after:size-64 after:rounded-full after:bg-[radial-gradient(circle,rgba(255,255,255,.14),transparent_70%)] after:content-[''] sm:grid-cols-[minmax(0,1fr)_auto]"
          >
            <div className="relative z-[1]">
              <div className="flex flex-wrap items-center gap-2 text-[12.5px] text-white/80">
                <span>{loiChao}</span>
                {data && (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-white/12 px-2.5 py-0.5 font-semibold text-white">
                    <i className="size-[7px] rounded-full bg-[#4ade80] shadow-[0_0_0_3px_rgba(74,222,128,.25)]" />
                    Số liệu đến hết {ngay(data.meta.ngayCuoi)}
                  </span>
                )}
              </div>
              <h1 className="mt-0.5 text-[19px] leading-tight font-bold tracking-tight sm:text-[23px]">
                {nav.trang === 'chuyen-sau' && dsNhom.length ? (
                  <>
                    Chuyên sâu:{' '}
                    <label
                      title="Bấm để chọn nhóm hàng khác"
                      className="relative ml-0.5 inline-flex items-center rounded-lg border border-dashed border-white/50 pr-1.5 pl-2 hover:border-white hover:bg-white/10 focus-within:ring-3 focus-within:ring-white/30"
                    >
                      <select
                        aria-label="Chọn nhóm hàng"
                        value={nhomChon ?? ''}
                        onChange={(e) => datNhomLoc(e.target.value)}
                        className="max-w-[68vw] cursor-pointer appearance-none truncate bg-transparent pr-6 outline-none"
                      >
                        {dsNhom.map((n) => (
                          <option key={n} value={n}>
                            {n}
                          </option>
                        ))}
                      </select>
                      <ChevronDown className="pointer-events-none absolute right-1.5 size-[18px] text-white" />
                    </label>
                  </>
                ) : (
                  TIEU_DE[nav.trang]
                )}
              </h1>
              <p className="mt-1 text-[13px] text-white/80">
                {nav.trang === 'xu-huong' ? (
                  xh ? (
                    <>
                      <Calendar className="mr-1 inline size-3.5 align-[-2px]" />
                      Toàn bộ dữ liệu: {ngayStr(xh.dau)} – {ngayStr(xh.cuoi)} · nhóm hàng: <b>{nhomLoc || 'Tất cả'}</b> · chọn năm để xem thứ trong tuần và bản đồ nhiệt
                    </>
                  ) : (
                    ' '
                  )
                ) : ky ? (
                  <>
                    <Calendar className="mr-1 inline size-3.5 align-[-2px]" />
                    {ngay(ky.tuNgay)} – {ngay(ky.denNgay)}
                    {ky.kyTruocTu && ` · so với cùng kỳ năm trước (${ngay(ky.kyTruocTu)} – ${ngay(ky.kyTruocDen)})`}
                    {nhomLoc && nav.trang !== 'chuyen-sau' && (
                      <>
                        {' · nhóm hàng: '}
                        <b>{nhomLoc}</b>
                      </>
                    )}
                  </>
                ) : khongCoDuLieu ? (
                  'Chưa có dữ liệu'
                ) : (
                  ' '
                )}
              </p>
            </div>
            {/* số doanh thu lớn của kỳ và nhóm hàng đang xem */}
            {soDau && !loading ? (
              <div className="relative z-[1] sm:text-right">
                <div className="text-xs font-medium text-white/75">{soDau.nhan}</div>
                <div className="num text-[30px] leading-tight font-bold tracking-tight sm:text-[36px]">
                  <SoDem v={soDau.a} fmt={tien} />
                </div>
                {soDau.g != null && (
                  <span className={cn('mt-1 inline-flex items-center gap-1 rounded-full bg-white/16 py-0.5 pr-2.5 pl-1.5 text-xs font-semibold', soDau.g >= 0 ? 'text-[#bbf7d0]' : 'text-[#fecaca]')}>
                    {soDau.g >= 0 ? <ArrowUpRight className="size-[13px]" /> : <ArrowDownRight className="size-[13px]" />}
                    {`${soDau.g > 0 ? '+' : ''}${nf(1).format(soDau.g * 100)}% so với cùng kỳ`}
                  </span>
                )}
              </div>
            ) : (
              <div />
            )}
            <div className="relative z-[1] flex w-full flex-wrap items-center gap-2 sm:col-span-2">
              {/* bộ lọc nhóm hàng dùng chung (trang Chuyên sâu chọn ở tiêu đề) */}
              {dsNhom.length > 0 && nav.trang !== 'chuyen-sau' && (
                <label className="inline-flex h-[38px] w-full items-center gap-1.5 rounded-[10px] border border-white/20 bg-white/12 pr-2 pl-2.5 text-[13px] text-white/80 focus-within:ring-3 focus-within:ring-white/30 sm:w-auto">
                  Nhóm hàng
                  <select
                    aria-label="Lọc theo nhóm hàng"
                    value={nhomLoc}
                    onChange={(e) => datNhomLoc(e.target.value)}
                    className="flex-1 cursor-pointer bg-transparent font-semibold text-white outline-none sm:max-w-[56vw] sm:flex-none"
                  >
                    <option value="">Tất cả</option>
                    {dsNhom.map((n) => (
                      <option key={n} value={n}>
                        {n}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {nav.trang === 'xu-huong' ? (
                xh && namChon != null && <Seg label="Chọn năm" value={namChon} onChange={setNam} options={xh.nam.map((y) => [y, `Năm ${y}`] as [number, string])} />
              ) : (
                <>
                  <Seg label="Khoảng thời gian" value={maKy} onChange={chonKy} options={kyNhanh} disabled={!data} />
                  {/* ô "Kỳ khác": tháng này, tháng trước, quý, cả năm… */}
                  {kyKhac.length > 0 && (
                    <label
                      className={cn(
                        'inline-flex h-[38px] w-full items-center gap-1.5 rounded-[10px] border border-white/20 bg-white/12 pr-2 pl-2.5 text-[13px] text-white/80 focus-within:ring-3 focus-within:ring-white/30 sm:w-auto',
                        dangKyKhac && 'border-white bg-white text-ink-2 [&_select]:text-[#0f2f5c]',
                      )}
                    >
                      Kỳ khác
                      <select
                        aria-label="Chọn kỳ khác"
                        value={dangKyKhac ? maKy : ''}
                        onChange={(e) => e.target.value && chonKy(e.target.value)}
                        className="flex-1 cursor-pointer bg-transparent font-semibold text-white outline-none sm:flex-none"
                      >
                        <option value="">Chọn…</option>
                        {kyKhac.map((k) => (
                          <option key={k.ma} value={k.ma}>
                            {k.ten}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                </>
              )}
            </div>
          </section>

          {data?.meta.duLieuMau && (
            <div className="flex items-center gap-2 rounded-[10px] border border-dashed border-axis bg-surface px-3 py-2 text-[13px] text-ink-2">
              <Info className="size-[18px] shrink-0" />
              <span>
                Đang hiển thị <b>dữ liệu mẫu</b>. Mọi tên và số liệu đều là giả, chỉ để minh họa.
              </span>
            </div>
          )}

          {/* key = trang: đổi trang thì các thẻ hiện dần (xem .trang-vao trong index.css) */}
          <div key={nav.trang} className="trang-vao flex flex-col gap-4">
          {khongCoDuLieu ? (
            <Card>
              <EmptyState
                title="Chưa có dữ liệu để hiển thị"
                description='Không tải được file public/data/du-lieu-mau.json. Chạy "npm run du-lieu-mau" để tạo dữ liệu mẫu rồi tải lại trang.'
              />
            </Card>
          ) : nav.trang === 'tong-quan' ? (
            <OverviewPage data={data ?? undefined} ky={kyXem} kyGoc={ky} maKy={maKy} nhomLoc={nhomLoc} loading={loading} search={timSP} onSearch={datTimSP} table={bangSP} onTable={setBangSP} />
          ) : nav.trang === 'sieu-thi' ? (
            <StoresPage data={data ?? undefined} ky={kyXem} loading={loading} search={timST} onSearch={datTimST} table={bangST} onTable={setBangST} />
          ) : nav.trang === 'xu-huong' ? (
            trangThai === 'dang-tai' ? null : <TrendsPage xh={xh} nam={namChon} />
          ) : (
            <CategoryPage
              data={data ?? undefined}
              ky={ky}
              nhom={nhomChon}
              loading={loading}
              search={timNH}
              onSearch={(v) => {
                setTimNH(v)
                setBangNH((b) => ({ ...b, trang: 1 }))
              }}
              table={bangNH}
              onTable={setBangNH}
            />
          )}
          </div>
        </main>
      </div>
    </div>
  )
}
