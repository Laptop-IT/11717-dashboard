// Tính toán dùng chung cho các trang (giống logic trong bản HTML)
import type { DuLieu, KyBaoCao, MucCoCau } from './types'

// ------------------------------------------------------------ bộ lọc nhóm hàng dùng chung
export type KyDaLoc = KyBaoCao & { loc: boolean; laLaptop: boolean; tongChung: number }

/** Số liệu của kỳ theo nhóm hàng đang lọc (nhom = '' → tất cả); cùng cấu trúc với kỳ gốc */
export function kyLoc(k: KyBaoCao, nhom: string): KyDaLoc {
  if (!nhom) return { ...k, loc: false, laLaptop: false, tongChung: k.kpi.doanhThu }
  const rong: MucCoCau[] = []
  const n = k.nhom?.[nhom]
  const laLaptop = nhom.toLowerCase() === 'laptop'
  const kpiRong = { doanhThu: 0, soLuong: 0, laiGop: 0, soDon: 0, tyLeLaiGop: null, tyLeTraGop: null, tyLeOnline: null, giaBanTB: null }
  return {
    ...k,
    kpi: n?.kpi ?? kpiRong,
    kpiKyTruoc: n?.kpiKyTruoc ?? null,
    chuoi: n?.chuoi ?? k.chuoi.map((d) => ({ ngay: d.ngay, doanhThu: 0, kyTruoc: d.kyTruoc == null ? null : 0 })),
    coCau: {
      ...(laLaptop ? k.coCau : { ...k.coCau, chip: rong, ram: rong, ai: rong, phanKhuc: rong, kichThuoc: rong }),
      nganh: rong,
      nhom: rong,
      thuongHieu: n?.thuongHieu ?? rong,
      khuVuc: n?.khuVuc ?? rong,
      kenh: n?.kenh ?? rong,
      thanhToan: n?.thanhToan ?? rong,
      khoangGia: n?.khoangGia ?? rong,
    },
    sanPham: k.sanPham.filter((d) => d[7] === nhom),
    sieuThi: n?.sieuThi ?? [],
    loc: true,
    laLaptop,
    tongChung: k.kpi.doanhThu,
  }
}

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

/** Khu vực → tỉnh/thành: cộng doanh thu các siêu thị theo tỉnh (theo nhóm hàng đang lọc) */
export function tinhTheoKhuVuc(data: DuLieu | undefined, ky: KyBaoCao | undefined) {
  const kq: Record<string, Record<string, MucCoCau & { soST: number }>> = {}
  if (!data || !ky) return {}
  for (const [ma, dt, sl, lg] of ky.sieuThi) {
    const i = data.cuaHang?.[ma]
    if (!i) continue
    const kv = i[2] || 'Chưa phân loại'
    const t = i[3] || 'Chưa rõ tỉnh'
    const x = ((kq[kv] ??= {})[t] ??= { ten: t, doanhThu: 0, soLuong: 0, laiGop: 0, soST: 0 })
    x.doanhThu += dt
    x.soLuong += sl
    x.laiGop += lg
    if (dt > 0) x.soST++
  }
  return Object.fromEntries(Object.entries(kq).map(([kv, m]) => [kv, Object.values(m).sort((a, b) => b.doanhThu - a.doanhThu)]))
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

/** nhom: lọc theo một nhóm hàng (để trống = tất cả) */
export function chuanBiXuHuong(data: DuLieu, nhom?: string): XuHuong | null {
  let nt = data.ngayTong
  if (!nt?.doanhThu?.length) return null
  const theoNhom = nhom ? data.ngayTheoNhom?.[nhom] : undefined
  if (theoNhom) nt = { tuNgay: nt.tuNgay, doanhThu: theoNhom.doanhThu, soLuong: theoNhom.soLuong }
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
