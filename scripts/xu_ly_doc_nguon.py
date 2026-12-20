"""
Dashboard – phần ĐỌC NGUỒN: cột Excel/CSV, đọc ô (số, ngày, giờ, chữ, tỉnh), cộng gộp từng file (tong_hop_dong),
ghép thẳng từ file tháng + bảng tra (song song, đệm theo từng file), bộ nhớ đệm theo khóa file (PHIEN_BAN_BO_NHO_TAM).
Gọi từ xu_ly_du_lieu.py; DBOS và doi_chieu.py cũng dùng chu / doc_so / doc_ngay / doc_dong_excel / tong_hop_mot_file / khoa_file.
"""

import csv
import datetime as dt
import json
import os
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # chạy kèm -I vẫn import được ghep_du_lieu, theo_doi
import ghep_du_lieu  # noqa: E402  ghép file tháng + bảng tra (thay Power Query)
import theo_doi  # noqa: E402

PHIEN_BAN_BO_NHO_TAM = 22  # 14: tách "Vùng Online", siêu thị có thêm phần online; 15: gộp tên tỉnh cũ về 34 tỉnh mới; 16: hàng đã sử dụng tách mã sản phẩm riêng; 17: thông tin sản phẩm/siêu thị lấy theo ngày bán mới nhất; 19: thêm số theo giờ (so ô Hôm nay tạm); 20: số theo giờ tách theo hãng, thêm theo vùng; 22: chiều miền (vùng|tỉnh) và sản phẩm theo vùng, đơn online vào Vùng Online

COT = {
    "ma_sp": "Mã sản phẩm",
    "ten_sp": "Tên sản phẩm",
    "ngay": "Ngày xuất",
    "sl": "Số lượng",
    "gia_von": "Giá vốn",
    "hinh_thuc": "Hình thức xuất",
    "ma_don": "Mã yêu cầu xuất",
    "khu_vuc": "Khu vực trên BCNB",
    "nganh": "Ngành hàng",
    "nhom": "Nhóm hàng",
    "thuong_hieu": "Thương hiệu",
    "chip": "CHIP",
    "ram": "RAM",
    "ai": "CHI TIẾT.AI",
    "kenh": "Online offline.Online/Offline",
    "doanh_thu": "DOANH THU CUỐI",
    "ma_kho": "MÃ KHO",
    "kho_xuat": "Kho xuất",
    "loai_shop": "TTLT.NHÓM SIÊU THỊ",
    "tinh": "Tỉnh/TP",
    "phan_khuc": "SẢN PHẨM",
    "size": "SIZE",
    "gia_ban": "Giá bán",
}
# Cột không bắt buộc (file cũ / dữ liệu mẫu có thể không có): thiếu thì coi như trống
COT_TUY_CHON = {
    "vat": "VAT",                          # % thuế, vd. 8 hoặc 10
    "phan_khuc_ct": "CHI TIẾT.PHÂN KHÚC",  # Entry / Mid / Hi-End / Premium
    "card": "CARD",                        # card đồ họa laptop (trống = card tích hợp)
}

# Phân khúc giá theo giá bán 1 sản phẩm ĐÃ GỒM VAT (Giá bán × (1 + VAT%)), đơn vị đồng. Mã sản phẩm thay đổi nhanh nhưng khoảng giá thì ổn định.
KHOANG_GIA = [(2e6, "Dưới 2 tr"), (5e6, "2–5 tr"), (10e6, "5–10 tr"), (15e6, "10–15 tr"), (20e6, "15–20 tr"),
              (25e6, "20–25 tr"), (30e6, "25–30 tr"), (35e6, "30–35 tr"), (float("inf"), "Trên 35 tr")]


def khoang_gia(gia):
    for nguong, ten in KHOANG_GIA:
        if gia < nguong:
            return ten
    return KHOANG_GIA[-1][1]

# Các chiều phân tích, cộng theo (ngày, nhóm hàng, thương hiệu, giá trị) để trình duyệt lọc tự do.
# "laptop": chỉ tính trên dòng có Ngành hàng = Laptop. Cột None: tính riêng (khoảng giá, miền).
CHIEU = {
    "kv": {"cot": "khu_vuc", "laptop": False},
    "mien": {"cot": None, "laptop": False},  # "vùng|tỉnh": như chiều khu vực, tỉnh theo kho xuất
    "kenh": {"cot": "kenh", "laptop": False},
    "kg": {"cot": None, "laptop": False},
    "size": {"cot": "size", "laptop": False},
    "chip": {"cot": "chip", "laptop": True},
    "ram": {"cot": "ram", "laptop": True},
    "ai": {"cot": "ai", "laptop": True},
    "pk": {"cot": "phan_khuc", "laptop": True},
    "pkct": {"cot": "phan_khuc_ct", "laptop": True},
}
TACH_NHOM = "\t"
# Ngành "Đã sử dụng" (ghep_du_lieu.py): cùng mã sản phẩm với hàng mới nên tách khóa "mã|ĐSD" để bảng sản phẩm không lẫn hai loại
NGANH_DSD = "Đã sử dụng"
HAU_TO_DSD = "|ĐSD"
VUNG_ONLINE = theo_doi.VUNG_ONLINE
SO_NGAY_CHI_TIET = 180  # số ngày gần nhất giữ chi tiết từng ngày (cho 7/30 ngày, tháng đang dở và kỳ liền trước)


def in_ra(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- đọc file

def doc_so(v):
    if v is None or v == "":
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(" ", "")
    if not s:
        return 0.0
    # chấp nhận 1.234.567,89 hoặc 1,234,567.89 hoặc 1234567.89
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".") if s.count(",") == 1 and len(s.split(",")[1]) != 3 else s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def doc_ngay(v):
    if v is None or v == "":
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, (int, float)):  # số ngày kiểu Excel
        return (dt.datetime(1899, 12, 30) + dt.timedelta(days=float(v))).date()
    s = str(v).strip()[:19]
    for f in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y", "%d/%m/%Y %H:%M:%S", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def gio_cua(v):
    """Giờ (0–23) của ô Ngày xuất; None nếu ô chỉ có ngày."""
    if isinstance(v, dt.datetime):
        return v.hour
    s = str(v or "").strip()
    return int(s[11:13]) if len(s) >= 13 and s[10] in " T" and s[11:13].isdigit() else None


def chu(v):
    if v is None:
        return None
    s = " ".join(str(v).split())
    return s or None


# 34 tỉnh/thành sau sắp xếp (Nghị quyết 202/2025/QH15), viết đúng như cột Tỉnh/TP của file 2026.
TINH_MOI = {t.split(" ", 2)[-1] if t.startswith("Thành phố ") else t[5:]: t for t in (
    "Thành phố Hà Nội", "Thành phố Huế", "Thành phố Hải Phòng", "Thành phố Đà Nẵng", "Thành phố Hồ Chí Minh",
    "Thành phố Cần Thơ", "Thành phố Bắc Ninh", "Thành phố Quảng Ninh", "Thành phố Đồng Nai",
    "Tỉnh Cao Bằng", "Tỉnh Điện Biên", "Tỉnh Hà Tĩnh", "Tỉnh Lai Châu", "Tỉnh Lạng Sơn", "Tỉnh Nghệ An",
    "Tỉnh Thanh Hóa", "Tỉnh Sơn La", "Tỉnh Tuyên Quang", "Tỉnh Lào Cai", "Tỉnh Thái Nguyên", "Tỉnh Phú Thọ",
    "Tỉnh Hưng Yên", "Tỉnh Ninh Bình", "Tỉnh Quảng Trị", "Tỉnh Quảng Ngãi", "Tỉnh Gia Lai", "Tỉnh Khánh Hòa",
    "Tỉnh Lâm Đồng", "Tỉnh Đắk Lắk", "Tỉnh Tây Ninh", "Tỉnh Vĩnh Long", "Tỉnh Đồng Tháp", "Tỉnh Cà Mau",
    "Tỉnh An Giang")}
# Tỉnh cũ đã sáp nhập → tỉnh mới (file 2024–2025 còn tên cũ ở siêu thị đã đóng).
SAP_NHAP = {
    "Hà Giang": "Tuyên Quang", "Yên Bái": "Lào Cai", "Bắc Kạn": "Thái Nguyên", "Vĩnh Phúc": "Phú Thọ",
    "Hòa Bình": "Phú Thọ", "Bắc Giang": "Bắc Ninh", "Thái Bình": "Hưng Yên", "Hải Dương": "Hải Phòng",
    "Hà Nam": "Ninh Bình", "Nam Định": "Ninh Bình", "Quảng Bình": "Quảng Trị", "Quảng Nam": "Đà Nẵng",
    "Kon Tum": "Quảng Ngãi", "Bình Định": "Gia Lai", "Ninh Thuận": "Khánh Hòa", "Đắk Nông": "Lâm Đồng",
    "Bình Thuận": "Lâm Đồng", "Phú Yên": "Đắk Lắk", "Bà Rịa - Vũng Tàu": "Hồ Chí Minh", "Bình Dương": "Hồ Chí Minh",
    "Bình Phước": "Đồng Nai", "Long An": "Tây Ninh", "Sóc Trăng": "Cần Thơ", "Hậu Giang": "Cần Thơ",
    "Bến Tre": "Vĩnh Long", "Trà Vinh": "Vĩnh Long", "Tiền Giang": "Đồng Tháp", "Bạc Liêu": "Cà Mau",
    "Kiên Giang": "An Giang", "Thừa Thiên Huế": "Huế", "Thừa Thiên - Huế": "Huế",
}


def chuan_tinh(t):
    """Tên tỉnh cũ / thiếu tiền tố → tên 1 trong 34 tỉnh mới; tên lạ giữ nguyên."""
    if not t:
        return t
    goc = t.replace("Thành phố ", "", 1) if t.startswith("Thành phố ") else t[5:] if t.startswith("Tỉnh ") else t
    goc = goc.replace("TP. ", "").replace("Bà Rịa-Vũng Tàu", "Bà Rịa - Vũng Tàu")
    return TINH_MOI.get(SAP_NHAP.get(goc, goc), t)


def doc_dong_excel(duong_dan):
    import openpyxl  # chỉ cần khi có file Excel

    wb = openpyxl.load_workbook(duong_dan, read_only=True, data_only=True)
    try:
        ws = wb.worksheets[0]
        for dong in ws.iter_rows(values_only=True):
            yield dong
    finally:
        wb.close()


def doc_dong_csv(duong_dan):
    with open(duong_dan, newline="", encoding="utf-8-sig") as f:
        for dong in csv.reader(f):
            yield dong


def tong_hop_mot_file(duong_dan):
    """Đọc 1 file nguồn (file năm / CSV mẫu) và cộng gộp theo ngày."""
    ten = os.path.basename(duong_dan)
    doc = doc_dong_csv if ten.lower().endswith(".csv") else doc_dong_excel
    it = iter(doc(duong_dan))
    return tong_hop_dong(next(it), it, ten)


def tong_hop_dong(tieu_de, cac_dong, ten):
    """Cộng gộp theo ngày từ dòng tiêu đề + các dòng dữ liệu (đọc từ file hoặc ghép trong bộ nhớ).
    Trả về dict có thể lưu JSON. Kết quả chỉ phụ thuộc tập dòng, không phụ thuộc thứ tự dòng."""
    tieu_de = [chu(h) for h in tieu_de]
    vi_tri = {h: i for i, h in enumerate(tieu_de) if h}
    thieu = [ten_cot for ten_cot in COT.values() if ten_cot not in vi_tri]
    if thieu:
        raise ValueError(f"File {ten} thiếu cột: {', '.join(thieu)}")
    ix = {k: vi_tri[v] for k, v in COT.items()}
    ix.update({k: vi_tri.get(v) for k, v in COT_TUY_CHON.items()})
    lay = lambda dong, k: dong[ix[k]] if ix[k] is not None else None

    ngay_tong = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0, 0.0])  # dt, von, sl, dt_tra_gop, dt_online
    don_theo_ngay = defaultdict(set)
    # ngày -> "nhóm<TAB>thương hiệu" -> [dt, sl, dt trả góp, dt online] và mã đơn
    goc = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0, 0.0]))
    don_goc = defaultdict(lambda: defaultdict(set))
    # chiều -> ngày -> "nhóm<TAB>thương hiệu<TAB>giá trị" -> [dt, sl]
    chieu = {k: defaultdict(lambda: defaultdict(lambda: [0.0, 0.0])) for k in CHIEU}
    sp = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0]))
    sp_vung = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))  # ngày -> "vùng<TAB>mã" -> [dt, sl] (hitlist theo miền)
    # so ô Hôm nay tạm cùng giờ: ngày -> "nhóm<TAB>thương hiệu<TAB>giờ" -> [dt, sl]; gio_vung: ngày -> "vùng<TAB>giờ" -> [dt, sl]
    gio = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    gio_vung = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    ch = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0, 0.0, 0.0]))  # siêu thị theo ngày: dt, sl, von, dt online, sl online
    # thông tin sản phẩm / siêu thị: giữ bản của ngày bán mới nhất (xem chon_moi_nhat)
    thong_tin_sp, ngay_tt_sp, thong_tin_ch, ngay_tt_ch = {}, {}, {}, {}
    so_dong = 0
    bo_qua = 0
    bo_qua_khong_nhom = 0
    bat_dau = time.time()

    for dong in cac_dong:
        if dong is None or all(v is None or v == "" for v in dong):
            continue
        ngay = doc_ngay(dong[ix["ngay"]])
        if ngay is None:
            bo_qua += 1
            continue
        # Dòng không có Nhóm hàng (vd. trạm sạc Ecoflow): không tính vào dashboard
        if not chu(dong[ix["nhom"]]):
            bo_qua_khong_nhom += 1
            continue
        so_dong += 1
        d = ngay.isoformat()
        sl = doc_so(dong[ix["sl"]])
        dthu = doc_so(dong[ix["doanh_thu"]])
        von = doc_so(dong[ix["gia_von"]]) * sl
        hinh_thuc = (chu(dong[ix["hinh_thuc"]]) or "").lower()
        tra_gop = "trả góp" in hinh_thuc
        kenh = chu(dong[ix["kenh"]])
        if not kenh and "online" in hinh_thuc:  # vd. "3625 - Xuất bán hàng Online qua MWG Shop" để trống cột kênh
            kenh = "Online"
        la_online = bool(kenh) and kenh.lower() == "online"
        nganh = chu(dong[ix["nganh"]])

        t = ngay_tong[d]
        t[0] += dthu; t[1] += von; t[2] += sl
        if tra_gop:
            t[3] += dthu
        if la_online:
            t[4] += dthu
        nhom = chu(dong[ix["nhom"]]) or "Chưa phân loại"
        hang = chu(dong[ix["thuong_hieu"]]) or "Chưa phân loại"
        khoa_gb = nhom + TACH_NHOM + hang
        g = goc[d][khoa_gb]
        g[0] += dthu; g[1] += sl
        vung = VUNG_ONLINE if la_online else chu(dong[ix["khu_vuc"]]) or "Chưa phân loại"  # như chiều khu vực
        h = gio_cua(dong[ix["ngay"]])
        if h is not None:
            for gh in (gio[d][khoa_gb + TACH_NHOM + str(h)], gio_vung[d][vung + TACH_NHOM + str(h)]):
                gh[0] += dthu; gh[1] += sl
        if tra_gop:
            g[2] += dthu
        if la_online:
            g[3] += dthu
        if sl > 0:
            ma_don = chu(dong[ix["ma_don"]])
            if ma_don:
                don_theo_ngay[d].add(ma_don)
                don_goc[d][khoa_gb].add(ma_don)

        gia = doc_so(dong[ix["gia_ban"]]) or (abs(dthu / sl) if sl else 0)
        gia *= 1 + doc_so(lay(dong, "vat")) / 100  # phân khúc giá tính trên giá có VAT
        kg = khoang_gia(abs(gia))
        la_laptop = (nganh or "").lower() == "laptop"
        for k, cfg in CHIEU.items():
            if cfg["laptop"] and not la_laptop:
                continue
            if k == "kenh":
                gt = kenh or "Chưa phân loại"
            elif k == "kv" and la_online:
                gt = VUNG_ONLINE
            elif k == "mien":
                gt = vung + "|" + (chuan_tinh(chu(dong[ix["tinh"]])) or "Chưa phân loại")
            else:
                gt = kg if cfg["cot"] is None else (chu(lay(dong, cfg["cot"])) or "Chưa phân loại")
            c = chieu[k][d][khoa_gb + TACH_NHOM + gt]
            c[0] += dthu; c[1] += sl

        ma = (chu(dong[ix["ma_sp"]]) or "?") + (HAU_TO_DSD if nganh == NGANH_DSD else "")
        s = sp[d][ma]
        s[0] += dthu; s[1] += sl; s[2] += von
        s = sp_vung[d][vung + TACH_NHOM + ma]
        s[0] += dthu; s[1] += sl
        chon_moi_nhat(thong_tin_sp, ngay_tt_sp, ma, d,
                      [chu(dong[ix["ten_sp"]]) or ma, nganh or "", chu(dong[ix["thuong_hieu"]]) or "", nhom,
                       chu(dong[ix["phan_khuc"]]) or "", chu(lay(dong, "card")) or ""])

        ma_kho = chu(dong[ix["ma_kho"]]) or "?"
        c = ch[d][ma_kho + TACH_NHOM + nhom]  # siêu thị × nhóm hàng
        c[0] += dthu; c[1] += sl; c[2] += von
        if la_online:
            c[3] += dthu; c[4] += sl
        chon_moi_nhat(thong_tin_ch, ngay_tt_ch, ma_kho, d,
                      [chu(dong[ix["kho_xuat"]]) or ma_kho, chu(dong[ix["loai_shop"]]) or "Chưa phân loại",
                       chu(dong[ix["khu_vuc"]]) or "", chuan_tinh(chu(dong[ix["tinh"]])) or ""])

        if so_dong % 100000 == 0:
            in_ra(f"     … {so_dong:,} dòng ({time.time() - bat_dau:.0f} giây)")

    lam_tron = lambda arr: [round(x) for x in arr]
    return {
        "soDong": so_dong,
        "boQua": bo_qua,
        "boQuaKhongNhom": bo_qua_khong_nhom,
        "ngay": {d: lam_tron(v) + [len(don_theo_ngay[d])] for d, v in ngay_tong.items()},
        "goc": {d: {g: lam_tron(v) + [len(don_goc[d][g])] for g, v in m.items()} for d, m in goc.items()},
        "chieu": {k: {d: {g: lam_tron(v) for g, v in m.items()} for d, m in dm.items()} for k, dm in chieu.items()},
        "sanPham": {d: {ma: lam_tron(v) for ma, v in m.items()} for d, m in sp.items()},
        "sanPhamVung": {d: {k: lam_tron(v) for k, v in m.items()} for d, m in sp_vung.items()},
        "gio": {d: {k: lam_tron(v) for k, v in m.items()} for d, m in gio.items()},
        "gioVung": {d: {k: lam_tron(v) for k, v in m.items()} for d, m in gio_vung.items()},
        "thongTinSanPham": thong_tin_sp,
        "ngayThongTinSanPham": ngay_tt_sp,
        "cuaHang": {d: {ma: lam_tron(v) for ma, v in m.items()} for d, m in ch.items()},
        "thongTinCuaHang": thong_tin_ch,
        "ngayThongTinCuaHang": ngay_tt_ch,
    }


def chon_moi_nhat(thong_tin, ngay_tt, ma, ngay, gia_tri):
    """Giữ thông tin (tên, kho xuất…) của ngày bán mới nhất; cùng ngày thì lấy giá trị lớn hơn.
    Không phụ thuộc thứ tự dòng/file: ghép từ file tháng hay đọc file năm đều ra cùng một kết quả."""
    cu = ngay_tt.get(ma)
    if cu is None or (ngay, gia_tri) > (cu, thong_tin[ma]):
        thong_tin[ma] = gia_tri
        ngay_tt[ma] = ngay


# ---------------------------------------------------------------- ghép từ file tháng (thuMucTSKB)

def _tong_hop_file_thang(duong_dan):
    """Chạy ở tiến trình con: ghép 1 file tháng với bảng tra rồi cộng gộp luôn (không gửi dòng thô về)."""
    ra, _ = ghep_du_lieu.ghep_mot_file(duong_dan)
    th = tong_hop_dong(ghep_du_lieu.TIEU_DE, (r for nam in sorted(ra) for r in ra[nam]), os.path.basename(duong_dan))
    th["namCoDong"] = sorted(ra)
    return th


def doc_tu_file_thang(tskb, thu_muc_tam, so_tien_trinh=min(12, os.cpu_count() or 8)):  # 12 tiến trình: ~80 giây cả 36 file
    """Ghép thẳng từ file tháng + bảng tra trong bộ nhớ (không đọc file năm), đệm theo TỪNG file tháng.
    Bảng tra đổi (dấu vân tay) thì ghép lại hết."""
    files = ghep_du_lieu.cac_file_thang(tskb)
    if not files:
        raise FileNotFoundError(f"Không có file tháng nào trong {os.path.join(tskb, ghep_du_lieu.TM_THANG)}")
    os.makedirs(thu_muc_tam, exist_ok=True)
    cac_nam = ghep_du_lieu.nam_cua_file(files)
    chung = {"bangTra": ghep_du_lieu.van_tay_bang_tra(tskb), "namLay": cac_nam}
    ket_qua, can_doc = {}, []
    for f in files:
        khoa = {**khoa_file(f), **chung}
        cu = doc_bo_nho(os.path.join(thu_muc_tam, os.path.basename(f) + ".json"), khoa)
        if cu:
            ket_qua[f] = cu
        else:
            can_doc.append(f)
    if len(can_doc) < len(files):
        in_ra(f"  ✓ {len(files) - len(can_doc)} file tháng không đổi: dùng kết quả đã lưu")
    if can_doc:
        bat_dau = time.time()
        in_ra(f"  → Ghép {len(can_doc)} file tháng với bảng tra …")
        dm = ghep_du_lieu.doc_danh_muc_bao(tskb)
        try:
            for f, th in ghep_du_lieu.chay_song_song(_tong_hop_file_thang, can_doc, dm, cac_nam, so_tien_trinh):
                th["khoa"] = {**khoa_file(f), **chung}
                ghi_bo_nho(os.path.join(thu_muc_tam, os.path.basename(f) + ".json"), th)
                ket_qua[f] = th
                in_ra(f"  ✓ {os.path.basename(f)}: {th['soDong']:,} dòng")
        except PermissionError as e:
            raise PermissionError(f"Không mở được {e.filename}. Hãy đóng file này trong Excel rồi chạy lại.")
        in_ra(f"  ✓ Ghép xong sau {time.time() - bat_dau:.0f} giây")
    return [ket_qua[f] for f in files]


def doc_bo_nho(file_tam, khoa):
    """Kết quả đã lưu nếu khóa (tên, kích thước, giờ sửa, phiên bản…) còn khớp, không thì None."""
    try:
        with open(file_tam, encoding="utf-8") as fh:
            cu = json.load(fh)
        return cu if cu.get("khoa") == khoa else None
    except (OSError, ValueError):
        return None


def ghi_bo_nho(file_tam, th):
    with open(file_tam, "w", encoding="utf-8") as fh:
        json.dump(th, fh, ensure_ascii=False, separators=(",", ":"))


def khoa_file(duong_dan):
    st = os.stat(duong_dan)
    return {"ten": os.path.basename(duong_dan), "kichThuoc": st.st_size, "suaLuc": int(st.st_mtime), "phienBan": PHIEN_BAN_BO_NHO_TAM}


def doc_du_lieu(thu_muc_nguon, tskb, thu_muc_tam):
    """Có thuMucTSKB: ghép từ file tháng; không có (vd. dữ liệu mẫu): đọc các file trong thư mục nguồn."""
    return doc_tu_file_thang(tskb, thu_muc_tam) if tskb else doc_tat_ca(thu_muc_nguon, thu_muc_tam)


def doc_tat_ca(thu_muc_nguon, thu_muc_tam):
    if not os.path.isdir(thu_muc_nguon):
        raise FileNotFoundError(f"Không tìm thấy thư mục dữ liệu: {thu_muc_nguon}")
    os.makedirs(thu_muc_tam, exist_ok=True)
    files = sorted(
        f for f in os.listdir(thu_muc_nguon)
        if f.lower().endswith((".xlsx", ".xlsm", ".csv")) and not f.startswith("~$")
    )
    if not files:
        raise FileNotFoundError(f"Thư mục {thu_muc_nguon} không có file .xlsx / .csv nào")
    ket_qua = []
    for f in files:
        duong_dan = os.path.join(thu_muc_nguon, f)
        khoa = khoa_file(duong_dan)
        file_tam = os.path.join(thu_muc_tam, f + ".json")
        cu = doc_bo_nho(file_tam, khoa)
        if cu:
            in_ra(f"  ✓ {f}: không đổi, dùng kết quả đã lưu ({cu['soDong']:,} dòng)")
            ket_qua.append(cu)
            continue
        in_ra(f"  → Đang đọc {f} …")
        bat_dau = time.time()
        try:
            th = tong_hop_mot_file(duong_dan)
        except PermissionError:
            raise PermissionError(f"Không mở được {f}. Hãy đóng file này trong Excel rồi chạy lại.")
        th["khoa"] = khoa
        ghi_bo_nho(file_tam, th)
        in_ra(f"  ✓ {f}: {th['soDong']:,} dòng, {time.time() - bat_dau:.0f} giây")
        if th["boQuaKhongNhom"]:
            in_ra(f"    (bỏ qua {th['boQuaKhongNhom']:,} dòng không có Nhóm hàng)")
        ket_qua.append(th)
    return ket_qua
