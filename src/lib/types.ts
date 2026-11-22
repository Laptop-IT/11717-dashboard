// Cấu trúc file JSON do scripts/xu_ly_du_lieu.py tạo ra (dùng chung cho bản React và bản HTML)

/** mã kỳ: 7d, 30d, 90d, ytd, 12m (nút bấm) và mtd, m-1, qtd, q-1, y2025… (ô "Kỳ khác") */
export type MaKy = string

export interface ChiSoThang {
  doanhThu: number[]
  laiGop: number[]
  soLuong: number[]
  soDon: number[]
  tyLeTraGop: (number | null)[]
  tyLeOnline: (number | null)[]
}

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
  /** doanh thu cùng kỳ năm trước (chỉ có ở thương hiệu theo nhóm hàng) */
  kyTruoc?: number
}

export interface DiemChuoi {
  ngay: string
  doanhThu: number
  kyTruoc: number | null
}

/** [mã, tên, ngành, thương hiệu, số lượng, doanh thu, lãi gộp, nhóm hàng] */
export type DongSanPham = [string, string, string, string, number, number, number, string]

export interface KpiNhom extends Kpi {
  giaBanTB: number | null
}
export interface ChiTietNhom {
  kpi: KpiNhom
  kpiKyTruoc: KpiNhom | null
  chuoi: DiemChuoi[]
  thuongHieu: MucCoCau[]
  kichThuoc: MucCoCau[]
  khuVuc: MucCoCau[]
  kenh: MucCoCau[]
  thanhToan: MucCoCau[]
  khoangGia?: MucCoCau[]
  sieuThi: DongSieuThi[]
}

/** [mã kho, doanh thu, số lượng, lãi gộp, doanh thu cùng kỳ (null nếu kỳ này không có số năm trước)] */
export type DongSieuThi = [string, number, number, number, number | null]

export type ChieuCoCau = 'nganh' | 'nhom' | 'thuongHieu' | 'khuVuc' | 'kenh' | 'thanhToan' | 'chip' | 'ram' | 'ai' | 'phanKhuc' | 'kichThuoc' | 'khoangGia'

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
    /** mục tiêu doanh thu năm: {năm: {"": tổng, "Laptop": …}} */
    mucTieu?: Record<string, Record<string, number>>
  }
  /** danh sách kỳ: loai "nhanh" = nút bấm, "khac" = ô "Kỳ khác" */
  dsKy?: { ma: string; ten: string; loai: 'nhanh' | 'khac' }[]
  ky: Record<MaKy, KyBaoCao>
  /** 12 tháng gần nhất (đủ tháng) cho biểu đồ nhỏ trong thẻ KPI */
  xuHuongKpi?: { thang: string[]; tatCa: ChiSoThang; nhom: Record<string, ChiSoThang> }
  /** mã kho → [tên, loại shop, khu vực, tỉnh/TP] */
  cuaHang: Record<string, [string, string, string, string]>
  loaiShop: string[]
  /** thứ tự các phân khúc giá (thấp → cao) */
  khoangGia?: string[]
  ngayTong: { tuNgay: string; doanhThu: number[]; soLuong: number[] }
  /** doanh thu / số lượng từng ngày của mỗi nhóm hàng (cùng ngày bắt đầu với ngayTong) */
  ngayTheoNhom?: Record<string, { doanhThu: number[]; soLuong: number[] }>
  laptopTheoThang: { ai: XuHuongThang; phanKhuc: XuHuongThang }
  /** nhóm hàng, xếp theo doanh thu 12 tháng gần nhất */
  danhSachNhom: string[]
  /** thương hiệu theo tháng của từng nhóm hàng */
  nhomTheoThang: Record<string, XuHuongThang>
}
