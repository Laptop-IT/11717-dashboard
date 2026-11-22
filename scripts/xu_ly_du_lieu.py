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

PHIEN_BAN_BO_NHO_TAM = 7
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
              (25e6, "20–25 tr"), (30e6, "25–30 tr"), (float("inf"), "Trên 30 tr")]


def khoang_gia(gia):
    for nguong, ten in KHOANG_GIA:
        if gia < nguong:
            return ten
    return KHOANG_GIA[-1][1]

# Các chiều phân tích. "laptop": chỉ tính trên dòng có Ngành hàng = Laptop.
CHIEU = {
    "nganh": {"cot": "nganh", "laptop": False},
    "nhom": {"cot": "nhom", "laptop": False},
    "thuongHieu": {"cot": "thuong_hieu", "laptop": False},
    "khuVuc": {"cot": "khu_vuc", "laptop": False},
    "kenh": {"cot": "kenh", "laptop": False},
    "thanhToan": {"cot": None, "laptop": False},
    "chip": {"cot": "chip", "laptop": True},
    "ram": {"cot": "ram", "laptop": True},
    "ai": {"cot": "ai", "laptop": True},
    "phanKhuc": {"cot": "phan_khuc", "laptop": True},
    "kichThuoc": {"cot": "size", "laptop": True},
    # theo từng nhóm hàng (giá trị lưu dạng "nhóm hàng<TAB>giá trị")
    "nhomThuongHieu": {"cot": "thuong_hieu", "laptop": False, "theoNhom": True},
    "nhomKichThuoc": {"cot": "size", "laptop": False, "theoNhom": True},
    "nhomKhuVuc": {"cot": "khu_vuc", "laptop": False, "theoNhom": True},
    "nhomKenh": {"cot": "kenh", "laptop": False, "theoNhom": True},
    "nhomThanhToan": {"cot": None, "laptop": False, "theoNhom": True},
    "khoangGia": {"cot": None, "laptop": False},
    "nhomKhoangGia": {"cot": None, "laptop": False, "theoNhom": True},
}
TACH_NHOM = "\t"
GIA_TRI_KHONG_AI = {"non ai", "chưa phân loại"}
GIOI_HAN_DANH_SACH = 12  # mỗi chiều giữ tối đa N mục, phần còn lại gộp vào "Khác"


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
    don_theo_nhom = defaultdict(lambda: defaultdict(set))  # ngày -> nhóm hàng -> mã đơn
    chieu ={k: defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0])) for k in CHIEU}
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
        if sl > 0:
            ma_don = chu(dong[ix["ma_don"]])
            if ma_don:
                don_theo_ngay[d].add(ma_don)
                don_theo_nhom[d][nhom].add(ma_don)

        gia = doc_so(dong[ix["gia_ban"]]) or (abs(dthu / sl) if sl else 0)
        kg = khoang_gia(abs(gia))
        for k, cfg in CHIEU.items():
            if cfg["laptop"] and (nganh or "").lower() != "laptop":
                continue
            if k in ("thanhToan", "nhomThanhToan"):
                gt = "Trả góp" if tra_gop else "Trả thẳng"
            elif k in ("khoangGia", "nhomKhoangGia"):
                gt = kg
            else:
                gt = chu(dong[ix[cfg["cot"]]]) or "Chưa phân loại"
            if cfg.get("theoNhom"):
                gt = nhom + TACH_NHOM + gt
            c = chieu[k][d][gt]
            c[0] += dthu; c[1] += sl; c[2] += von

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
        "donNhom": {d: {n: len(s) for n, s in m.items()} for d, m in don_theo_nhom.items()},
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

def gop(ds_tong_hop):
    ngay = defaultdict(lambda: [0] * 6)
    chieu = {k: defaultdict(lambda: defaultdict(lambda: [0, 0, 0])) for k in CHIEU}
    sp = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    info = {}
    ch = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    ch_nhom = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: [0, 0, 0])))
    don_nhom = defaultdict(lambda: defaultdict(int))
    info_ch = {}
    ten_hien_thi = {k: {} for k in CHIEU}  # gộp giá trị chỉ khác hoa/thường
    so_dong = 0
    for th in ds_tong_hop:
        so_dong += th["soDong"]
        for d, v in th["ngay"].items():
            a = ngay[d]
            for i in range(6):
                a[i] += v[i]
        for k, dm in th["chieu"].items():
            if k not in chieu:
                continue
            for d, m in dm.items():
                for g, v in m.items():
                    g = ten_hien_thi[k].setdefault(g.casefold(), g)
                    a = chieu[k][d][g]
                    for i in range(3):
                        a[i] += v[i]
        for d, m in th["sanPham"].items():
            for ma, v in m.items():
                a = sp[d][ma]
                for i in range(3):
                    a[i] += v[i]
        info.update(th["thongTinSanPham"])
        for d, m in th["cuaHang"].items():
            for khoa, v in m.items():
                ma, _, nhom = khoa.partition(TACH_NHOM)  # "mã kho<TAB>nhóm hàng"
                a = ch[d][ma]
                b = ch_nhom[nhom][d][ma]
                for i in range(3):
                    a[i] += v[i]
                    b[i] += v[i]
        info_ch.update(th["thongTinCuaHang"])  # file mới hơn ghi đè thông tin cũ
        for d, m in th.get("donNhom", {}).items():
            for n, so in m.items():
                don_nhom[d][n] += so
    return ngay, chieu, sp, info, ch, info_ch, so_dong, ch_nhom, don_nhom


def tong_theo_ma(theo_ngay, tu, den):
    tong = defaultdict(lambda: [0, 0, 0])
    for d in cac_ngay(tu, den):
        m = theo_ngay.get(d.isoformat())
        if m:
            for ma, v in m.items():
                a = tong[ma]
                for i in range(3):
                    a[i] += v[i]
    return tong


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


def tinh_kpi(ngay, tu, den):
    t = [0] * 6
    for d in cac_ngay(tu, den):
        v = ngay.get(d.isoformat())
        if v:
            for i in range(6):
                t[i] += v[i]
    dthu, von, sl, tra_gop, online, don = t
    return {
        "doanhThu": dthu,
        "soLuong": sl,
        "laiGop": dthu - von,
        "tyLeLaiGop": (dthu - von) / dthu if dthu else None,
        "soDon": don,
        "tyLeTraGop": tra_gop / dthu if dthu else None,
        "tyLeOnline": online / dthu if dthu else None,
    }


def tinh_chieu(chieu_k, tu, den):
    tong = defaultdict(lambda: [0, 0, 0])
    for d in cac_ngay(tu, den):
        m = chieu_k.get(d.isoformat())
        if m:
            for g, v in m.items():
                a = tong[g]
                for i in range(3):
                    a[i] += v[i]
    ds = sorted(tong.items(), key=lambda kv: -kv[1][0])
    ds = [(g, v) for g, v in ds if v[0] or v[1]]
    if len(ds) > GIOI_HAN_DANH_SACH:
        con_lai = ds[GIOI_HAN_DANH_SACH - 1:]
        khac = [sum(v[i] for _, v in con_lai) for i in range(3)]
        ds = ds[:GIOI_HAN_DANH_SACH - 1] + [("Khác", khac)]
    return [{"ten": g, "doanhThu": v[0], "soLuong": v[1], "laiGop": v[0] - v[2]} for g, v in ds]


def gan_ky_truoc(ds, chieu_k, tu_truoc, den_truoc, co_ky_truoc):
    """Thêm doanh thu cùng kỳ năm trước ('kyTruoc') vào từng mục; mục 'Khác' = phần còn lại."""
    if not co_ky_truoc:
        return ds
    truoc = tong_theo_ma(chieu_k, tu_truoc, den_truoc)
    co_ten = {x["ten"] for x in ds}
    for x in ds:
        if x["ten"] == "Khác":
            x["kyTruoc"] = sum(v[0] for g, v in truoc.items() if g not in co_ten or g == "Khác")
        else:
            x["kyTruoc"] = truoc.get(x["ten"], [0])[0]
    return ds


def tinh_san_pham(sp, info, tu, den):
    ds = sorted(tong_theo_ma(sp, tu, den).items(), key=lambda kv: -kv[1][0])
    # [mã, tên, ngành, thương hiệu, số lượng, doanh thu, lãi gộp, nhóm hàng]
    ket_qua = []
    for ma, v in ds:
        if not (v[0] or v[1]):
            continue
        i = info.get(ma, [ma, "", "", ""])
        ket_qua.append([ma, i[0], i[1], i[2], v[1], v[0], v[0] - v[2], i[3] if len(i) > 3 else ""])
    return ket_qua


def tach_theo_nhom(chieu_k):
    """{ngày: {"nhóm<TAB>giá trị": v}} -> {nhóm: {ngày: {giá trị: v}}}"""
    kq = defaultdict(lambda: defaultdict(dict))
    for d, m in chieu_k.items():
        for g, v in m.items():
            nhom, _, gt = g.partition(TACH_NHOM)
            kq[nhom][d][gt] = v
    return kq


def kpi_nhom(chieu_nhom, nhom, tu, den, don_nhom=None, tt_nhom=None, kenh_nhom=None):
    """KPI của một nhóm hàng (cùng các chỉ số như KPI tổng)."""
    t = [0, 0, 0]
    don = tra_gop = online = 0
    for d in cac_ngay(tu, den):
        ds = d.isoformat()
        v = chieu_nhom.get(ds, {}).get(nhom)
        if v:
            for i in range(3):
                t[i] += v[i]
        if don_nhom:
            don += don_nhom.get(ds, {}).get(nhom, 0)
        if tt_nhom:
            tra_gop += tt_nhom.get(ds, {}).get("Trả góp", [0])[0]
        if kenh_nhom:
            online += sum(x[0] for g, x in kenh_nhom.get(ds, {}).items() if g.lower() == "online")
    dthu, sl, von = t
    return {"doanhThu": dthu, "soLuong": sl, "laiGop": dthu - von, "soDon": don,
            "giaBanTB": dthu / sl if sl else None, "tyLeLaiGop": (dthu - von) / dthu if dthu else None,
            "tyLeTraGop": tra_gop / dthu if dthu else None, "tyLeOnline": online / dthu if dthu else None}


def tao_chuoi(lay_dt, tu, cuoi, so_ngay, co_ky_truoc, tu_truoc, den_truoc):
    """Chuỗi doanh thu theo ngày (kỳ ngắn) hoặc theo tháng, kèm cùng kỳ năm trước. lay_dt(ngày ISO) -> doanh thu."""
    if so_ngay:
        return [{"ngay": d.isoformat(), "doanhThu": lay_dt(d.isoformat()),
                 "kyTruoc": lay_dt(lui_mot_nam(d).isoformat()) if co_ky_truoc else None} for d in cac_ngay(tu, cuoi)]
    thang = defaultdict(int)
    thang_truoc = defaultdict(int)
    for d in cac_ngay(tu, cuoi):
        thang[d.strftime("%Y-%m")] += lay_dt(d.isoformat())
    if co_ky_truoc:
        for d in cac_ngay(tu_truoc, den_truoc):
            thang_truoc[d.strftime("%Y-%m")] += lay_dt(d.isoformat())
    chuoi = []
    m = tu
    while m <= cuoi:
        k = m.strftime("%Y-%m")
        chuoi.append({"ngay": k, "doanhThu": thang.get(k, 0),
                      "kyTruoc": thang_truoc.get(lui_mot_nam(m).strftime("%Y-%m"), 0) if co_ky_truoc else None})
        m = cong_thang(m, 1)
    return chuoi


def tinh_sieu_thi(ch, tu, den, tu_truoc, den_truoc):
    """[mã kho, doanh thu, số lượng, lãi gộp, doanh thu cùng kỳ (None nếu không có dữ liệu cùng kỳ)]"""
    nay = tong_theo_ma(ch, tu, den)
    truoc = tong_theo_ma(ch, tu_truoc, den_truoc) if tu_truoc else {}
    ds = []
    for ma in set(nay) | set(truoc):
        v = nay.get(ma, [0, 0, 0])
        p = truoc.get(ma)
        if not (v[0] or v[1] or (p and p[0])):
            continue
        ds.append([ma, v[0], v[1], v[0] - v[2], (p[0] if p else 0) if tu_truoc else None])
    ds.sort(key=lambda r: -r[1])
    return ds


def kpi_laptop(chieu, tu, den):
    lap = tong_theo_ma(chieu["nganh"], tu, den)
    v = next((x for k, x in lap.items() if k.casefold() == "laptop"), [0, 0, 0])
    ai = tong_theo_ma(chieu["ai"], tu, den)
    tong_ai = sum(x[0] for x in ai.values())
    co_ai = sum(x[0] for k, x in ai.items() if k.casefold() not in GIA_TRI_KHONG_AI)
    return {
        "doanhThu": v[0], "soLuong": v[1], "laiGop": v[0] - v[2],
        "giaBanTB": v[0] / v[1] if v[1] else None,
        "tyLeAI": co_ai / tong_ai if tong_ai else None,
    }


def xu_huong_theo_thang(chieu_k, dau, cuoi, toi_da=4):
    """Doanh thu & số lượng theo tháng cho từng giá trị (giữ 4 giá trị lớn nhất, còn lại gộp 'Khác')."""
    thang = []
    m = dau.replace(day=1)
    while m <= cuoi:
        thang.append(m.strftime("%Y-%m"))
        m = cong_thang(m, 1)
    vi_tri = {t: i for i, t in enumerate(thang)}
    theo_gt = defaultdict(lambda: [[0] * len(thang), [0] * len(thang)])
    for d, mm in chieu_k.items():
        i = vi_tri.get(d[:7])
        if i is None:
            continue
        for g, v in mm.items():
            theo_gt[g][0][i] += v[0]
            theo_gt[g][1][i] += v[1]
    xep = sorted(theo_gt.items(), key=lambda kv: -sum(kv[1][0]))
    chinh = [kv for kv in xep if kv[0] not in ("Khác", "Chưa phân loại")][:toi_da]
    con = [kv for kv in xep if kv not in chinh]
    ds = [{"ten": g, "doanhThu": v[0], "soLuong": v[1]} for g, v in chinh]
    if con:
        ds.append({"ten": "Khác", "doanhThu": [sum(v[0][i] for _, v in con) for i in range(len(thang))],
                   "soLuong": [sum(v[1][i] for _, v in con) for i in range(len(thang))]})
    return {"thang": thang, "nhom": ds}


def danh_sach_ky(dau, cuoi):
    """(mã, tên, từ ngày, đến ngày, loại). Loại 'nhanh' = nút bấm; 'khac' = ô chọn "Kỳ khác"."""
    ds = [("7d", "7 ngày", cuoi - dt.timedelta(days=6), cuoi, "nhanh"),
          ("30d", "30 ngày", cuoi - dt.timedelta(days=29), cuoi, "nhanh"),
          ("90d", "90 ngày", cuoi - dt.timedelta(days=89), cuoi, "nhanh"),
          ("ytd", "Từ đầu năm", cuoi.replace(month=1, day=1), cuoi, "nhanh"),
          ("12m", "12 tháng", cong_thang(cuoi.replace(day=1), -11), cuoi, "nhanh")]
    dau_thang = cuoi.replace(day=1)
    thang_truoc = cong_thang(dau_thang, -1)
    dau_quy = dt.date(cuoi.year, (cuoi.month - 1) // 3 * 3 + 1, 1)
    quy_truoc = cong_thang(dau_quy, -3)
    q = (cuoi.month - 1) // 3 + 1
    qt = (quy_truoc.month - 1) // 3 + 1
    ds += [("mtd", f"Tháng này ({cuoi.month:02d}/{cuoi.year})", dau_thang, cuoi, "khac"),
           ("m-1", f"Tháng trước ({thang_truoc.month:02d}/{thang_truoc.year})", thang_truoc, dau_thang - dt.timedelta(days=1), "khac"),
           ("qtd", f"Quý này (Q{q}/{cuoi.year})", dau_quy, cuoi, "khac"),
           ("q-1", f"Quý trước (Q{qt}/{quy_truoc.year})", quy_truoc, dau_quy - dt.timedelta(days=1), "khac")]
    for nam in range(cuoi.year - 1, dau.year - 1, -1):  # các năm đã đủ 12 tháng, mới nhất trước
        if dt.date(nam, 1, 1) >= dau:
            ds.append((f"y{nam}", f"Cả năm {nam}", dt.date(nam, 1, 1), dt.date(nam, 12, 31), "khac"))
    return [k for k in ds if k[2] >= dau]


def tinh_xu_huong_kpi(ngay, chieu_nhom, don_nhom, tt_nhom, kenh_nhom, ds_nhom, cuoi):
    """Các chỉ số KPI theo 12 tháng gần nhất đã đủ tháng (tổng và từng nhóm hàng)."""
    het_thang = cuoi + dt.timedelta(days=1) == cong_thang(cuoi.replace(day=1), 1)
    thang_cuoi = cuoi.replace(day=1) if het_thang else cong_thang(cuoi.replace(day=1), -1)
    ds_thang = [cong_thang(thang_cuoi, -i) for i in range(11, -1, -1)]

    def mot_thang(m, lay):
        t = [0] * 6  # doanh thu, vốn, số lượng, trả góp, online, số đơn
        d = m
        while d < cong_thang(m, 1):
            v = lay(d.isoformat())
            for i in range(6):
                t[i] += v[i]
            d += dt.timedelta(days=1)
        return t

    def bo_chi_so(lay):
        ds = [mot_thang(m, lay) for m in ds_thang]
        return {"doanhThu": [x[0] for x in ds], "laiGop": [x[0] - x[1] for x in ds], "soLuong": [x[2] for x in ds],
                "soDon": [x[5] for x in ds],
                "tyLeTraGop": [x[3] / x[0] if x[0] else None for x in ds], "tyLeOnline": [x[4] / x[0] if x[0] else None for x in ds]}

    def lay_tong(ds):
        v = ngay.get(ds)
        return [v[0], v[1], v[2], v[3], v[4], v[5]] if v else [0] * 6

    def lay_nhom(n):
        def f(ds):
            v = chieu_nhom.get(ds, {}).get(n)
            if not v:
                return [0] * 6
            tg = tt_nhom.get(n, {}).get(ds, {}).get("Trả góp", [0])[0]
            ol = sum(x[0] for g, x in kenh_nhom.get(n, {}).get(ds, {}).items() if g.lower() == "online")
            return [v[0], v[2], v[1], tg, ol, don_nhom.get(ds, {}).get(n, 0)]
        return f

    return {"thang": [m.strftime("%Y-%m") for m in ds_thang], "tatCa": bo_chi_so(lay_tong),
            "nhom": {n: bo_chi_so(lay_nhom(n)) for n in ds_nhom}}


def chuan_hoa_muc_tieu(muc_tieu, la_du_lieu_mau, chieu_nhom, ds_nhom, cuoi):
    """{năm: {"": tổng, nhóm: số}}. Dữ liệu mẫu: tự đặt mục tiêu giả = năm trước × 1,12."""
    kq = {}
    for nam, v in (muc_tieu or {}).items():
        if isinstance(v, (int, float)):
            kq[str(nam)] = {"": float(v)}
        elif isinstance(v, dict):
            kq[str(nam)] = {("" if k in ("Tất cả", "", "tatCa") else k): float(x) for k, x in v.items() if isinstance(x, (int, float))}
    if la_du_lieu_mau and not kq:
        tong = tong_theo_ma(chieu_nhom, dt.date(cuoi.year - 1, 1, 1), dt.date(cuoi.year - 1, 12, 31))
        nam = {"": round(sum(v[0] for v in tong.values()) * 1.12, -6)}
        for n in ds_nhom:
            if tong.get(n, [0])[0] > 0:
                nam[n] = round(tong[n][0] * 1.12, -6)
        kq[str(cuoi.year)] = nam
    return kq


def xay_dung_du_lieu(ds_tong_hop, la_du_lieu_mau, ten_nguon, muc_tieu=None):
    ngay, chieu, sp, info, ch, info_ch, so_dong, ch_nhom, don_nhom = gop(ds_tong_hop)
    if not ngay:
        raise ValueError("Không có dòng dữ liệu hợp lệ nào (kiểm tra cột 'Ngày xuất').")
    cac_ngay_co = sorted(ngay)
    dau = dt.date.fromisoformat(cac_ngay_co[0])
    cuoi = dt.date.fromisoformat(cac_ngay_co[-1])
    loai_shop = chuan_hoa_loai_shop(info_ch)
    # nhóm hàng, xếp theo doanh thu 12 tháng gần nhất
    tong_nhom = tong_theo_ma(chieu["nhom"], cuoi - dt.timedelta(days=364), cuoi)
    ds_nhom = [n for n, v in sorted(tong_nhom.items(), key=lambda kv: -kv[1][0]) if v[0] > 0 and n != "Chưa phân loại"]
    th_nhom = tach_theo_nhom(chieu["nhomThuongHieu"])
    size_nhom = tach_theo_nhom(chieu["nhomKichThuoc"])
    kv_nhom = tach_theo_nhom(chieu["nhomKhuVuc"])
    kenh_nhom = tach_theo_nhom(chieu["nhomKenh"])
    tt_nhom = tach_theo_nhom(chieu["nhomThanhToan"])
    gia_nhom = tach_theo_nhom(chieu["nhomKhoangGia"])

    ky = {}
    ds_ky = danh_sach_ky(dau, cuoi)
    # Cùng kỳ năm trước = đúng các ngày đó của năm trước (vd. 01/01–21/11/2026 ↔ 01/01–21/11/2025)
    for ma_ky, ten_ky, tu, den, _loai in ds_ky:
        tu_truoc, den_truoc = lui_mot_nam(tu), lui_mot_nam(den)
        co_ky_truoc = tu_truoc >= dau
        theo_ngay = (den - tu).days <= 92  # kỳ ngắn: theo ngày; kỳ dài: theo tháng

        tham_so = (tu, den, theo_ngay, co_ky_truoc, tu_truoc, den_truoc)
        chuoi = tao_chuoi(lambda ds: (ngay.get(ds) or [0])[0], *tham_so)

        ky[ma_ky] = {
            "ten": ten_ky,
            "tuNgay": tu.isoformat(),
            "denNgay": den.isoformat(),
            "kyTruocTu": tu_truoc.isoformat() if co_ky_truoc else None,
            "kyTruocDen": den_truoc.isoformat() if co_ky_truoc else None,
            "donVi": "ngay" if theo_ngay else "thang",
            "kpi": tinh_kpi(ngay, tu, den),
            "kpiKyTruoc": tinh_kpi(ngay, tu_truoc, den_truoc) if co_ky_truoc else None,
            "chuoi": chuoi,
            "coCau": {k: (gan_ky_truoc(tinh_chieu(chieu[k], tu, den), chieu[k], tu_truoc, den_truoc, co_ky_truoc) if k == "khoangGia"
                          else tinh_chieu(chieu[k], tu, den)) for k in CHIEU if not CHIEU[k].get("theoNhom")},
            # từng nhóm hàng: dùng cho bộ lọc "Nhóm hàng" dùng chung và trang Chuyên sâu
            "nhom": {n: {
                "kpi": kpi_nhom(chieu["nhom"], n, tu, den, don_nhom, tt_nhom.get(n), kenh_nhom.get(n)),
                "kpiKyTruoc": kpi_nhom(chieu["nhom"], n, tu_truoc, den_truoc, don_nhom, tt_nhom.get(n), kenh_nhom.get(n)) if co_ky_truoc else None,
                "chuoi": tao_chuoi(lambda ds, n=n: (chieu["nhom"].get(ds, {}).get(n) or [0])[0], *tham_so),
                "thuongHieu": gan_ky_truoc(tinh_chieu(th_nhom.get(n, {}), tu, den), th_nhom.get(n, {}), tu_truoc, den_truoc, co_ky_truoc),
                "kichThuoc": [x for x in tinh_chieu(size_nhom.get(n, {}), tu, den) if x["ten"] != "Chưa phân loại"],
                "khuVuc": tinh_chieu(kv_nhom.get(n, {}), tu, den),
                "kenh": tinh_chieu(kenh_nhom.get(n, {}), tu, den),
                "thanhToan": tinh_chieu(tt_nhom.get(n, {}), tu, den),
                "khoangGia": gan_ky_truoc(tinh_chieu(gia_nhom.get(n, {}), tu, den), gia_nhom.get(n, {}), tu_truoc, den_truoc, co_ky_truoc),
                "sieuThi": tinh_sieu_thi(ch_nhom.get(n, {}), tu, den, tu_truoc if co_ky_truoc else None, den_truoc),
            } for n in ds_nhom},
            "sanPham": tinh_san_pham(sp, info, tu, den),
            "sieuThi": tinh_sieu_thi(ch, tu, den, tu_truoc if co_ky_truoc else None, den_truoc),
            "laptop": kpi_laptop(chieu, tu, den),
            "laptopKyTruoc": kpi_laptop(chieu, tu_truoc, den_truoc) if co_ky_truoc else None,
        }

    xu_huong_kpi = tinh_xu_huong_kpi(ngay, chieu["nhom"], don_nhom, tt_nhom, kenh_nhom, ds_nhom, cuoi)
    muc_tieu = chuan_hoa_muc_tieu(muc_tieu, la_du_lieu_mau, chieu["nhom"], ds_nhom, cuoi)

    so_ngay_tat_ca = (cuoi - dau).days + 1
    ngay_tong = {"tuNgay": dau.isoformat(), "doanhThu": [0] * so_ngay_tat_ca, "soLuong": [0] * so_ngay_tat_ca}
    for d, v in ngay.items():
        i = (dt.date.fromisoformat(d) - dau).days
        ngay_tong["doanhThu"][i] = v[0]
        ngay_tong["soLuong"][i] = v[2]
    # doanh thu / số lượng từng ngày của mỗi nhóm hàng (cho bộ lọc nhóm ở trang Xu hướng)
    ngay_theo_nhom = {n: {"doanhThu": [0] * so_ngay_tat_ca, "soLuong": [0] * so_ngay_tat_ca} for n in ds_nhom}
    for d, m in chieu["nhom"].items():
        i = (dt.date.fromisoformat(d) - dau).days
        for n, v in m.items():
            if n in ngay_theo_nhom:
                ngay_theo_nhom[n]["doanhThu"][i] = v[0]
                ngay_theo_nhom[n]["soLuong"][i] = v[1]
    co_ma = set()
    for k in ky.values():
        co_ma.update(r[0] for r in k["sieuThi"])

    return {
        "meta": {
            "phienBan": 1,
            "duLieuMau": bool(la_du_lieu_mau),
            "taoLuc": dt.datetime.now().replace(microsecond=0).isoformat(),
            "ngayDau": dau.isoformat(),
            "ngayCuoi": cuoi.isoformat(),
            "soDong": so_dong,
            "nguon": ten_nguon,
            # mục tiêu doanh thu năm: {năm: {"": tổng, "Laptop": ...}} (nhập trong cau-hinh.json)
            "mucTieu": muc_tieu,
        },
        # danh sách kỳ: "nhanh" = nút bấm, "khac" = ô "Kỳ khác"
        "dsKy": [{"ma": m, "ten": t, "loai": l} for m, t, _a, _b, l in ds_ky],
        "ky": ky,
        # 12 tháng gần nhất (đủ tháng) cho biểu đồ nhỏ trong thẻ KPI
        "xuHuongKpi": xu_huong_kpi,
        # Thông tin siêu thị: mã -> [tên, loại shop, khu vực, tỉnh/TP]
        "cuaHang": {ma: info_ch.get(ma, [ma, "Chưa phân loại", "", ""]) for ma in sorted(co_ma)},
        "loaiShop": loai_shop,
        # thứ tự các phân khúc giá (thấp → cao)
        "khoangGia": [t for _, t in KHOANG_GIA],
        # Doanh thu từng ngày từ ngày đầu tới ngày cuối (cho trang Xu hướng & mùa vụ)
        "ngayTong": ngay_tong,
        "ngayTheoNhom": ngay_theo_nhom,
        # Nhóm hàng (cho trang Chuyên sâu nhóm hàng): danh sách + thương hiệu theo tháng của từng nhóm
        "danhSachNhom": ds_nhom,
        "nhomTheoThang": {n: xu_huong_theo_thang(th_nhom.get(n, {}), dau, cuoi) for n in ds_nhom},
        # Laptop theo tháng
        "laptopTheoThang": {
            "ai": xu_huong_theo_thang(chieu["ai"], dau, cuoi),
            "phanKhuc": xu_huong_theo_thang(chieu["phanKhuc"], dau, cuoi),
        },
    }


# ---------------------------------------------------------------- ghi kết quả

def ghi_html(du_lieu, file_mau, file_ra):
    with open(file_mau, encoding="utf-8") as f:
        mau = f.read()
    cho_trong = '<script id="du-lieu" type="application/json">null</script>'
    if cho_trong not in mau:
        raise ValueError(f"Không tìm thấy chỗ chèn dữ liệu trong {file_mau}")
    js = json.dumps(du_lieu, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = mau.replace(cho_trong, f'<script id="du-lieu" type="application/json">{js}</script>')
    if not du_lieu["meta"]["duLieuMau"]:
        html = html.replace("<title>Ngành Hàng Laptop-IT – Báo cáo kinh doanh</title>", "<title>Ngành Hàng Laptop-IT – Báo cáo kinh doanh (nội bộ)</title>")
    ghi_an_toan(file_ra, html)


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

    if a.cau_hinh:
        with open(a.cau_hinh, encoding="utf-8") as f:
            ch = json.load(f)
        muc_tieu = ch.get("mucTieu")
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
    if a.html_ra:
        ghi_html(du_lieu, a.mau_html, a.html_ra)
        in_ra(f"   HTML: {a.html_ra}")
        if a.pdf_ra and xuat_pdf(a.html_ra, a.pdf_ra):
            in_ra(f"   PDF:  {a.pdf_ra}  (gửi file này cho người xem bằng iPhone)")
    in_ra(f"Xong sau {time.time() - bat_dau:.0f} giây.")
    if a.mo and a.html_ra and hasattr(os, "startfile"):
        in_ra("Đang mở dashboard …")
        os.startfile(os.path.abspath(a.html_ra))


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, PermissionError, ValueError) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        sys.exit(1)
