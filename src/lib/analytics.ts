// Tính toán dùng chung cho các trang (giống logic trong bản HTML)
import type { DuLieu, KyBaoCao } from './types'

export const sum = <T,>(arr: T[], f: (x: T) => number) => arr.reduce((s, x) => s + f(x), 0)

// ------------------------------------------------------------ siêu thị
export interface SieuThi {
  ma: string
  ten: string
  loai: string
  kv: string
  tinh: string
  dt: number
  sl: number
  lg: number
  truoc: number | null
  chenh: number | null
  pct: number | null
}

export function dsSieuThi(data: DuLieu, ky: KyBaoCao): SieuThi[] {
  return ky.sieuThi.map(([ma, dt, sl, lg, truoc]) => {
    const i = data.cuaHang?.[ma] ?? [ma, 'Chưa phân loại', '', '']
    return { ma, ten: i[0], loai: i[1], kv: i[2], tinh: i[3], dt, sl, lg, truoc, chenh: truoc == null ? null : dt - truoc, pct: truoc ? (dt - truoc) / Math.abs(truoc) : null }
  })
}

// ------------------------------------------------------------ xu hướng theo ngày
export interface NgayXH {
  y: number
  m: number // 0–11
  dd: number
  thu: number // 0 = Thứ Hai … 6 = Chủ Nhật
  dt: number
  sl: number
  ms: number
}
export interface XuHuong {
  ngay: NgayXH[]
  nam: number[]
  thang: Record<number, (number | null)[]>
  dau: NgayXH
  cuoi: NgayXH
}

export function chuanBiXuHuong(data: DuLieu): XuHuong | null {
  const nt = data.ngayTong
  if (!nt?.doanhThu?.length) return null
  const [a, b, c] = nt.tuNgay.split('-').map(Number)
  const goc = Date.UTC(a, b - 1, c)
  const ngay: NgayXH[] = []
  const thang: Record<number, (number | null)[]> = {}
  nt.doanhThu.forEach((dt, i) => {
    const ms = goc + i * 864e5
    const d = new Date(ms)
    const x: NgayXH = { y: d.getUTCFullYear(), m: d.getUTCMonth(), dd: d.getUTCDate(), thu: (d.getUTCDay() + 6) % 7, dt, sl: nt.soLuong[i], ms }
    ngay.push(x)
    const t = (thang[x.y] ??= Array(12).fill(null))
    t[x.m] = (t[x.m] ?? 0) + dt
  })
  const nam = Object.keys(thang).map(Number).sort((p, q) => p - q)
  return { ngay, nam, thang, dau: ngay[0], cuoi: ngay[ngay.length - 1] }
}

export const ngayStr = (x: NgayXH) => `${String(x.dd).padStart(2, '0')}/${String(x.m + 1).padStart(2, '0')}/${x.y}`
export const THU_T2 = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật']
export const THU_NGAN = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']

/** Tháng cuối của năm mới nhất chưa đủ ngày → trả về chỉ số tháng (0–11), ngược lại -1 */
export function thangChuaDu(xh: XuHuong) {
  const soNgay = new Date(Date.UTC(xh.cuoi.y, xh.cuoi.m + 1, 0)).getUTCDate()
  return xh.cuoi.dd < soNgay ? xh.cuoi.m : -1
}
