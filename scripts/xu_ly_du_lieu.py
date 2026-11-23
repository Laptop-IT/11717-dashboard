"""
Chuyển dữ liệu bán hàng (Excel/CSV) thành số liệu tổng hợp cho dashboard.

Cách dùng:
  python scripts/xu_ly_du_lieu.py --cau-hinh cau-hinh.json
  python scripts/xu_ly_du_lieu.py --nguon du-lieu-mau --bo-nho-tam .bo-nho-tam-mau \
      --json-ra public/data/du-lieu-mau.json --html-ra demo/dashboard-mau.html --du-lieu-mau

Nguyên tắc an toàn:
  - Chỉ ĐỌC file nguồn, không sửa / di chuyển / sao chép.
  - Không đưa tên khách hàng, IMEI, mã đơn vào kết quả: chỉ có số liệu cộng gộp.
"""

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import time
from collections import defaultdict

PHIEN_BAN_BO_NHO_TAM = 8
THU_MUC_GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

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

# Phân khúc giá theo giá bán 1 sản phẩm (đồng). Mã sản phẩm thay đổi nhanh nhưng khoảng giá thì ổn định.
KHOANG_GIA = [(2e6, "Dưới 2 tr"), (5e6, "2–5 tr"), (10e6, "5–10 tr"), (15e6, "10–15 tr"), (20e6, "15–20 tr"),
              (25e6, "20–25 tr"), (30e6, "25–30 tr"), (35e6, "30–35 tr"), (float("inf"), "Trên 35 tr")]


def khoang_gia(gia):
    for nguong, ten in KHOANG_GIA:
        if gia < nguong:
            return ten
    return KHOANG_GIA[-1][1]

# Các chiều phân tích, cộng theo (ngày, nhóm hàng, thương hiệu, giá trị) để trình duyệt lọc tự do.
# "laptop": chỉ tính trên dòng có Ngành hàng = Laptop. Cột None: tính riêng (khoảng giá).
CHIEU = {
    "kv": {"cot": "khu_vuc", "laptop": False},
    "kenh": {"cot": "kenh", "laptop": False},
    "kg": {"cot": None, "laptop": False},
    "size": {"cot": "size", "laptop": False},
    "chip": {"cot": "chip", "laptop": True},
    "ram": {"cot": "ram", "laptop": True},
    "ai": {"cot": "ai", "laptop": True},
    "pk": {"cot": "phan_khuc", "laptop": True},
}
TACH_NHOM = "\t"
SO_NGAY_CHI_TIET = 180  # số ngày gần nhất giữ chi tiết từng ngày (cho 7/30/90 ngày và kỳ liền trước)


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


def chu(v):
    if v is None:
        return None
    s = " ".join(str(v).split())
    return s or None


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
    """Đọc 1 file nguồn và cộng gộp theo ngày. Trả về dict có thể lưu JSON."""
    ten = os.path.basename(duong_dan)
    doc = doc_dong_csv if ten.lower().endswith(".csv") else doc_dong_excel
    it = iter(doc(duong_dan))
    tieu_de = [chu(h) for h in next(it)]
    vi_tri = {h: i for i, h in enumerate(tieu_de) if h}
    thieu = [ten_cot for ten_cot in COT.values() if ten_cot not in vi_tri]
    if thieu:
        raise ValueError(f"File {ten} thiếu cột: {', '.join(thieu)}")
    ix = {k: vi_tri[v] for k, v in COT.items()}

    ngay_tong = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0, 0.0])  # dt, von, sl, dt_tra_gop, dt_online
    don_theo_ngay = defaultdict(set)
    # ngày -> "nhóm<TAB>thương hiệu" -> [dt, sl, dt trả góp, dt online] và mã đơn
    goc = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0, 0.0]))
    don_goc = defaultdict(lambda: defaultdict(set))
    # chiều -> ngày -> "nhóm<TAB>thương hiệu<TAB>giá trị" -> [dt, sl]
    chieu = {k: defaultdict(lambda: defaultdict(lambda: [0.0, 0.0])) for k in CHIEU}
    sp = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0]))
    thong_tin_sp = {}
    ch = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0]))  # siêu thị theo ngày
    thong_tin_ch = {}
    so_dong = 0
    bo_qua = 0
    bat_dau = time.time()

    for dong in it:
        if dong is None or all(v is None or v == "" for v in dong):
            continue
        ngay = doc_ngay(dong[ix["ngay"]])
        if ngay is None:
            bo_qua += 1
            continue
        so_dong += 1
        d = ngay.isoformat()
        sl = doc_so(dong[ix["sl"]])
        dthu = doc_so(dong[ix["doanh_thu"]])
        von = doc_so(dong[ix["gia_von"]]) * sl
        hinh_thuc = (chu(dong[ix["hinh_thuc"]]) or "").lower()
        tra_gop = "trả góp" in hinh_thuc
        kenh = chu(dong[ix["kenh"]])
        nganh = chu(dong[ix["nganh"]])

        t = ngay_tong[d]
        t[0] += dthu; t[1] += von; t[2] += sl
        if tra_gop:
            t[3] += dthu
        if kenh and kenh.lower() == "online":
            t[4] += dthu
        nhom = chu(dong[ix["nhom"]]) or "Chưa phân loại"
        hang = chu(dong[ix["thuong_hieu"]]) or "Chưa phân loại"
        khoa_gb = nhom + TACH_NHOM + hang
        g = goc[d][khoa_gb]
        g[0] += dthu; g[1] += sl
        if tra_gop:
            g[2] += dthu
        if kenh and kenh.lower() == "online":
            g[3] += dthu
        if sl > 0:
            ma_don = chu(dong[ix["ma_don"]])
            if ma_don:
                don_theo_ngay[d].add(ma_don)
                don_goc[d][khoa_gb].add(ma_don)

        gia = doc_so(dong[ix["gia_ban"]]) or (abs(dthu / sl) if sl else 0)
        kg = khoang_gia(abs(gia))
        la_laptop = (nganh or "").lower() == "laptop"
        for k, cfg in CHIEU.items():
            if cfg["laptop"] and not la_laptop:
                continue
            gt = kg if cfg["cot"] is None else (chu(dong[ix[cfg["cot"]]]) or "Chưa phân loại")
            c = chieu[k][d][khoa_gb + TACH_NHOM + gt]
            c[0] += dthu; c[1] += sl

        ma = chu(dong[ix["ma_sp"]]) or "?"
        s = sp[d][ma]
        s[0] += dthu; s[1] += sl; s[2] += von
        if ma not in thong_tin_sp:
            thong_tin_sp[ma] = [chu(dong[ix["ten_sp"]]) or ma, nganh or "", chu(dong[ix["thuong_hieu"]]) or "", nhom]

        ma_kho = chu(dong[ix["ma_kho"]]) or "?"
        c = ch[d][ma_kho + TACH_NHOM + nhom]  # siêu thị × nhóm hàng
        c[0] += dthu; c[1] += sl; c[2] += von
        if ma_kho not in thong_tin_ch:
            thong_tin_ch[ma_kho] = [chu(dong[ix["kho_xuat"]]) or ma_kho, chu(dong[ix["loai_shop"]]) or "Chưa phân loại",
                                    chu(dong[ix["khu_vuc"]]) or "", chu(dong[ix["tinh"]]) or ""]

        if so_dong % 100000 == 0:
            in_ra(f"     … {so_dong:,} dòng ({time.time() - bat_dau:.0f} giây)")

    lam_tron = lambda arr: [round(x) for x in arr]
    return {
        "soDong": so_dong,
        "boQua": bo_qua,
        "ngay": {d: lam_tron(v) + [len(don_theo_ngay[d])] for d, v in ngay_tong.items()},
        "goc": {d: {g: lam_tron(v) + [len(don_goc[d][g])] for g, v in m.items()} for d, m in goc.items()},
        "chieu": {k: {d: {g: lam_tron(v) for g, v in m.items()} for d, m in dm.items()} for k, dm in chieu.items()},
        "sanPham": {d: {ma: lam_tron(v) for ma, v in m.items()} for d, m in sp.items()},
        "thongTinSanPham": thong_tin_sp,
        "cuaHang": {d: {ma: lam_tron(v) for ma, v in m.items()} for d, m in ch.items()},
        "thongTinCuaHang": thong_tin_ch,
    }


def khoa_file(duong_dan):
    st = os.stat(duong_dan)
    return {"ten": os.path.basename(duong_dan), "kichThuoc": st.st_size, "suaLuc": int(st.st_mtime), "phienBan": PHIEN_BAN_BO_NHO_TAM}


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
        if os.path.exists(file_tam):
            try:
                with open(file_tam, encoding="utf-8") as fh:
                    cu = json.load(fh)
                if cu.get("khoa") == khoa:
                    in_ra(f"  ✓ {f}: không đổi, dùng kết quả đã lưu ({cu['soDong']:,} dòng)")
                    ket_qua.append(cu)
                    continue
            except (OSError, ValueError):
                pass
        in_ra(f"  → Đang đọc {f} …")
        bat_dau = time.time()
        try:
            th = tong_hop_mot_file(duong_dan)
        except PermissionError:
            raise PermissionError(f"Không mở được {f}. Hãy đóng file này trong Excel rồi chạy lại.")
        th["khoa"] = khoa
        with open(file_tam, "w", encoding="utf-8") as fh:
            json.dump(th, fh, ensure_ascii=False, separators=(",", ":"))
        in_ra(f"  ✓ {f}: {th['soDong']:,} dòng, {time.time() - bat_dau:.0f} giây")
        ket_qua.append(th)
    return ket_qua


# ---------------------------------------------------------------- tổng hợp
#
# Kết quả là các "khối số liệu" gọn để trình duyệt tự cộng theo mọi tổ hợp bộ lọc
# (nhiều nhóm hàng × nhiều hãng × kỳ bất kỳ). Tiền tính bằng NGHÌN ĐỒNG cho file nhỏ.
# Không có giá vốn / lãi gộp trong kết quả.

def cac_ngay(tu, den):
    d = tu
    while d <= den:
        yield d
        d += dt.timedelta(days=1)


def lui_mot_nam(d):
    try:
        return d.replace(year=d.year - 1)
    except ValueError:  # 29/02
        return d.replace(year=d.year - 1, day=28)


def cong_thang(d, so_thang):
    m = d.month - 1 + so_thang
    return dt.date(d.year + m // 12, m % 12 + 1, 1)


def ngay_cuoi_thang(d):
    return cong_thang(d, 1) - dt.timedelta(days=1)


def nghin(v):
    return int(round(v / 1000))


def chuan_hoa_loai_shop(info_ch):
    """'4.Shop loại D2' và '4.Shop Loại D2' -> 'Shop Loại D2'; trả về danh sách loại theo thứ tự số đầu."""
    hien_thi, thu_tu = {}, {}
    for ma, v in info_ch.items():
        goc = v[1]
        khoa = goc.casefold()
        if khoa not in hien_thi:
            m = re.match(r"^\s*(\d+)\s*\.\s*(.*)$", goc)
            hien_thi[khoa] = (m.group(2) if m else goc).strip() or goc
            thu_tu[hien_thi[khoa]] = int(m.group(1)) if m else 999
        v[1] = hien_thi[khoa]
    return sorted(thu_tu, key=lambda t: (thu_tu[t], t))


class TuDien:
    """Gộp tên chỉ khác hoa/thường, đánh số theo thứ tự xuất hiện."""

    def __init__(self):
        self.ten, self.vi_tri = [], {}

    def so(self, ten):
        k = ten.casefold()
        if k not in self.vi_tri:
            self.vi_tri[k] = len(self.ten)
            self.ten.append(ten)
        return self.vi_tri[k]


def gop(ds_tong_hop):
    """Cộng các file nguồn. Khóa dạng chuỗi được đổi sang số thứ tự (TuDien)."""
    nhom, hang, gia_tri = TuDien(), TuDien(), {k: TuDien() for k in CHIEU}
    gb = {}  # (nhóm, hãng) -> số thứ tự cặp

    def so_gb(khoa):
        n, _, h = khoa.partition(TACH_NHOM)
        cap = (nhom.so(n), hang.so(h))
        if cap not in gb:
            gb[cap] = len(gb)
        return gb[cap]

    ngay = defaultdict(lambda: [0] * 6)
    goc = defaultdict(lambda: defaultdict(lambda: [0] * 5))       # ngày -> gb -> [dt, sl, tg, ol, đơn]
    chieu = {k: defaultdict(lambda: defaultdict(lambda: [0, 0])) for k in CHIEU}  # chiều -> ngày -> (gb, giá trị) -> [dt, sl]
    sp = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    info = {}
    ch = defaultdict(lambda: defaultdict(lambda: [0, 0]))         # ngày -> (mã kho, số nhóm) -> [dt, sl]
    info_ch = {}
    so_dong = 0
    for th in ds_tong_hop:
        so_dong += th["soDong"]
        for d, v in th["ngay"].items():
            a = ngay[d]
            for i in range(6):
                a[i] += v[i]
        for d, m in th["goc"].items():
            for khoa, v in m.items():
                a = goc[d][so_gb(khoa)]
                for i in range(5):
                    a[i] += v[i]
        for k, dm in th["chieu"].items():
            if k not in chieu:
                continue
            for d, m in dm.items():
                for khoa, v in m.items():
                    n, h, gt = khoa.split(TACH_NHOM, 2)
                    a = chieu[k][d][(so_gb(n + TACH_NHOM + h), gia_tri[k].so(gt))]
                    a[0] += v[0]; a[1] += v[1]
        for d, m in th["sanPham"].items():
            for ma, v in m.items():
                a = sp[d][ma]
                a[0] += v[0]; a[1] += v[1]
        info.update(th["thongTinSanPham"])
        for d, m in th["cuaHang"].items():
            for khoa, v in m.items():
                ma, _, n = khoa.partition(TACH_NHOM)  # "mã kho<TAB>nhóm hàng"
                a = ch[d][(ma, nhom.so(n))]
                a[0] += v[0]; a[1] += v[1]
        info_ch.update(th["thongTinCuaHang"])  # file mới hơn ghi đè thông tin cũ
    return dict(ngay=ngay, goc=goc, chieu=chieu, sp=sp, info=info, ch=ch, info_ch=info_ch, so_dong=so_dong,
                nhom=nhom, hang=hang, gia_tri=gia_tri, gb=gb)


def chuan_hoa_muc_tieu(muc_tieu, la_du_lieu_mau, dt_nhom_nam_truoc, cuoi):
    """{năm: {"": tổng, nhóm: số}}. Dữ liệu mẫu: tự đặt mục tiêu giả = năm trước × 1,12."""
    kq = {}
    for nam, v in (muc_tieu or {}).items():
        if isinstance(v, (int, float)):
            kq[str(nam)] = {"": float(v)}
        elif isinstance(v, dict):
            kq[str(nam)] = {("" if k in ("Tất cả", "", "tatCa") else k): float(x) for k, x in v.items() if isinstance(x, (int, float))}
    if la_du_lieu_mau and not kq:
        nam = {"": round(sum(dt_nhom_nam_truoc.values()) * 1.12, -6)}
        for n, v in dt_nhom_nam_truoc.items():
            if v > 0:
                nam[n] = round(v * 1.12, -6)
        kq[str(cuoi.year)] = nam
    return kq


def xay_dung_du_lieu(ds_tong_hop, la_du_lieu_mau, ten_nguon, muc_tieu=None):
    G = gop(ds_tong_hop)
    ngay = G["ngay"]
    if not ngay:
        raise ValueError("Không có dòng dữ liệu hợp lệ nào (kiểm tra cột 'Ngày xuất').")
    cac_ngay_co = sorted(ngay)
    dau = dt.date.fromisoformat(cac_ngay_co[0])
    cuoi = dt.date.fromisoformat(cac_ngay_co[-1])
    so_ngay = (cuoi - dau).days + 1
    thang0 = dau.year * 12 + dau.month - 1
    so_thang = cuoi.year * 12 + cuoi.month - thang0
    chi_so_ngay = lambda ds: (dt.date.fromisoformat(ds) - dau).days
    chi_so_thang = lambda ds: int(ds[:4]) * 12 + int(ds[5:7]) - 1 - thang0

    # Những ngày giữ chi tiết từng ngày: 180 ngày gần nhất + 90 ngày cùng kỳ năm trước.
    # Ngoài các ngày này, trình duyệt dùng số theo tháng (bộ lọc Tháng/Năm luôn là tháng trọn vẹn).
    gan = (cuoi - dt.timedelta(days=SO_NGAY_CHI_TIET - 1), cuoi)
    nam_truoc = (lui_mot_nam(cuoi) - dt.timedelta(days=89), lui_mot_nam(cuoi))
    chi_tiet = lambda d: gan[0] <= d <= gan[1] or nam_truoc[0] <= d <= nam_truoc[1]

    nhom, hang, gb = G["nhom"], G["hang"], G["gb"]
    ds_gb = sorted(gb, key=lambda c: gb[c])  # theo số thứ tự

    # thứ tự hiển thị: nhóm theo doanh thu 12 tháng gần nhất, hãng theo tổng doanh thu
    dt_nhom, dt_hang, dt_nhom_nt = defaultdict(float), defaultdict(float), defaultdict(float)
    tu_12t = cuoi - dt.timedelta(days=364)
    for d, m in G["goc"].items():
        dd = dt.date.fromisoformat(d)
        for g, v in m.items():
            n, h = ds_gb[g]
            dt_hang[h] += v[0]
            if dd >= tu_12t:
                dt_nhom[n] += v[0]
            if dd.year == cuoi.year - 1:
                dt_nhom_nt[nhom.ten[n]] += v[0]
    thu_tu_nhom = sorted(range(len(nhom.ten)), key=lambda i: (-dt_nhom[i], nhom.ten[i]))
    thu_tu_hang = sorted(range(len(hang.ten)), key=lambda i: (-dt_hang[i], hang.ten[i]))
    moi_nhom = {cu: moi for moi, cu in enumerate(thu_tu_nhom)}
    moi_hang = {cu: moi for moi, cu in enumerate(thu_tu_hang)}
    cap = [[moi_nhom[n], moi_hang[h]] for n, h in ds_gb]

    # ---- khối gốc: từng ngày × (nhóm, hãng)
    C = {"d": [], "g": [], "dt": [], "sl": [], "tg": [], "ol": [], "don": []}
    for d in sorted(G["goc"]):
        di = chi_so_ngay(d)
        for g, v in sorted(G["goc"][d].items()):
            if not (v[0] or v[1]):
                continue
            C["d"].append(di); C["g"].append(g); C["dt"].append(nghin(v[0])); C["sl"].append(round(v[1]))
            C["tg"].append(nghin(v[2])); C["ol"].append(nghin(v[3])); C["don"].append(v[4])

    def khoi_lai(theo_ngay, lay_khoa, so_cot):
        """{ngày: {khóa: [số…]}} -> {"M": theo tháng, "N": từng ngày trong các ngày chi tiết}."""
        thang = defaultdict(lambda: [0] * so_cot)
        M, N = defaultdict(list), defaultdict(list)
        for d, m in theo_ngay.items():
            mi, chi = chi_so_thang(d), chi_tiet(dt.date.fromisoformat(d))
            di = chi_so_ngay(d)
            for khoa, v in m.items():
                a = thang[(mi,) + lay_khoa(khoa)]
                for i in range(so_cot):
                    a[i] += v[i]
                if chi and (v[0] or v[1]):
                    for ten, x in zip(("d",) + COT_KHOA, (di,) + lay_khoa(khoa) + tuple(v[:so_cot])):
                        N[ten].append(x)
        for khoa in sorted(thang):
            v = thang[khoa]
            if not (v[0] or v[1]):
                continue
            for ten, x in zip(("m",) + COT_KHOA, khoa + tuple(v)):
                M[ten].append(x)
        return {"M": dict(M), "N": dict(N)}

    # ---- các chiều: (nhóm, hãng, giá trị)
    D = {}
    for k in CHIEU:
        COT_KHOA = ("g", "v", "dt", "sl")
        dl = {d: {kh: [nghin(v[0]), round(v[1])] for kh, v in m.items()} for d, m in G["chieu"][k].items()}
        D[k] = khoi_lai(dl, lambda kh: kh, 2)

    # ---- sản phẩm
    info = G["info"]
    ma_sp = sorted({ma for m in G["sp"].values() for ma in m})
    so_sp = {ma: i for i, ma in enumerate(ma_sp)}
    COT_KHOA = ("p", "dt", "sl")
    P = khoi_lai({d: {ma: [nghin(v[0]), round(v[1])] for ma, v in m.items()} for d, m in G["sp"].items()},
                 lambda ma: (so_sp[ma],), 2)
    nganh_nhom = defaultdict(lambda: defaultdict(float))
    ds_sp = []
    for ma in ma_sp:
        i = info.get(ma, [ma, "", "", "Chưa phân loại"])
        n_cu = nhom.vi_tri.get((i[3] if len(i) > 3 else "Chưa phân loại").casefold())
        h_cu = hang.vi_tri.get((i[2] or "Chưa phân loại").casefold())
        ds_sp.append([ma, i[0], moi_nhom.get(n_cu, -1), moi_hang.get(h_cu, -1)])
        if n_cu is not None and i[1]:
            nganh_nhom[moi_nhom[n_cu]][i[1]] += 1

    # ---- siêu thị: theo tháng + một số khoảng ngày tính sẵn (7/30/90 ngày, phần tháng cuối của năm trước)
    info_ch = G["info_ch"]
    loai_shop = chuan_hoa_loai_shop(info_ch)
    ma_kho = sorted({k[0] for m in G["ch"].values() for k in m})
    so_kho = {ma: i for i, ma in enumerate(ma_kho)}

    def gom_st(cac_d):
        kq = defaultdict(lambda: defaultdict(lambda: [0, 0]))
        for d in cac_d:
            for (ma, n), v in G["ch"].get(d, {}).items():
                a = kq[moi_nhom[n]][so_kho[ma]]
                a[0] += v[0]; a[1] += v[1]
        return {str(n): [[s, nghin(v[0]), round(v[1])] for s, v in sorted(m.items()) if v[0] or v[1]] for n, m in kq.items()}

    st_thang = defaultdict(list)
    for d in G["ch"]:
        st_thang[chi_so_thang(d)].append(d)
    ST = {"M": {str(mi): gom_st(ds) for mi, ds in sorted(st_thang.items())}, "R": []}
    khoang = []
    for n_ngay in (7, 30, 90):
        tu = cuoi - dt.timedelta(days=n_ngay - 1)
        khoang += [(tu, cuoi), (lui_mot_nam(tu), lui_mot_nam(cuoi))]
    khoang.append((lui_mot_nam(cuoi).replace(day=1), lui_mot_nam(cuoi)))  # phần đầu tháng cuối, năm trước
    for tu, den in khoang:
        if tu < dau:
            continue
        ST["R"].append({"tu": (tu - dau).days, "den": (den - dau).days,
                        "n": gom_st([x.isoformat() for x in cac_ngay(tu, den)])})

    don_ngay = [0] * so_ngay
    for d, v in ngay.items():
        don_ngay[chi_so_ngay(d)] = v[5]

    ten_nhom = [nhom.ten[i] for i in thu_tu_nhom]
    return {
        "meta": {
            "phienBan": 2,
            "duLieuMau": bool(la_du_lieu_mau),
            "taoLuc": dt.datetime.now().replace(microsecond=0).isoformat(),
            "ngayDau": dau.isoformat(),
            "ngayCuoi": cuoi.isoformat(),
            "soDong": G["so_dong"],
            "nguon": ten_nguon,
            "donVi": 1000,  # tiền trong các khối tính bằng nghìn đồng
            "chiTiet": [[(gan[0] - dau).days, (gan[1] - dau).days], [(nam_truoc[0] - dau).days, (nam_truoc[1] - dau).days]],
            # mục tiêu doanh thu năm: {năm: {"": tổng, "Laptop": ...}} (nhập trong cau-hinh.json)
            "mucTieu": chuan_hoa_muc_tieu(muc_tieu, la_du_lieu_mau, dt_nhom_nt, cuoi),
        },
        "dm": {
            "nhom": ten_nhom,
            "hang": [hang.ten[i] for i in thu_tu_hang],
            "gb": cap,
            "nganh": [max(nganh_nhom[i], key=nganh_nhom[i].get) if nganh_nhom.get(i) else "Khác" for i in range(len(ten_nhom))],
            **{k: G["gia_tri"][k].ten for k in CHIEU},
            "kgThuTu": [t for _, t in KHOANG_GIA],
        },
        "C": C,
        "D": D,
        "P": P,
        "sp": ds_sp,
        "ST": ST,
        # siêu thị: [mã, tên, loại shop, khu vực, tỉnh/TP]
        "kho": [[ma] + list(info_ch.get(ma, [ma, "Chưa phân loại", "", ""]))[:4] for ma in ma_kho],
        "loaiShop": loai_shop,
        "donNgay": don_ngay,
    }


# ---------------------------------------------------------------- ghi kết quả

def tao_html(du_lieu, file_mau):
    with open(file_mau, encoding="utf-8") as f:
        mau = f.read()
    cho_trong = '<script id="du-lieu" type="application/json">null</script>'
    if cho_trong not in mau:
        raise ValueError(f"Không tìm thấy chỗ chèn dữ liệu trong {file_mau}")
    js = json.dumps(du_lieu, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = mau.replace(cho_trong, f'<script id="du-lieu" type="application/json">{js}</script>')
    if not du_lieu["meta"]["duLieuMau"]:
        html = html.replace("<title>Ngành Hàng Laptop-IT – Báo cáo kinh doanh</title>", "<title>Ngành Hàng Laptop-IT – Báo cáo kinh doanh (nội bộ)</title>")
    return html


def ghi_html(du_lieu, file_mau, file_ra):
    ghi_an_toan(file_ra, tao_html(du_lieu, file_mau))


def ghi_an_toan(file_ra, noi_dung):
    os.makedirs(os.path.dirname(os.path.abspath(file_ra)), exist_ok=True)
    tam = file_ra + ".tam"
    with open(tam, "w", encoding="utf-8", newline="\n") as f:
        f.write(noi_dung)
    os.replace(tam, file_ra)


TRINH_DUYET = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]


def xuat_pdf(file_html, file_pdf):
    """Dùng Edge/Chrome có sẵn trên máy (chế độ chạy ngầm) để in file HTML ra PDF. Trả về True nếu thành công."""
    import pathlib
    import subprocess
    import tempfile

    exe = next((p for p in TRINH_DUYET if os.path.exists(p)), None)
    if not exe:
        in_ra("   (Bỏ qua PDF: không tìm thấy Microsoft Edge hoặc Google Chrome trên máy)")
        return False
    url = pathlib.Path(os.path.abspath(file_html)).as_uri() + "#ban-in"
    file_pdf = os.path.abspath(file_pdf)
    tam = file_pdf + ".tam.pdf"
    with tempfile.TemporaryDirectory() as ho_so:  # hồ sơ trình duyệt tạm, không đụng tới Edge đang mở
        lenh = [exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                f"--user-data-dir={ho_so}", "--window-size=1060,1500", "--virtual-time-budget=15000",
                "--no-pdf-header-footer", f"--print-to-pdf={tam}", url]
        try:
            subprocess.run(lenh, capture_output=True, timeout=180)
        except subprocess.TimeoutExpired:
            in_ra("   (Tạo PDF quá lâu, bỏ qua)")
            return False
    if not os.path.exists(tam) or os.path.getsize(tam) < 10_000:
        in_ra("   (Không tạo được PDF)")
        if os.path.exists(tam):
            os.remove(tam)
        return False
    try:
        os.replace(tam, file_pdf)
    except PermissionError:
        in_ra(f"   (Không ghi đè được {file_pdf}: hãy đóng file PDF đang mở rồi chạy lại)")
        os.remove(tam)
        return False
    return True


def ban_tren_may(file_html):
    """Bản KHÔNG khóa để xem trên máy này (link localhost). Không gửi file này cho ai."""
    # nằm trong _bo-nho-tam để thư mục chính chỉ còn các file gửi đi
    return os.path.join(os.path.dirname(os.path.abspath(file_html)), "_bo-nho-tam", "xem-tren-may.html")


def ghi_ban_co_khoa(du_lieu, a, nguoi_xem, mat_khau_pdf=None):
    """Có danh sách người xem: HTML gửi đi được khóa theo ID + mật khẩu từng người.
    PDF: có mat_khau_pdf thì một file chung khóa bằng mật khẩu đó, không thì mỗi người một file."""
    import glob
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # chạy bằng python -I
    import khoa_du_lieu as kd

    kd.kiem_tra_danh_sach(nguoi_xem)
    html = tao_html(du_lieu, a.mau_html)
    mo = ban_tren_may(a.html_ra)
    for cu in ("_xem-tren-may.html", "_xem-tren-may.pdf"):  # vị trí cũ (bản trước), bỏ đi cho khỏi gửi nhầm
        cu = os.path.join(os.path.dirname(os.path.abspath(a.html_ra)), cu)
        if os.path.exists(cu):
            os.remove(cu)
    ghi_an_toan(mo, html)
    ghi_an_toan(a.html_ra, kd.khoa_html(html, nguoi_xem))
    in_ra(f"   HTML có khóa (gửi đi): {a.html_ra}  – {len(nguoi_xem)} người xem")
    in_ra(f"   HTML xem trên máy:     {mo}  (KHÔNG gửi file này)")
    if not a.pdf_ra:
        return
    pdf_mo = os.path.splitext(mo)[0] + ".pdf"
    if not xuat_pdf(mo, pdf_mo):
        return
    thu_muc_pdf = os.path.join(os.path.dirname(os.path.abspath(a.pdf_ra)), "PDF từng người")
    goc = os.path.splitext(os.path.basename(a.pdf_ra))[0]
    if mat_khau_pdf:
        if len(str(mat_khau_pdf)) < 6:
            raise ValueError("cau-hinh.json: 'matKhauPdf' phải có ít nhất 6 ký tự")
        kd.khoa_pdf(pdf_mo, a.pdf_ra, str(mat_khau_pdf))
        # bỏ các PDF từng người của cách cũ để khỏi gửi nhầm
        for f in glob.glob(os.path.join(thu_muc_pdf, f"{goc} - *.pdf")):
            os.remove(f)
        if os.path.isdir(thu_muc_pdf) and not os.listdir(thu_muc_pdf):
            try:
                os.rmdir(thu_muc_pdf)
            except OSError:
                pass  # thư mục đang mở trong File Explorer: để lại thư mục rỗng cũng không sao
        in_ra(f"   PDF có khóa (gửi đi): {a.pdf_ra}  (một file chung, mật khẩu PDF chung)")
        return
    # bản PDF chung cùng tên file gửi đi (không khóa hoặc khóa chung cũ): xóa để khỏi gửi nhầm
    if os.path.exists(a.pdf_ra):
        os.remove(a.pdf_ra)
    os.makedirs(thu_muc_pdf, exist_ok=True)
    con_dung = set()
    for i, mk in nguoi_xem.items():
        f = os.path.join(thu_muc_pdf, f"{goc} - {kd.ten_file_an_toan(i)}.pdf")
        kd.khoa_pdf(pdf_mo, f, mk)
        con_dung.add(os.path.normcase(f))
    for f in glob.glob(os.path.join(thu_muc_pdf, f"{goc} - *.pdf")):
        if os.path.normcase(f) not in con_dung:
            os.remove(f)  # người đã bị xóa khỏi danh sách
    in_ra(f"   PDF có khóa: {thu_muc_pdf}  (mỗi người một file, mật khẩu = mật khẩu của người đó)")


def nam_trong_repo(duong_dan):
    p = os.path.normcase(os.path.abspath(duong_dan))
    goc = os.path.normcase(THU_MUC_GOC)
    return p == goc or p.startswith(goc + os.sep)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cau-hinh")
    ap.add_argument("--nguon")
    ap.add_argument("--bo-nho-tam")
    ap.add_argument("--json-ra")
    ap.add_argument("--html-ra")
    ap.add_argument("--mau-html", default=os.path.join(THU_MUC_GOC, "html", "dashboard.html"))
    ap.add_argument("--du-lieu-mau", action="store_true")
    ap.add_argument("--mo", action="store_true", help="mở file HTML sau khi tạo xong")
    ap.add_argument("--pdf-ra", help="đường dẫn file PDF (bản xem trên điện thoại)")
    a = ap.parse_args()
    muc_tieu = None
    nguoi_xem = None
    mat_khau_pdf = None

    if a.cau_hinh:
        with open(a.cau_hinh, encoding="utf-8") as f:
            ch = json.load(f)
        muc_tieu = ch.get("mucTieu")
        nguoi_xem = ch.get("nguoiXem") or None
        mat_khau_pdf = ch.get("matKhauPdf") or None
        a.nguon = a.nguon or ch.get("thuMucDuLieu")
        thu_muc_ra = ch.get("thuMucKetQua")
        if thu_muc_ra:
            a.bo_nho_tam = a.bo_nho_tam or os.path.join(thu_muc_ra, "_bo-nho-tam")
            a.html_ra = a.html_ra or os.path.join(thu_muc_ra, ch.get("tenFileHtml", "Nganh-Hang-Laptop-IT.html"))
            if ch.get("taoPdf", True):
                a.pdf_ra = a.pdf_ra or os.path.splitext(a.html_ra)[0] + ".pdf"
            if ch.get("ghiThemJson"):
                a.json_ra = a.json_ra or os.path.join(thu_muc_ra, "du-lieu-dashboard.json")
    if not a.nguon or not a.bo_nho_tam or not (a.json_ra or a.html_ra):
        ap.error("Thiếu đường dẫn. Dùng --cau-hinh cau-hinh.json hoặc --nguon/--bo-nho-tam/--html-ra")

    # Chặn ghi dữ liệu thật vào trong repo (trừ thư mục đã được .gitignore).
    if not a.du_lieu_mau:
        for p in (a.bo_nho_tam, a.json_ra, a.html_ra, a.pdf_ra):
            if p and nam_trong_repo(p):
                rel = os.path.relpath(os.path.abspath(p), THU_MUC_GOC).replace("\\", "/")
                if not rel.startswith(("dau-ra/", "du-lieu-that/", ".bo-nho-tam/")):
                    raise SystemExit(f"DỪNG: '{p}' nằm trong repo. Kết quả từ dữ liệu thật phải lưu ngoài repo.")

    bat_dau = time.time()
    in_ra(f"1) Đọc dữ liệu từ: {a.nguon}")
    ds = doc_tat_ca(a.nguon, a.bo_nho_tam)
    in_ra("2) Tính toán số liệu tổng hợp …")
    du_lieu = xay_dung_du_lieu(ds, a.du_lieu_mau, [th["khoa"]["ten"] for th in ds], muc_tieu)
    m = du_lieu["meta"]
    in_ra(f"   Dữ liệu từ {m['ngayDau']} đến {m['ngayCuoi']}, tổng {m['soDong']:,} dòng")
    in_ra("3) Ghi kết quả …")
    if a.json_ra:
        ghi_an_toan(a.json_ra, json.dumps(du_lieu, ensure_ascii=False, separators=(",", ":")))
        in_ra(f"   JSON: {a.json_ra}")
    if a.html_ra and nguoi_xem:
        ghi_ban_co_khoa(du_lieu, a, nguoi_xem, mat_khau_pdf)
    elif a.html_ra:
        for cu in (ban_tren_may(a.html_ra), os.path.splitext(ban_tren_may(a.html_ra))[0] + ".pdf"):
            if os.path.exists(cu):
                os.remove(cu)  # đã bỏ khóa: xóa bản cũ để link localhost không hiện số liệu cũ
        ghi_html(du_lieu, a.mau_html, a.html_ra)
        in_ra(f"   HTML: {a.html_ra}")
        if a.pdf_ra and xuat_pdf(a.html_ra, a.pdf_ra):
            in_ra(f"   PDF:  {a.pdf_ra}  (gửi file này cho người xem bằng iPhone)")
    in_ra(f"Xong sau {time.time() - bat_dau:.0f} giây.")
    if a.mo and a.html_ra and hasattr(os, "startfile"):
        in_ra("Đang mở dashboard …")
        mo = ban_tren_may(a.html_ra) if nguoi_xem else a.html_ra
        os.startfile(os.path.abspath(mo))


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, PermissionError, ValueError) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        sys.exit(1)
