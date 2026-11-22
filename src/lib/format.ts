// Định dạng số kiểu Việt Nam – giống hệt bản HTML

const nfCache = new Map<number, Intl.NumberFormat>()
export function nf(d: number) {
  let f = nfCache.get(d)
  if (!f) {
    f = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: d, minimumFractionDigits: 0 })
    nfCache.set(d, f)
  }
  return f
}

const soLe = (v: number) => {
  const a = Math.abs(v)
  return a >= 100 ? 0 : a >= 10 ? 1 : 2
}

/** 6027000000 → "6,03 tỷ"; 385000000 → "385 tr" */
export function tien(v: number | null | undefined) {
  if (v == null || Number.isNaN(v)) return '–'
  const a = Math.abs(v)
  if (a >= 1e9) return nf(soLe(v / 1e9)).format(v / 1e9) + ' tỷ'
  if (a >= 1e6) return nf(soLe(v / 1e6)).format(v / 1e6) + ' tr'
  return nf(0).format(v) + ' ₫'
}
export const tienDu = (v: number) => nf(0).format(Math.round(v)) + ' ₫'
export const so = (v: number | null | undefined) => (v == null ? '–' : nf(0).format(v))
export const pt = (r: number | null | undefined, d = 1) => (r == null ? '–' : nf(d).format(r * 100) + '%')

/** % thay đổi gọn: dưới 10% giữ 1 số lẻ; 10–999% bỏ số lẻ; từ +1.000% trở lên ghi "×N" (gấp N lần) */
export function ptDau(r: number | null | undefined) {
  if (r == null || !isFinite(r)) return '–'
  const p = r * 100
  if (p >= 1000) return '×' + nf(1 + r >= 10 ? 0 : 1).format(1 + r)
  return (p > 0 ? '+' : '') + nf(Math.abs(p) < 10 ? 1 : 0).format(p) + '%'
}

export function ngay(s: string | null | undefined) {
  if (!s) return ''
  const p = s.split('-')
  return p.length === 3 ? `${p[2]}/${p[1]}/${p[0]}` : `Tháng ${p[1]}/${p[0]}`
}
export function ngayNgan(s: string, donVi: 'ngay' | 'thang') {
  const p = s.split('-')
  return donVi === 'thang' ? `T${+p[1]}/${p[0].slice(2)}` : `${p[2]}/${p[1]}`
}
const THU = ['Chủ Nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy']
export function ngayDai(s: string, donVi: 'ngay' | 'thang') {
  if (donVi === 'thang') return ngay(s)
  const p = s.split('-')
  const d = new Date(+p[0], +p[1] - 1, +p[2])
  return `${THU[d.getDay()]}, ${ngay(s)}`
}

/** Bỏ dấu tiếng Việt để tìm kiếm không phân biệt dấu */
export const boDau = (s: string) =>
  String(s || '')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/đ/g, 'd')
    .replace(/Đ/g, 'D')
    .toLowerCase()
