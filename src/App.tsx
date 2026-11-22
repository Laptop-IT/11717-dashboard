import { Calendar, ChevronDown, Info } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { TableState } from '@/components/data-table'
import { Header, NHOM_DIEU_HUONG, Sidebar, type Trang } from '@/components/layout'
import { Card, EmptyState } from '@/components/ui'
import { chuanBiXuHuong, ngayStr } from '@/lib/analytics'
import { ngay } from '@/lib/format'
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
    <div role="tablist" aria-label={label} className="inline-flex w-full rounded-[10px] border border-line bg-surface-2 p-[3px] sm:w-auto">
      {options.map(([k, ten]) => (
        <button
          key={k}
          role="tab"
          aria-selected={value === k}
          disabled={disabled}
          onClick={() => onChange(k)}
          className={cn(
            'flex-1 cursor-pointer rounded-[7px] px-0.5 py-1.5 text-[12.5px] font-medium whitespace-nowrap text-ink-2 hover:text-ink sm:flex-none sm:px-3 sm:text-sm',
            value === k && 'bg-surface text-ink shadow-[0_1px_2px_rgba(0,0,0,.12)]',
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
  const [nhom, setNhom] = useState<string | null>(null)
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

  const xh = useMemo(() => (data ? chuanBiXuHuong(data) : null), [data])
  const namChon = nam ?? (xh ? xh.nam[xh.nam.length - 1] : null)
  const dsNhom = data?.danhSachNhom ?? []
  const nhomChon = nhom ?? dsNhom.find((n) => n.toLowerCase() === 'laptop') ?? dsNhom[0] ?? null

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
  const ky = data?.ky[maKy]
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
          <section id="tong-quan" className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <h1 className="text-[19px] leading-tight font-semibold tracking-tight sm:text-[22px]">
                {nav.trang === 'chuyen-sau' && dsNhom.length ? (
                  <>
                    Chuyên sâu:{' '}
                    <label
                      title="Bấm để chọn nhóm hàng khác"
                      className="relative ml-0.5 inline-flex items-center rounded-lg border border-dashed border-axis pr-1.5 pl-2 hover:border-accent hover:bg-hover focus-within:border-accent focus-within:ring-3 focus-within:ring-accent/20"
                    >
                      <select
                        aria-label="Chọn nhóm hàng"
                        value={nhomChon ?? ''}
                        onChange={(e) => {
                          setNhom(e.target.value)
                          setBangNH((b) => ({ ...b, trang: 1 }))
                        }}
                        className="max-w-[68vw] cursor-pointer appearance-none truncate bg-transparent pr-6 outline-none"
                      >
                        {dsNhom.map((n) => (
                          <option key={n} value={n}>
                            {n}
                          </option>
                        ))}
                      </select>
                      <ChevronDown className="pointer-events-none absolute right-1.5 size-[18px] text-ink-2" />
                    </label>
                  </>
                ) : (
                  TIEU_DE[nav.trang]
                )}
              </h1>
              <p className="mt-1 text-[13px] text-ink-2">
                {nav.trang === 'xu-huong' ? (
                  xh ? (
                    <>
                      <Calendar className="mr-1 inline size-3.5 align-[-2px]" />
                      Toàn bộ dữ liệu: {ngayStr(xh.dau)} – {ngayStr(xh.cuoi)} · chọn năm để xem thứ trong tuần và bản đồ nhiệt
                    </>
                  ) : (
                    ' '
                  )
                ) : ky ? (
                  <>
                    <Calendar className="mr-1 inline size-3.5 align-[-2px]" />
                    {ngay(ky.tuNgay)} – {ngay(ky.denNgay)}
                    {ky.kyTruocTu && ` · so với cùng kỳ năm trước (${ngay(ky.kyTruocTu)} – ${ngay(ky.kyTruocDen)})`}
                  </>
                ) : khongCoDuLieu ? (
                  'Chưa có dữ liệu'
                ) : (
                  ' '
                )}
              </p>
            </div>
            {nav.trang === 'xu-huong' ? (
              xh && namChon != null && <Seg label="Chọn năm" value={namChon} onChange={setNam} options={xh.nam.map((y) => [y, `Năm ${y}`] as [number, string])} />
            ) : (
              <Seg label="Khoảng thời gian" value={maKy} onChange={chonKy} options={KY} disabled={!data} />
            )}
          </section>

          {data?.meta.duLieuMau && (
            <div className="flex items-center gap-2 rounded-[10px] border border-dashed border-axis bg-surface px-3 py-2 text-[13px] text-ink-2">
              <Info className="size-[18px] shrink-0" />
              <span>
                Đang hiển thị <b>dữ liệu mẫu</b>. Mọi tên và số liệu đều là giả, chỉ để minh họa.
              </span>
            </div>
          )}

          {khongCoDuLieu ? (
            <Card>
              <EmptyState
                title="Chưa có dữ liệu để hiển thị"
                description='Không tải được file public/data/du-lieu-mau.json. Chạy "npm run du-lieu-mau" để tạo dữ liệu mẫu rồi tải lại trang.'
              />
            </Card>
          ) : nav.trang === 'tong-quan' ? (
            <OverviewPage ky={ky} loading={loading} search={timSP} onSearch={datTimSP} table={bangSP} onTable={setBangSP} />
          ) : nav.trang === 'sieu-thi' ? (
            <StoresPage data={data ?? undefined} ky={ky} loading={loading} search={timST} onSearch={datTimST} table={bangST} onTable={setBangST} />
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
        </main>
      </div>
    </div>
  )
}
