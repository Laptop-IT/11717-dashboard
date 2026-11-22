import { CalendarDays, ChartColumn, ChartPie, LaptopMinimal, LayoutDashboard, MapPin, Menu, Moon, Package, Search, Store, Sun, TrendingUp, X } from 'lucide-react'
import { useEffect } from 'react'
import { IconButton, SearchInput } from '@/components/ui'
import { ngay } from '@/lib/format'
import type { DuLieu } from '@/lib/types'
import { cn } from '@/lib/utils'

export type Trang = 'tong-quan' | 'sieu-thi' | 'xu-huong' | 'chuyen-sau'

export const NHOM_DIEU_HUONG = [
  {
    ten: 'Báo cáo',
    muc: [
      { trang: 'tong-quan' as Trang, sec: 'tong-quan', ten: 'Tổng quan', icon: LayoutDashboard },
      { trang: 'tong-quan' as Trang, sec: 'doanh-thu', ten: 'Doanh thu', icon: TrendingUp },
      { trang: 'tong-quan' as Trang, sec: 'phan-bo', ten: 'Nhóm hàng & khu vực', icon: MapPin },
      { trang: 'tong-quan' as Trang, sec: 'co-cau', ten: 'Cơ cấu', icon: ChartPie },
      { trang: 'tong-quan' as Trang, sec: 'san-pham', ten: 'Sản phẩm', icon: Package },
    ],
  },
  {
    ten: 'Phân tích',
    muc: [
      { trang: 'sieu-thi' as Trang, sec: 'sieu-thi', ten: 'Siêu thị', icon: Store },
      { trang: 'xu-huong' as Trang, sec: 'xu-huong', ten: 'Xu hướng & mùa vụ', icon: CalendarDays },
      { trang: 'chuyen-sau' as Trang, sec: 'chuyen-sau', ten: 'Chuyên sâu nhóm hàng', icon: LaptopMinimal },
    ],
  },
]

export function Sidebar({ open, onClose, meta, sec, onNavigate }: { open: boolean; onClose: () => void; meta?: DuLieu['meta']; sec: string; onNavigate: (trang: Trang, sec: string) => void }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <>
      <aside
        aria-label="Điều hướng"
        className={cn(
          'fixed inset-y-0 left-0 z-50 flex w-[248px] shrink-0 flex-col bg-[linear-gradient(180deg,#112b4f_0%,#0b1e38_100%)] text-[#cfd9ea] transition-transform duration-200 motion-reduce:transition-none',
          'lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 lg:shadow-none',
          open ? 'translate-x-0 shadow-[0_0_40px_rgba(0,0,0,.2)]' : '-translate-x-full',
        )}
      >
        <div className="flex h-[60px] items-center gap-2.5 border-b border-white/10 px-[18px] font-semibold text-white">
          <div className="grid size-[30px] place-items-center rounded-[9px] bg-[linear-gradient(135deg,var(--s1),var(--s3))] text-white shadow-[0_2px_8px_color-mix(in_srgb,var(--s1)_35%,transparent)]">
            <ChartColumn className="size-[17px]" />
          </div>
          <div>
            Ngành Hàng Laptop-IT
            <small className="block text-xs leading-tight font-normal text-white/55">Báo cáo kinh doanh</small>
          </div>
          <IconButton className="ml-auto border-white/15 bg-white/10 text-white lg:hidden" onClick={onClose} aria-label="Đóng menu">
            <X className="size-[18px]" />
          </IconButton>
        </div>
        <nav className="flex flex-1 flex-col gap-0.5 overflow-auto p-3">
          {NHOM_DIEU_HUONG.map((nhom, i) => (
            <div key={nhom.ten} className={cn('flex flex-col gap-0.5', i > 0 && 'mt-2.5')}>
              <div className="px-2.5 pt-2 pb-1.5 text-[11px] font-semibold tracking-wider text-white/40 uppercase">{nhom.ten}</div>
              {nhom.muc.map(({ trang, sec: s, ten, icon: Icon }) => (
                <a
                  key={s}
                  href={`#${s}`}
                  onClick={(e) => {
                    e.preventDefault()
                    onNavigate(trang, s)
                    onClose()
                  }}
                  className={cn(
                    'relative flex items-center gap-2.5 rounded-lg px-2.5 py-2 font-medium text-white/75 hover:bg-white/[.07] hover:text-white',
                    sec === s && "bg-white/[.13] font-semibold text-white before:absolute before:top-[7px] before:bottom-[7px] before:-left-3 before:w-[3px] before:rounded-r before:bg-[#5aa2ff] before:content-['']",
                  )}
                >
                  <Icon className={cn('size-[18px]', sec === s ? 'text-[#8fc0ff]' : 'text-white/60')} />
                  {ten}
                </a>
              ))}
            </div>
          ))}
        </nav>
        <div className="flex flex-col gap-1.5 border-t border-white/10 px-[18px] py-3.5 text-xs text-white/55">
          <span className="inline-flex w-max items-center gap-1.5 rounded-full border border-white/15 bg-white/[.08] px-2 py-0.5 font-semibold text-white">
            <i className="size-1.5 rounded-full" style={{ background: meta && !meta.duLieuMau ? 'var(--s3)' : 'var(--s4)' }} />
            {!meta ? 'Chưa có dữ liệu' : meta.duLieuMau ? 'Dữ liệu mẫu' : 'Dữ liệu thật'}
          </span>
          {meta && (
            <>
              <span>Số liệu đến hết {ngay(meta.ngayCuoi)}</span>
              <span>Cập nhật lúc {meta.taoLuc.replace('T', ' ').slice(0, 16)}</span>
            </>
          )}
        </div>
      </aside>
      {open && <div className="fixed inset-0 z-40 bg-black/40 lg:hidden" onClick={onClose} />}
    </>
  )
}

export function Header({
  onMenu,
  search,
  onSearch,
  placeholder,
  onEnter,
  theme,
  onToggleTheme,
}: {
  onMenu: () => void
  search: string
  onSearch: (v: string) => void
  placeholder: string
  onEnter: () => void
  theme: 'light' | 'dark'
  onToggleTheme: () => void
}) {
  return (
    <header className="sticky top-0 z-30 flex h-[60px] items-center gap-2 border-b border-line bg-surface/90 px-4 backdrop-blur sm:gap-3 sm:px-6">
      <IconButton className="lg:hidden" onClick={onMenu} aria-label="Mở menu">
        <Menu className="size-[18px]" />
      </IconButton>
      <SearchInput
        icon={Search}
        className="max-w-[380px] flex-1"
        placeholder={placeholder}
        aria-label="Tìm kiếm"
        value={search}
        onChange={(e) => onSearch(e.target.value)}
        onKeyDown={(e) => e.key === 'Enter' && onEnter()}
      />
      <div className="flex-1" />
      <IconButton onClick={onToggleTheme} aria-label="Đổi giao diện sáng/tối" title="Đổi giao diện sáng/tối">
        {theme === 'dark' ? <Sun className="size-[18px]" /> : <Moon className="size-[18px]" />}
      </IconButton>
      <div className="grid size-[34px] shrink-0 place-items-center rounded-full border border-line bg-surface-2 text-xs font-semibold text-ink-2" title="Người xem">
        QL
      </div>
    </header>
  )
}
