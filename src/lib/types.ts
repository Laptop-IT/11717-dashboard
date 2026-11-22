// Cấu trúc file JSON do scripts/xu_ly_du_lieu.py tạo ra (dùng chung cho bản React và bản HTML)

export type MaKy = '7d' | '30d' | '90d' | 'ytd' | '12m'

export interface Kpi {
  doanhThu: number
  soLuong: number
  laiGop: number
  tyLeLaiGop: number | null
  soDon: number
  tyLeTraGop: number | null
  tyLeOnline: number | null
}

export interface KpiLaptop {
  doanhThu: number
  soLuong: number
  laiGop: number
  giaBanTB: number | null
  tyLeAI: number | null
}

export interface MucCoCau {
  ten: string
  doanhThu: number
  soLuong: number
  laiGop: number
}

export interface DiemChuoi {
  ngay: string
  doanhThu: number
  kyTruoc: number | null
}

/** [mã, tên, ngành, thương hiệu, số lượng, doanh thu, lãi gộp, nhóm hàng] */
export type DongSanPham = [string, string, string, string, number, number, number, string]

export interface KpiNhom {
  doanhThu: number
  soLuong: number
  laiGop: number
  giaBanTB: number | null
  tyLeLaiGop: number | null
}
export interface ChiTietNhom {
  kpi: KpiNhom
  kpiKyTruoc: KpiNhom | null
  thuongHieu: MucCoCau[]
  kichThuoc: MucCoCau[]
}

/** [mã kho, doanh thu, số lượng, lãi gộp, doanh thu cùng kỳ (null nếu kỳ này không có số năm trước)] */
export type DongSieuThi = [string, number, number, number, number | null]

export type ChieuCoCau = 'nganh' | 'nhom' | 'thuongHieu' | 'khuVuc' | 'kenh' | 'thanhToan' | 'chip' | 'ram' | 'ai' | 'phanKhuc' | 'kichThuoc'

export interface KyBaoCao {
  ten: string
  tuNgay: string
  denNgay: string
  kyTruocTu: string | null
  kyTruocDen: string | null
  donVi: 'ngay' | 'thang'
  kpi: Kpi
  kpiKyTruoc: Kpi | null
  chuoi: DiemChuoi[]
  coCau: Record<ChieuCoCau, MucCoCau[]>
  sanPham: DongSanPham[]
  sieuThi: DongSieuThi[]
  laptop: KpiLaptop
  laptopKyTruoc: KpiLaptop | null
  /** chi tiết từng nhóm hàng */
  nhom: Record<string, ChiTietNhom>
}

export interface XuHuongThang {
  thang: string[]
  nhom: { ten: string; doanhThu: number[]; soLuong: number[] }[]
}

export interface DuLieu {
  meta: {
    phienBan: number
    duLieuMau: boolean
    taoLuc: string
    ngayDau: string
    ngayCuoi: string
    soDong: number
    nguon: string[]
  }
  ky: Record<MaKy, KyBaoCao>
  /** mã kho → [tên, loại shop, khu vực, tỉnh/TP] */
  cuaHang: Record<string, [string, string, string, string]>
  loaiShop: string[]
  ngayTong: { tuNgay: string; doanhThu: number[]; soLuong: number[] }
  laptopTheoThang: { ai: XuHuongThang; phanKhuc: XuHuongThang }
  /** nhóm hàng, xếp theo doanh thu 12 tháng gần nhất */
  danhSachNhom: string[]
  /** thương hiệu theo tháng của từng nhóm hàng */
  nhomTheoThang: Record<string, XuHuongThang>
}
