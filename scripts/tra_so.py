"""
TRA SỐ LIỆU cho khung chat "Hỏi số liệu": đọc DATA đã dựng của dashboard (chỉ đọc) và in số tổng hợp
đã tính sẵn (tổng, tăng trưởng, tỷ trọng, điểm %) để AI chỉ việc đọc lại, không tự cộng/tự nhớ số.

Cùng cách tính với dashboard (html/dashboard.html): kỳ, cùng kỳ năm trước (lùi 1 năm, cuối tháng → cuối tháng),
bộ lọc nhóm hàng/hãng, khối theo tháng + chi tiết từng ngày 180 ngày gần nhất.
Tồn kho / hàng đặt (ton, dat-hang): đọc bản gộp <thuMucKetQua>/ton-kho/ton-kho.json do scripts/ton_kho.py ghi.

Cách dùng (python -I scripts/tra_so.py <lệnh> ...):
  thong-tin                                    phạm vi dữ liệu, danh mục nhóm/hãng/vùng/chiều, nguồn target
  so --ky KỲ [--nhom ..] [--hang ..] [--loc chiều=giá trị] [--tinh ..] [--theo CHIỀU] [--top N] [--so-voi KỲ]
  target [--chieu tong|nhom|vung] [--ten ..] [--ky thang|quy|nam] [--chi-tieu dt|sl]
  hom-nay [--nhom ..]                          số tạm hôm nay (chưa chốt)
  du-bao                                       dự báo cuối tháng / cuối năm
  ton [--nhom ..] [--hang ..] [--vung ..] [--theo nhom|hang|vung|san-pham|tuoi] [--top N] [--xep von|sl|tren-90|ngay-ton]
                                               tồn kho chụp cuối ngày (SL, giá vốn, ngày tồn 30/7 ngày, tuổi tồn)
  dat-hang [--nhom ..] [--hang ..] [--vung ..] [--theo nhom|hang|vung|san-pham|trang-thai] [--top N]
                                               hàng đặt / đang về theo file PO mới nhất (chỉ đơn gần đây)
KỲ: ytd | 7d | 30d | 90d | 12m | ngay-cuoi | ngay:2026-12-03 | thang:2026-11 | thang:2026-09..2026-11
    | quy:2026-Q3 | nam:2025 | tu:2026-11-01..2026-11-15
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import unicodedata
from bisect import bisect_left, bisect_right
from collections import defaultdict

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHIEU_TEN = {"kv": "Vùng", "kenh": "Kênh", "kg": "Khoảng giá (giá bán gồm VAT)", "size": "Kích thước màn hình",
             "chip": "Chip laptop", "ram": "RAM laptop", "ai": "Laptop AI", "pk": "Gaming / Non Gaming",
             "pkct": "Phân khúc laptop (Entry/Mid/Hi-End/Premium)",
             "mien": "Vùng|tỉnh (đơn online vào Vùng Online, tỉnh theo kho xuất)"}
CHI_LAPTOP = {"chip", "ram", "ai", "pk", "pkct"}  # chiều chỉ tính dòng ngành Laptop
BI_DANH_THEO = {"nhom-hang": "nhom", "nhomhang": "nhom", "thuong-hieu": "hang", "hang-sx": "hang", "vung": "kv",
                "khu-vuc": "kv", "online": "kenh", "khoang-gia": "kg", "phan-khuc-gia": "kg", "gia": "kg",
                "gaming": "pk", "phan-khuc": "pkct", "kich-thuoc": "size", "card": "lt_card", "sieu-thi": "sieuthi",
                "st": "sieuthi", "loai-shop": "loaishop", "san-pham": "sanpham", "sp": "sanpham", "tinh-tp": "tinh"}
BI_DANH_NHOM = {"phan mem": "software", "office": "software", "windows": "software", "may cu": "da su dung",
                "hang cu": "da su dung", "dsd": "da su dung", "cu": "da su dung", "muc": "hop muc", "giay in": "hop muc",
                "ups": "bo luu dien", "luu dien": "bo luu dien", "console": "may choi game", "game": "may choi game",
                "barcode": "may quet barcode", "pc": "may tinh nguyen bo", "may bo": "may tinh nguyen bo",
                "aio": "may tinh nguyen bo", "may in": "may in fax", "man hinh": "man hinh may tinh de ban"}
KHONG_AI = {"non ai", "laptop thường", "chưa phân loại"}


class Loi(Exception):
    pass


# ---------------------------------------------------------------- định dạng số (kiểu Việt Nam)

def _vn(x, so_le):
    s = f"{x:,.{so_le}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def tien(v):
    if v is None:
        return "–"
    a = abs(v)
    if a >= 1e9:
        return _vn(v / 1e9, 2) + " tỷ"
    if a >= 1e6:
        return _vn(v / 1e6, 1) + " tr"
    return _vn(v, 0) + " đ"


def gia(v):
    return "–" if v is None else _vn(v / 1e6, 2) + " tr"


def so(v):
    return "–" if v is None else _vn(v, 0)


def pt(r, le=1):
    return "–" if r is None else _vn(r * 100, le) + "%"


def tang(a, b):
    """Tăng trưởng a so với b, dạng '+5,3%'; b <= 0 thì không tính được."""
    if a is None or not b or b <= 0:
        return "không tính được (kỳ so sánh ≤ 0)"
    r = a / b - 1
    return ("+" if r >= 0 else "−") + _vn(abs(r) * 100, 1) + "%"


def diem(a, b):
    if a is None or b is None:
        return "–"
    d = round((a - b) * 100, 1)
    return ("+" if d > 0 else "−" if d < 0 else "±") + _vn(abs(d), 1) + " điểm %"


def bo_dau(s):
    s = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return " ".join(re.sub(r"[^a-z0-9+]+", " ", s).split())


def ngay_vn(d):
    return d.strftime("%d/%m/%Y")


# ---------------------------------------------------------------- nạp dữ liệu

def cau_hinh():
    with open(os.path.join(GOC, "cau-hinh.json"), encoding="utf-8") as f:
        return json.load(f)


def file_du_lieu():
    ch = cau_hinh()
    kq = ch["thuMucKetQua"]
    tren_may = os.path.join(kq, "_bo-nho-tam", "xem-tren-may.html")  # bản không khóa (có danh sách người xem)
    return tren_may if os.path.exists(tren_may) else os.path.join(kq, ch.get("tenFileHtml", "Nganh-Hang-Laptop-IT.html"))


def nap():
    duong = file_du_lieu()
    with open(duong, encoding="utf-8") as f:
        s = f.read()
    mo = '<script id="du-lieu" type="application/json">'
    a = s.find(mo)
    if a < 0:
        raise Loi(f"Không đọc được dữ liệu trong {os.path.basename(duong)} (file bị khóa hoặc chưa dựng)")
    a += len(mo)
    D = json.loads(s[a:s.index("</script>", a)])
    if D["meta"].get("duLieuMau"):
        raise Loi("File dashboard đang là DỮ LIỆU MẪU, không phải số thật")
    return E(D)


class E:
    """Dữ liệu dashboard + chỉ mục ngày/tháng (giống napDuLieu trong dashboard.html)."""

    def __init__(self, D):
        self.D, self.meta, self.dm = D, D["meta"], D["dm"]
        self.dau = dt.date.fromisoformat(self.meta["ngayDau"])
        self.cuoi_ngay = dt.date.fromisoformat(self.meta["ngayCuoi"])
        self.cuoi = self.i(self.cuoi_ngay)
        self.m0 = self.dau.year * 12 + self.dau.month - 1
        self.dv = self.meta.get("donVi", 1)
        self.gbN = [x[0] for x in self.dm["gb"]]
        self.gbH = [x[1] for x in self.dm["gb"]]
        self.chi_tiet = set()
        for a, b in self.meta.get("chiTiet", []):
            self.chi_tiet.update(range(max(0, a), min(self.cuoi, b) + 1))
        self._cm = {}

    def i(self, d):
        return (d - self.dau).days

    def ngay(self, i):
        return self.dau + dt.timedelta(days=i)

    def thang_cua(self, i):
        d = self.ngay(i)
        return d.year * 12 + d.month - 1 - self.m0

    def khoang_thang(self, mi):
        t = self.m0 + mi
        y, m = divmod(t, 12)
        a = dt.date(y, m + 1, 1)
        return self.i(a), self.i(cuoi_thang(a))

    def ten_thang(self, mi):
        y, m = divmod(self.m0 + mi, 12)
        return f"{m + 1:02d}/{y}"

    def chi_muc(self, ten, X):
        """{tháng: [dòng]} và {ngày: [dòng]} của một khối lai (D[k] / P)."""
        if ten not in self._cm:
            iM, iN = defaultdict(list), defaultdict(list)
            for r, mi in enumerate(X["M"].get("m", [])):
                iM[mi].append(r)
            for r, d in enumerate(X["N"].get("d", [])):
                iN[d].append(r)
            self._cm[ten] = (iM, iN)
        return self._cm[ten]


def cuoi_thang(d):
    return (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)


def lui_nam(d):
    y = d.year - 1
    return dt.date(y, d.month, min(d.day, cuoi_thang(dt.date(y, d.month, 1)).day))


def lui_nam_cuoi(d):
    return cuoi_thang(dt.date(d.year - 1, d.month, 1)) if d == cuoi_thang(d) else lui_nam(d)


def cong_thang(d, n):
    t = d.year * 12 + d.month - 1 + n
    return dt.date(t // 12, t % 12 + 1, 1)


# ---------------------------------------------------------------- kỳ

def doc_ngay(s):
    try:
        return dt.date.fromisoformat(s.strip())
    except ValueError:
        raise Loi(f"Ngày '{s}' không đúng dạng YYYY-MM-DD")


def doc_thang(s):
    m = re.fullmatch(r"\s*(\d{4})-(\d{1,2})\s*", s)
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise Loi(f"Tháng '{s}' không đúng dạng YYYY-MM")
    return dt.date(int(m.group(1)), int(m.group(2)), 1)


def tao_ky(e, ma):
    """Trả về dict: ten, a, b (date), ly (a, b) | None, adj (a, b, tên) | None."""
    ma = (ma or "ytd").strip().lower()
    cuoi = e.cuoi_ngay
    adj = None
    if ma in ("ytd", "nam-nay", "tu-dau-nam"):
        a, b, ten = dt.date(cuoi.year, 1, 1), cuoi, f"Từ đầu năm {cuoi.year}"
    elif re.fullmatch(r"\d+d", ma):
        n = int(ma[:-1])
        a, b, ten = cuoi - dt.timedelta(days=n - 1), cuoi, f"{n} ngày gần nhất"
        adj = (a - dt.timedelta(days=n), a - dt.timedelta(days=1), f"{n} ngày liền trước")
    elif ma == "12m":
        a, b, ten = cong_thang(cuoi.replace(day=1), -11), cuoi, "12 tháng gần nhất"
    elif ma in ("ngay-cuoi", "hom-qua"):
        a = b = cuoi
        ten = f"Ngày {ngay_vn(cuoi)} (ngày chốt gần nhất)"
        adj = (a - dt.timedelta(days=7),) * 2 + ("cùng thứ tuần trước",)
    elif ma.startswith("ngay:"):
        a = b = doc_ngay(ma[5:])
        ten = f"Ngày {ngay_vn(a)}"
        adj = (a - dt.timedelta(days=7),) * 2 + ("cùng thứ tuần trước",)
    elif ma.startswith("tu:"):
        p = ma[3:].split("..")
        if len(p) != 2:
            raise Loi("Dạng đúng: tu:YYYY-MM-DD..YYYY-MM-DD")
        a, b = doc_ngay(p[0]), doc_ngay(p[1])
        ten = f"Từ {ngay_vn(a)} đến {ngay_vn(b)}"
        n = (b - a).days + 1
        adj = (a - dt.timedelta(days=n), a - dt.timedelta(days=1), f"{n} ngày liền trước")
    elif ma.startswith(("thang:", "quy:", "nam:")):
        loai, _, gt = ma.partition(":")
        if loai == "thang":
            p = gt.split("..")
            t0, t1 = doc_thang(p[0]), doc_thang(p[-1])
            ten = f"Tháng {t0:%m/%Y}" if t0 == t1 else f"Tháng {t0:%m/%Y} – {t1:%m/%Y}"
        elif loai == "quy":
            m = re.fullmatch(r"(\d{4})-?q([1-4])", gt)
            if not m:
                raise Loi("Dạng đúng: quy:YYYY-Q1..Q4")
            t0 = dt.date(int(m.group(1)), 3 * int(m.group(2)) - 2, 1)
            t1 = cong_thang(t0, 2)
            ten = f"Quý {m.group(2)}/{m.group(1)}"
        else:
            if not re.fullmatch(r"\d{4}", gt):
                raise Loi("Dạng đúng: nam:YYYY")
            t0, t1 = dt.date(int(gt), 1, 1), dt.date(int(gt), 12, 1)
            ten = f"Năm {gt}"
        if t1 < t0:
            raise Loi("Tháng đầu sau tháng cuối")
        a, b = t0, min(cuoi_thang(t1), cuoi)
        if b < cuoi_thang(t1) and b >= a:
            ten += f" (mới có số đến {ngay_vn(b)}, chưa trọn kỳ)"
        n = (t1.year - t0.year) * 12 + t1.month - t0.month + 1
        if loai != "nam" and b >= a:  # kỳ liền trước: lùi cả khối n tháng (giống dashboard)
            a2 = cong_thang(a, -n)
            het = cuoi_thang(cong_thang(b.replace(day=1), -n))
            b2 = het if b == cuoi_thang(b) else min(het, het.replace(day=b.day) if b.day <= het.day else het)
            adj = (a2, b2, "kỳ liền trước")
    else:
        raise Loi(f"Không hiểu kỳ '{ma}'. Dùng: ytd, 7d, 30d, 90d, 12m, ngay-cuoi, ngay:YYYY-MM-DD, thang:YYYY-MM, "
                  "thang:YYYY-MM..YYYY-MM, quy:YYYY-Qn, nam:YYYY, tu:YYYY-MM-DD..YYYY-MM-DD")
    a = max(a, e.dau)
    b = min(b, cuoi)
    if a > b:
        raise Loi(f"Kỳ '{ma}' nằm ngoài dữ liệu (có số từ {ngay_vn(e.dau)} đến {ngay_vn(cuoi)})")
    ly = (lui_nam(a), lui_nam_cuoi(b))
    ky = {"ten": ten, "a": a, "b": b, "ly": ly if ly[0] >= e.dau else None}
    ky["adj"] = adj if adj and adj[0] >= e.dau else None
    return ky


# ---------------------------------------------------------------- bộ lọc

def khop(ds, q, loai, bi_danh=None, bo_tien_to=False):
    """Tên trong ds khớp q (không phân biệt dấu/hoa thường). Trả về chỉ số; mơ hồ hoặc không có → Loi."""
    nq = bo_dau(q)
    if bi_danh:
        nq = bi_danh.get(nq, nq)
    chuan = [bo_dau(x) for x in ds]
    if bo_tien_to:
        chuan = [re.sub(r"^(tinh|thanh pho|tp|vung)\s+", "", x) for x in chuan]
        nq = re.sub(r"^(tinh|thanh pho|tp|vung)\s+", "", nq)
    bang = [i for i, x in enumerate(chuan) if x == nq]
    if not bang:
        bang = [i for i, x in enumerate(chuan) if nq and (re.search(r"(^| )" + re.escape(nq) + r"( |$)", x))]
    if not bang:
        bang = [i for i, x in enumerate(chuan) if nq and nq in x]
    if len(bang) == 1:
        return bang[0]
    if not bang:
        raise Loi(f"Không có {loai} '{q}' trong dữ liệu. Danh sách: " + "; ".join(map(str, ds)))
    raise Loi(f"'{q}' khớp nhiều {loai}: " + "; ".join(str(ds[i]) for i in bang) + " — hãy chọn một")


def tach(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]


class Loc:
    def __init__(self, e, nhom, hang, loc_chieu, tinh):
        self.nhom = [khop(e.dm["nhom"], q, "nhóm hàng", BI_DANH_NHOM) for q in tach(nhom)]
        self.hang = [khop(e.dm["hang"], q, "hãng") for q in tach(hang)]
        okN = set(self.nhom) or set(range(len(e.dm["nhom"])))
        okH = set(self.hang) or set(range(len(e.dm["hang"])))
        self.okN = okN
        self.ok = {g for g in range(len(e.gbN)) if e.gbN[g] in okN and e.gbH[g] in okH}
        self.tat_ca = not self.nhom and not self.hang
        self.chieu = None  # (k, set giá trị)
        for x in loc_chieu or []:
            k, _, gt = x.partition("=")
            k = chuan_chieu(e, k)
            if k not in e.D["D"]:
                raise Loi(f"Không lọc được theo '{x}'")
            if self.chieu and self.chieu[0] != k:
                raise Loi("Chỉ lọc được một chiều (vd. vùng HOẶC chip) mỗi lần tra")
            vs = {khop(e.dm[k], q, CHIEU_TEN.get(k, k), bo_tien_to=k == "kv") for q in tach(gt)}
            self.chieu = (k, (self.chieu[1] if self.chieu else set()) | vs)
        self.tinh = [khop(sorted({r[4] for r in e.D["kho"] if r[4]}), q, "tỉnh/TP", bo_tien_to=True) for q in tach(tinh)]
        if self.tinh:
            ds = sorted({r[4] for r in e.D["kho"] if r[4]})
            self.tinh = {ds[i] for i in self.tinh}
            if self.hang or self.chieu:
                raise Loi("Số theo tỉnh/TP chỉ có theo nhóm hàng (chưa có theo hãng/chiều khác)")
        self.e = e

    def mo_ta(self):
        e = self.e
        p = []
        p.append("Nhóm hàng: " + (", ".join(e.dm["nhom"][i] for i in self.nhom) if self.nhom else "tất cả (gồm cả 'Đã sử dụng')"))
        p.append("Hãng: " + (", ".join(e.dm["hang"][i] for i in self.hang) if self.hang else "tất cả"))
        if self.chieu:
            k, vs = self.chieu
            p.append(f"{CHIEU_TEN.get(k, k)}: " + ", ".join(e.dm[k][v] for v in sorted(vs)))
        if self.tinh:
            p.append("Tỉnh/TP: " + ", ".join(sorted(self.tinh)) + " (theo siêu thị xuất hàng, gồm cả đơn online của siêu thị đó)")
        return " | ".join(p)


def chuan_chieu(e, k):
    k = bo_dau(k).replace(" ", "-")
    k = BI_DANH_THEO.get(k, k)
    if k in e.D["D"] or k in ("nhom", "hang", "nganh", "thang", "ngay", "tinh", "sieuthi", "loaishop", "sanpham"):
        return k
    for ck, ds in (e.meta.get("coCauNhom") or {}).items():
        for ma, ten in ds:
            if bo_dau(ten).replace(" ", "-") == k and ma in e.D["D"]:
                return ma
    raise Loi(f"Không có chiều '{k}'. Có: nhom, hang, nganh, thang, ngay, vung, kenh, khoang-gia, size, chip, ram, ai, "
              "gaming, phan-khuc, card, tinh, sieu-thi, loai-shop, san-pham, " + ", ".join(
                  ma for ma in e.D["D"] if ma not in CHIEU_TEN and ma != "lt_card"))


# ---------------------------------------------------------------- cộng số

def kpi(e, a, b, L):
    """Tổng trong [a, b] (date) theo bộ lọc. Trả về dict hoặc None nếu a ngoài dữ liệu."""
    if a is None:
        return None
    C = e.D["C"]
    ia, ib = e.i(a), e.i(b)
    if L.chieu or L.tinh:
        return kpi_phu(e, a, b, L)
    lo, hi = bisect_left(C["d"], ia), bisect_right(C["d"], ib)
    t = [0.0] * 5
    for r in range(lo, hi):
        if C["g"][r] in L.ok:
            t[0] += C["dt"][r]; t[1] += C["sl"][r]; t[2] += C["tg"][r]; t[3] += C["ol"][r]; t[4] += C["don"][r]
    dv = e.dv
    if L.tat_ca:
        t[4] = sum(e.D["donNgay"][max(0, ia):ib + 1])
    d = t[0] * dv
    return {"dt": d, "sl": t[1], "don": t[4], "don_chinh_xac": L.tat_ca, "tg": t[2] * dv, "ol": t[3] * dv,
            "gia": d / t[1] if t[1] > 0 else None, "tyTG": t[2] * dv / d if d else None, "tyOL": t[3] * dv / d if d else None}


def kpi_phu(e, a, b, L):
    if L.tinh:
        st = cong_st(e, a, b, L)
        if st is None:
            return {"thieu": True}
        dtt = slt = 0
        for s, v in st.items():
            if e.D["kho"][s][4] in L.tinh:
                dtt += v[0]; slt += v[1]
        return {"dt": dtt, "sl": slt, "gia": dtt / slt if slt > 0 else None}
    k, vs = L.chieu
    rows, du = quet_lai(e, k, a, b)
    if not du:
        return {"thieu": True}
    dtt = slt = 0
    for T, r in rows:
        if T["g"][r] in L.ok and T["v"][r] in vs:
            dtt += T["dt"][r]; slt += T["sl"][r]
    dtt *= e.dv
    return {"dt": dtt, "sl": slt, "gia": dtt / slt if slt > 0 else None}


def quet_lai(e, k, a, b):
    """Khối lai (D[k] hoặc P): tháng trọn dùng số tháng, phần lẻ dùng số từng ngày. Trả về (dòng, đủ số?)."""
    X = e.D["P"] if k == "P" else e.D["D"][k]
    iM, iN = e.chi_muc(k, X)
    ia, ib = max(0, e.i(a)), min(e.cuoi, e.i(b))
    out, du = [], True
    for mi in range(e.thang_cua(ia), e.thang_cua(ib) + 1):
        ms, me = e.khoang_thang(mi)
        ms, me = max(ms, 0), min(me, e.cuoi)
        if ia <= ms and ib >= me:
            out += [(X["M"], r) for r in iM.get(mi, [])]
            continue
        for d in range(max(ia, ms), min(ib, me) + 1):
            if d not in e.chi_tiet:
                du = False
            out += [(X["N"], r) for r in iN.get(d, [])]
    return out, du


def cong_st(e, a, b, L):
    """Siêu thị: {stt kho: [dt, sl, dt online, sl online]} (đồng) hoặc None nếu kỳ không có số theo siêu thị."""
    ST, kq = e.D["ST"], defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])

    def cong(bang):
        for n, ds in (bang or {}).items():
            if int(n) not in L.okN:
                continue
            for r in ds:
                x = kq[r[0]]
                x[0] += r[1] * e.dv; x[1] += r[2]
                if len(r) > 3:
                    x[2] += r[3] * e.dv; x[3] += r[4]

    def tim(x, y):
        return next((R for R in ST["R"] if R["tu"] == x and R["den"] == y), None)

    ia, ib = max(0, e.i(a)), min(e.cuoi, e.i(b))
    R = tim(ia, ib)
    if R:
        cong(R["n"])
        return kq
    for mi in range(e.thang_cua(ia), e.thang_cua(ib) + 1):
        ms, me = e.khoang_thang(mi)
        ms, me = max(ms, 0), min(me, e.cuoi)
        if ia <= ms and ib >= me:
            cong(ST["M"].get(str(mi)))
            continue
        R = tim(max(ia, ms), min(ib, me))
        if not R:
            return None
        cong(R["n"])
    return kq


def phan_ra(e, k, a, b, L):
    """{tên: [dt, sl]} theo chiều k trong [a, b]; None nếu không đủ số. Thứ 2: ghi chú phạm vi."""
    if a is None:
        return None, ""
    dv = e.dv
    kq = defaultdict(lambda: [0.0, 0.0])
    if k in ("nhom", "hang", "nganh") and not (L.chieu or L.tinh):
        C = e.D["C"]
        lo, hi = bisect_left(C["d"], e.i(a)), bisect_right(C["d"], e.i(b))
        for r in range(lo, hi):
            g = C["g"][r]
            if g in L.ok:
                n = e.gbN[g]
                ten = e.dm["nhom"][n] if k == "nhom" else e.dm["hang"][e.gbH[g]] if k == "hang" else e.dm["nganh"][n]
                x = kq[ten]
                x[0] += C["dt"][r] * dv; x[1] += C["sl"][r]
        return kq, ""
    if k in ("tinh", "sieuthi", "loaishop") or L.tinh:
        if k not in ("tinh", "sieuthi", "loaishop", "nhom"):
            raise Loi("Lọc theo tỉnh chỉ phân ra được theo: nhom, sieu-thi, loai-shop")
        if k == "nhom":  # tỉnh × nhóm: cộng từng nhóm riêng
            for n in sorted(L.okN):
                L2 = Loc.__new__(Loc)
                L2.__dict__.update(L.__dict__, okN={n})
                st = cong_st(e, a, b, L2)
                if st is None:
                    return None, ""
                v = [sum(x[i] for s, x in st.items() if e.D["kho"][s][4] in L.tinh) for i in (0, 1)]
                if v[0] or v[1]:
                    kq[e.dm["nhom"][n]] = v
            return kq, ""
        if L.hang:
            raise Loi("Số theo siêu thị/tỉnh chưa có theo hãng (chỉ theo nhóm hàng)")
        st = cong_st(e, a, b, L)
        if st is None:
            return None, ""
        vung_loc = None
        if L.chieu:
            if L.chieu[0] != "kv":
                raise Loi("Theo tỉnh/siêu thị chỉ lọc thêm được theo vùng")
            vung_loc = {e.dm["kv"][v] for v in L.chieu[1]}
        for s, x in st.items():
            kho = e.D["kho"][s]
            if L.tinh and kho[4] not in L.tinh:
                continue
            if k == "tinh":
                ten = kho[4] or "Chưa rõ tỉnh"
                if vung_loc:  # vùng → tỉnh: phần online vào "Vùng Online", phần còn lại vào vùng của siêu thị
                    if (kho[3] or "Chưa phân loại") in vung_loc:
                        kq[ten][0] += x[0] - x[2]; kq[ten][1] += x[1] - x[3]
                    if "Vùng Online" in vung_loc:
                        kq[ten][0] += x[2]; kq[ten][1] += x[3]
                    continue
            elif k == "sieuthi":
                if vung_loc and (kho[3] or "") not in vung_loc:
                    continue
                ten = kho[1]
            else:
                if vung_loc and (kho[3] or "") not in vung_loc:
                    continue
                ten = kho[2] or "Chưa phân loại"
            kq[ten][0] += x[0]; kq[ten][1] += x[1]
        return kq, ("Theo siêu thị xuất hàng (gồm cả đơn online do siêu thị đó xuất)" if k != "tinh" or not vung_loc else
                    "Vùng → tỉnh: phần đơn online tính vào 'Vùng Online' theo tỉnh của siêu thị xuất")
    if k == "sanpham":
        rows, du = quet_lai(e, "P", a, b)
        if not du:
            return None, ""
        for T, r in rows:
            s = e.D["sp"][T["p"][r]]
            if (s[2] < 0 and L.nhom) or (s[2] >= 0 and s[2] not in L.okN):
                continue
            if (s[3] < 0 and L.hang) or (s[3] >= 0 and L.hang and s[3] not in L.hang):
                continue
            x = kq[f"{s[1]} [{s[0]}]"]
            x[0] += T["dt"][r] * dv; x[1] += T["sl"][r]
        return kq, ""
    # chiều trong D (có lọc chiều thì phân ra nhóm/hãng từ chính chiều đó)
    kk = L.chieu[0] if L.chieu else k
    if L.chieu and k not in ("nhom", "hang", "nganh", kk):
        raise Loi(f"Đang lọc theo {CHIEU_TEN.get(kk, kk)} thì chỉ phân ra được theo nhóm hàng / hãng")
    rows, du = quet_lai(e, kk, a, b)
    if not du:
        return None, ""
    vs = L.chieu[1] if L.chieu else None
    for T, r in rows:
        g, v = T["g"][r], T["v"][r]
        if g not in L.ok or (vs and v not in vs):
            continue
        n = e.gbN[g]
        ten = (e.dm[kk][v] if k == kk else e.dm["nhom"][n] if k == "nhom" else
               e.dm["hang"][e.gbH[g]] if k == "hang" else e.dm["nganh"][n])
        x = kq[ten]
        x[0] += T["dt"][r] * dv; x[1] += T["sl"][r]
    ghi = "Chỉ tính dòng ngành Laptop (hàng mới)" if kk in CHI_LAPTOP else ""
    if kk == "kv":
        ghi = "Đơn online gom vào 'Vùng Online', không tính vào vùng của siêu thị xuất"
    return kq, ghi


# ---------------------------------------------------------------- lệnh

def in_kpi(ten, x, y, ten_y):
    if x is None:
        return
    if x.get("thieu"):
        print(f"{ten}: KHÔNG ĐỦ SỐ cho kỳ này ở mức chi tiết này (ngoài 180 ngày gần nhất chỉ có số theo tháng trọn; "
              "số theo tỉnh/siêu thị chỉ có theo tháng trọn và kỳ 7/30/90 ngày)")
        return
    dong = [f"Doanh thu {tien(x['dt'])}", f"Số lượng {so(x['sl'])}", f"Giá bán TB {gia(x['gia'])}"]
    if y and not y.get("thieu"):
        dong = [f"Doanh thu {tien(x['dt'])} ({ten_y} {tien(y['dt'])}; {tang(x['dt'], y['dt'])})",
                f"Số lượng {so(x['sl'])} ({ten_y} {so(y['sl'])}; {tang(x['sl'], y['sl'])})",
                f"Giá bán TB {gia(x['gia'])} ({ten_y} {gia(y['gia'])}; {tang(x['gia'], y['gia'])})"]
    if "don" in x:
        nhan = "Số đơn" if x["don_chinh_xac"] else "Số đơn (cộng theo nhóm/hãng, 1 đơn nhiều nhóm có thể đếm 2 lần)"
        dong.append(f"{nhan} {so(x['don'])}" + (f" ({ten_y} {so(y['don'])}; {tang(x['don'], y['don'])})" if y and "don" in y else ""))
        for kh, nh in (("tyTG", "Tỷ lệ trả góp (theo doanh thu)"), ("tyOL", "Tỷ lệ online (theo doanh thu)")):
            dong.append(f"{nh} {pt(x[kh])}" + (f" ({ten_y} {pt(y[kh])}; {diem(x[kh], y[kh])})" if y and kh in y else ""))
    print(f"{ten}:")
    for d in dong:
        print("  - " + d)


def lenh_so(e, a):
    ky = tao_ky(e, a.ky)
    L = Loc(e, a.nhom, a.hang, a.loc, a.tinh)
    ss = tao_ky(e, a.so_voi) if a.so_voi else None
    print(f"KỲ: {ky['ten']}: {ngay_vn(ky['a'])} – {ngay_vn(ky['b'])}")
    if ky["ly"]:
        print(f"CÙNG KỲ NĂM TRƯỚC: {ngay_vn(ky['ly'][0])} – {ngay_vn(ky['ly'][1])}")
    else:
        print("CÙNG KỲ NĂM TRƯỚC: không có (trước ngày đầu dữ liệu)")
    print(f"PHẠM VI: {L.mo_ta()}")
    nguon(e)
    x = kpi(e, ky["a"], ky["b"], L)
    y = kpi(e, *ky["ly"], L) if ky["ly"] else None
    in_kpi("TỔNG", x, y, "cùng kỳ")
    so_sanh = None
    if ss:
        so_sanh = (ss["a"], ss["b"], f"{ss['ten']} ({ngay_vn(ss['a'])} – {ngay_vn(ss['b'])})")
    elif ky["adj"]:
        so_sanh = ky["adj"]
    if so_sanh:
        z = kpi(e, so_sanh[0], so_sanh[1], L)
        in_kpi(f"SO VỚI {so_sanh[2]} ({ngay_vn(so_sanh[0])} – {ngay_vn(so_sanh[1])})", x, z, "kỳ so sánh")
    if not a.theo:
        return
    k = chuan_chieu(e, a.theo)
    if k == "thang":
        return chuoi_thang(e, ky, L)
    if k == "ngay":
        return chuoi_ngay(e, ky, L)
    hien, ghi = phan_ra(e, k, ky["a"], ky["b"], L)
    truoc, _ = phan_ra(e, k, *ky["ly"], L) if ky["ly"] else (None, "")
    ten_k = {"nhom": "Nhóm hàng", "hang": "Hãng", "nganh": "Ngành", "tinh": "Tỉnh/TP", "sieuthi": "Siêu thị",
             "loaishop": "Loại shop", "sanpham": "Sản phẩm"}.get(k) or CHIEU_TEN.get(k) or k
    print(f"\nTHEO {ten_k.upper()}" + (f" — {ghi}" if ghi else ""))
    if hien is None:
        print("  KHÔNG ĐỦ SỐ: kỳ này không có số chi tiết theo chiều này (ngoài 180 ngày gần nhất chỉ có tháng trọn; "
              "tỉnh/siêu thị chỉ có tháng trọn và kỳ 7/30/90 ngày). Hãy hỏi theo tháng trọn hoặc 7/30/90 ngày.")
        return
    if ky["ly"] and truoc is None:
        print("  (Cùng kỳ năm trước không đủ số chi tiết theo chiều này — chỉ có số kỳ này)")
    T = sum(v[0] for v in hien.values())
    Ty = sum(v[0] for v in truoc.values()) if truoc else None
    thu_tu = e.dm.get("kgThuTu") if k == "kg" else None
    ds = sorted(hien, key=(lambda t: thu_tu.index(t) if t in thu_tu else 99) if thu_tu else (lambda t: -hien[t][0]))
    top = a.top if a.top and a.top > 0 and not thu_tu else len(ds)  # khoảng giá: luôn đủ các khoảng, theo thứ tự giá
    print(f"  Tổng phần này: {tien(T)}" + (f" (cùng kỳ {tien(Ty)}; {tang(T, Ty)})" if Ty is not None else ""))
    for i, t in enumerate(ds[:top], 1):
        d, s = hien[t]
        dong = f"  {i}. {t}: {tien(d)}, tỷ trọng {pt(d / T if T else None)}, SL {so(s)}, giá TB {gia(d / s if s > 0 else None)}"
        if truoc is not None:
            dy = truoc.get(t, [0, 0])[0]
            dong += f" | cùng kỳ {tien(dy)}, tỷ trọng {pt(dy / Ty if Ty else None)}; tăng trưởng {tang(d, dy)}; tỷ trọng {diem(d / T if T else None, dy / Ty if Ty else None)}"
        print(dong)
    if len(ds) > top:
        con = sum(hien[t][0] for t in ds[top:])
        print(f"  … còn {len(ds) - top} dòng khác, cộng {tien(con)} ({pt(con / T if T else None)})")
    if truoc:
        mat = [t for t in truoc if t not in hien and truoc[t][0]]
        if mat:
            print("  Có ở cùng kỳ nhưng kỳ này không bán: " + ", ".join(f"{t} ({tien(truoc[t][0])})" for t in mat[:10]))
    gop = {"ai": ("Laptop AI (gộp mọi loại trừ 'Laptop thường')", lambda t: t.lower() not in KHONG_AI),
           "pk": ("Laptop Gaming", lambda t: "gaming" in t.lower() and "non" not in t.lower())}.get(k)
    if gop:
        g1 = sum(v[0] for t, v in hien.items() if gop[1](t))
        g0 = sum(v[0] for t, v in truoc.items() if gop[1](t)) if truoc else None
        print(f"  => {gop[0]}: {tien(g1)}, tỷ trọng {pt(g1 / T if T else None)}" +
              (f" | cùng kỳ {tien(g0)}, tỷ trọng {pt(g0 / Ty if Ty else None)}; tỷ trọng {diem(g1 / T if T else None, g0 / Ty if Ty else None)}; tăng trưởng {tang(g1, g0)}" if g0 is not None else ""))


def chuoi_thang(e, ky, L):
    print("\nTHEO THÁNG (doanh thu | số lượng | cùng kỳ năm trước | tăng trưởng):")
    d = ky["a"]
    while d <= ky["b"]:
        a, b = max(d, ky["a"]), min(cuoi_thang(d), ky["b"])
        x = kpi(e, a, b, L)
        ly = (lui_nam(a), lui_nam_cuoi(b))
        y = kpi(e, *ly, L) if ly[0] >= e.dau else None
        if x.get("thieu"):
            print(f"  {d:%m/%Y}: không đủ số chi tiết")
        else:
            them = " (chưa trọn tháng, đến " + ngay_vn(b) + ")" if b < cuoi_thang(d) else ""
            print(f"  {d:%m/%Y}{them}: {tien(x['dt'])} | SL {so(x['sl'])}" +
                  (f" | cùng kỳ {tien(y['dt'])} | {tang(x['dt'], y['dt'])}" if y and not y.get("thieu") else ""))
        d = cong_thang(d, 1)


def chuoi_ngay(e, ky, L):
    if (ky["b"] - ky["a"]).days > 92:
        raise Loi("Theo ngày chỉ cho kỳ tối đa 93 ngày")
    print("\nTHEO NGÀY (doanh thu | số lượng | cùng ngày năm trước | cùng thứ tuần trước):")
    d = ky["a"]
    while d <= ky["b"]:
        x = kpi(e, d, d, L)
        if x.get("thieu"):
            print(f"  {ngay_vn(d)}: không đủ số chi tiết")
        else:
            y = kpi(e, lui_nam(d), lui_nam(d), L) if lui_nam(d) >= e.dau else None
            w = kpi(e, d - dt.timedelta(days=7), d - dt.timedelta(days=7), L) if d - dt.timedelta(days=7) >= e.dau else None
            print(f"  {ngay_vn(d)} ({['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'][d.weekday()]}): {tien(x['dt'])} | SL {so(x['sl'])}" +
                  (f" | năm trước {tien(y['dt'])} ({tang(x['dt'], y['dt'])})" if y and not y.get("thieu") else "") +
                  (f" | tuần trước {tien(w['dt'])} ({tang(x['dt'], w['dt'])})" if w and not w.get("thieu") else ""))
        d += dt.timedelta(days=1)


def nguon(e):
    m = e.meta
    print(f"NGUỒN: dashboard dựng lúc {m['taoLuc'].replace('T', ' ')}, số chốt đến hết ngày {ngay_vn(e.cuoi_ngay)}"
          + (f"; đối chiếu độc lập với Excel gốc lần cuối {m['doiChieu']['luc'][:10]}: "
             f"{'ĐẠT' if m['doiChieu'].get('dat') else 'CÓ LỆCH'} ({m['doiChieu'].get('soLech', '?')} lệch/{m['doiChieu'].get('soChiSo', '?')} chỉ số)"
             if m.get("doiChieu") else ""))


def lenh_thong_tin(e, a):
    m, dm = e.meta, e.dm
    nguon(e)
    print(f"Dữ liệu từ {ngay_vn(e.dau)} đến {ngay_vn(e.cuoi_ngay)}. Tiền là doanh thu (cột DOANH THU CUỐI), không có lãi gộp/giá vốn.")
    print("Chi tiết từng ngày: 180 ngày gần nhất + cùng kỳ năm trước của 30 ngày gần nhất / tháng đang dở; ngoài ra chỉ có số theo tháng (tổng/nhóm/hãng thì luôn có từng ngày).")
    print("Nhóm hàng: " + "; ".join(f"{n} (ngành {dm['nganh'][i]})" for i, n in enumerate(dm["nhom"])))
    print("Hãng: " + ", ".join(dm["hang"]))
    for k in CHIEU_TEN:
        print(f"{CHIEU_TEN[k]} [{k}]: " + ", ".join(dm[k]))
    for nhom, ds in (m.get("coCauNhom") or {}).items():
        print(f"Cơ cấu riêng nhóm {nhom}: " + "; ".join(f"{ten} [{ma}]: {', '.join(dm.get(ma, []))}" for ma, ten in ds))
    print(f"Tỉnh/TP: {len({r[4] for r in e.D['kho'] if r[4]})} tỉnh; siêu thị: {len(e.D['kho'])}; loại shop: {', '.join(e.D['loaiShop'])}")
    td = m.get("theoDoi") or {}
    if td:
        print("Target: " + ("từ file target" if td.get("nguon") == "file" else
                            "TẠM = thực tế cùng kỳ năm trước × (1 + %s) vì chưa có file target" % pt(td.get("tangTruong", 0))
                            if td.get("nguon") == "cungKy" else "một phần từ file, phần còn lại tạm = cùng kỳ năm trước"))
    hn = m.get("homNay")
    print(f"Số tạm hôm nay: {'có, ngày ' + ngay_vn(dt.date.fromisoformat(hn['ngay'])) + ' lúc ' + hn['gio'] if hn else 'không có'}")
    if m.get("canhBao"):
        print("CẢNH BÁO DỮ LIỆU: " + " | ".join(m["canhBao"]))


DEN = {"xanh": "xanh (chắc về target)", "vang": "vàng (có khả năng về)", "do": "đỏ (nguy cơ hụt)", "kho": "khó về", None: "không xếp đèn (tham khảo)"}


def lenh_target(e, a):
    td = e.meta.get("theoDoi")
    if not td:
        raise Loi("Dashboard chưa có số theo dõi target")
    m = "sl" if a.chi_tieu == "sl" else "dt"
    f = tien if m == "dt" else so
    nguon(e)
    print("NGUỒN TARGET: " + ("file target" if td["nguon"] == "file" else
                              f"TẠM = thực tế cùng kỳ năm trước × (1 + {pt(td.get('tangTruong', 0))}) — CHƯA có file target chính thức"
                              if td["nguon"] == "cungKy" else "một phần file target, phần còn lại tạm = cùng kỳ năm trước"))
    cuoi = e.cuoi_ngay
    ky_ten = {"thang": f"tháng {cuoi:%m/%Y} (đã qua {td['thang']['k']}/{td['thang']['n']} ngày)",
              "quy": f"quý {td['quy']['q']}/{cuoi.year} (đã qua {td['quy']['k']}/{td['quy']['n']} ngày)",
              "nam": f"năm {cuoi.year}"}
    print(f"SỐ ĐẾN HẾT {ngay_vn(cuoi)} | Chỉ tiêu: {'doanh thu' if m == 'dt' else 'số lượng'}")
    chieu = a.chieu or "tong"
    if chieu == "tong":
        dong = [td["tong"]]
    else:
        dong = td.get(chieu) or []
        if a.ten:
            ten = a.ten
            cha = [r for r in dong if bo_dau(ten) in bo_dau(r["ten"])]
            if not cha:
                con = [(r, c) for r in dong for c in r.get("con", []) if bo_dau(ten) in bo_dau(c["ten"])]
                if not con:
                    raise Loi(f"Không có dòng target '{ten}'. Có: " + "; ".join(r["ten"] for r in dong))
                dong = [dict(c, ten=f"{c['ten']} (trong {r['ten']})") for r, c in con]
            else:
                dong = cha[:1]
                dong += [dict(c, ten=f"  {c['ten']} (trong {cha[0]['ten']})") for c in cha[0].get("con", [])]
    for ky in ([a.ky] if a.ky else ["thang", "quy", "nam"]):
        print(f"\n== {ky_ten[ky].upper()} ==")
        for r in dong:
            x = (r.get(m) or {}).get(ky)
            if not x:
                continue
            t, act = x.get("t"), x.get("a")
            dat = act / t if t else None
            s = f"- {r['ten']}: target {f(t)}, thực tế {f(act)} = đạt {pt(dat)} target; tiến độ chuẩn theo mùa vụ {pt(x.get('td'))}"
            if dat is not None and x.get("td") is not None:
                s += f" ({'nhanh' if dat >= x['td'] else 'chậm'} hơn chuẩn {diem(dat, x['td']).lstrip('+−')})"
            if x.get("can") is not None:
                s += f"; cần bán {f(x['can'])}/ngày, đang bán {f(x.get('dang'))}/ngày"
            if x.get("f") is not None:
                s += f"; dự kiến cuối kỳ {f(x['f'])} (khoảng {f(x.get('lo'))} – {f(x.get('hi'))})"
            s += f"; đèn {DEN.get(x.get('den'), x.get('den'))}"
            print(s)


def lenh_hom_nay(e, a):
    hn = e.meta.get("homNay")
    if not hn:
        print(f"KHÔNG CÓ số tạm hôm nay (chưa có file bot xuất trong ngày sau ngày chốt {ngay_vn(e.cuoi_ngay)}).")
        return
    dv = e.dv
    ss = hn.get("ngaySoSanh") or []
    thu = ("thứ Hai", "thứ Ba", "thứ Tư", "thứ Năm", "thứ Sáu", "thứ Bảy", "Chủ nhật")[dt.date.fromisoformat(hn["ngay"]).weekday()]
    moc = f"{thu} thường ngày cùng giờ"
    print(f"SỐ TẠM (CHƯA CHỐT) ngày {ngay_vn(dt.date.fromisoformat(hn['ngay']))} đến {hn['gio']}, từ file bot xuất trong ngày; "
          "chỉ tính dòng đã có nhóm hàng; so với " +
          (f"{moc} = mức giữa của {len(ss)} {thu} trước ({', '.join(ngay_vn(dt.date.fromisoformat(d)) for d in ss)}; "
           + ("bỏ ngày cao nhất và thấp nhất, trung bình 2 ngày còn lại" if len(ss) == 4 else "trung bình các ngày có")
           + "; số chốt, tính riêng từng nhóm / hãng rồi cộng)" if ss else "– (không có số cùng thứ 4 tuần trước)"))
    chon = {e.dm["nhom"][khop(e.dm["nhom"], q, "nhóm hàng", BI_DANH_NHOM)] for q in tach(a.nhom)}
    T = [0, 0, 0, 0]
    for n, d, s, d0, s0, hang in hn["nhom"]:
        T[0] += d; T[1] += s; T[2] += d0 or 0; T[3] += s0 or 0
        if chon and n not in chon:
            continue
        print(f"- {n}: {tien(d * dv)}, SL {so(s)}" + (f" | {moc} {tien(d0 * dv)}, SL {so(s0)}; {tang(d, d0)}" if d0 is not None else ""))
        if chon:
            for h, hd, hs, hd0, hs0 in hang:
                print(f"    · {h}: {tien(hd * dv)}, SL {so(hs)}" + (f" | {moc} {tien(hd0 * dv)}, SL {so(hs0)}; {tang(hd, hd0)}" if hd0 is not None else ""))
    if not chon:
        print(f"TỔNG TẠM: {tien(T[0] * dv)}, SL {so(T[1])}" + (f" | {moc} {tien(T[2] * dv)}, SL {so(T[3])}; {tang(T[0], T[2])}" if ss else ""))


def lenh_du_bao(e, a):
    db = e.meta.get("duBao") or {}
    nguon(e)
    cuoi = e.cuoi_ngay
    for ten, x in db.items():
        pham_vi = "mọi nhóm hàng (gồm Đã sử dụng)" if ten == "Tổng" else "nhóm Laptop hàng mới"
        print(f"\n== {ten.upper()} ({pham_vi}) ==")
        t = x.get("thang")
        if t:
            print(f"- Dự báo doanh thu cả tháng {cuoi:%m/%Y}: {tien(t['dt']['f'])} (khoảng 5–95%: {tien(t['dt']['lo'])} – {tien(t['dt']['hi'])}); "
                  f"số lượng {so(t['sl']['f'])}; sai số kiểm thử (WAPE) {pt(t.get('wape'))}" +
                  (f"; ĐỘ TIN THẤP: {', '.join(t['doTinThap'])}" if t.get("doTinThap") else ""))
        n = x.get("nam")
        if n:
            print(f"- Dự báo doanh thu cả năm {cuoi.year}: {tien(n['dt']['f'])} (khoảng {tien(n['dt']['lo'])} – {tien(n['dt']['hi'])}); WAPE {pt(n.get('wape'))}")
        if x.get("tienDo") is not None:
            print(f"- Tiến độ năm theo mùa vụ năm trước (phần doanh thu năm thường đã bán tới ngày này): {pt(x['tienDo'])}")


# ---------------------------------------------------------------- tồn kho / hàng đặt (bản gộp của scripts/ton_kho.py)

GIO_CHUP_CUOI_NGAY = 20  # như tinh_ton.py dự án Dell: ảnh tồn xuất từ giờ này = tồn cuối ngày chụp, bán tính đến chính ngày đó
TEN_THEO_TON = {"nhom": "nhóm hàng", "hang": "hãng", "vung": "vùng", "sanpham": "sản phẩm", "tuoi": "tuổi tồn",
                "trangthai": "trạng thái nhập"}
BI_DANH_THEO_TON = {"nhom-hang": "nhom", "thuong-hieu": "hang", "kv": "vung", "khu-vuc": "vung", "san-pham": "sanpham",
                    "sp": "sanpham", "trang-thai": "trangthai"}


def nap_ton(can):
    """Bản gộp tồn/PO + cảnh báo nếu file nguồn mới hơn. can: 'ton' | 'po'."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ton_kho
    ch = cau_hinh()
    try:
        with open(os.path.join(ch["thuMucKetQua"], ton_kho.TEN_FILE), encoding="utf-8") as f:
            K = json.load(f)
    except (OSError, ValueError):
        K = {}
    if not K.get(can):
        raise Loi("KHÔNG ĐỦ SỐ: chưa có số " + ("tồn kho" if can == "ton" else "hàng đặt / PO") +
                  " (chưa gộp được file nguồn trong 'Cập nhật TSKB')")
    try:
        cu = ch.get("thuMucTSKB") and ton_kho.can_doc_lai(ch["thuMucTSKB"], ch["thuMucKetQua"])
    except OSError:
        cu = False
    return K, ("⚠ Có file tồn/PO mới hơn bản đang dùng (đang gộp hoặc gộp ở lần dựng dashboard tới); số dưới đây theo file ghi trên"
               if cu else "")


class LocTon:
    """Lọc nhóm / hãng / vùng theo tên (khớp cả tên của dashboard: hãng có trên dashboard mà không còn tồn → tồn 0)."""

    def __init__(self, K, e, nhom, hang, vung):
        dm = K["dm"]
        ds = lambda a, b: sorted(set(a) | set(b))  # noqa: E731
        tn = ds(dm["nhom"], e.dm["nhom"] if e else [])
        th = ds(dm["hang"], e.dm["hang"] if e else [])
        tv = ds(dm["vung"], [v for v in (e.dm["kv"] if e else []) if v != "Vùng Online"])
        self.nhom = {tn[khop(tn, q, "nhóm hàng", BI_DANH_NHOM)] for q in tach(nhom)}
        self.hang = {th[khop(th, q, "hãng")] for q in tach(hang)}
        self.vung = {tv[khop(tv, q, "vùng", bo_tien_to=True)] for q in tach(vung)}
        self.dm = dm

    def ok(self, s, iv):
        return ((not self.nhom or self.dm["nhom"][s[2]] in self.nhom) and (not self.hang or self.dm["hang"][s[3]] in self.hang)
                and (not self.vung or self.dm["vung"][iv] in self.vung))

    def mo_ta(self):
        return " | ".join([
            "Nhóm hàng: " + (", ".join(sorted(self.nhom)) or "tất cả"), "Hãng: " + (", ".join(sorted(self.hang)) or "tất cả"),
            "Vùng: " + (", ".join(sorted(self.vung)) or "tất cả")]) + " (hàng mới; không gồm Apple, như dashboard)"


def khoa_theo(theo, dm, s, iv):
    return {"": "", "nhom": dm["nhom"][s[2]], "hang": dm["hang"][s[3]], "vung": dm["vung"][iv],
            "sanpham": f"{s[1]} [{s[0]}]"}[theo]


def ngay_ton_d(K):
    chup = dt.datetime.fromisoformat(K["ton"]["chupLuc"])
    return chup, chup.date() - dt.timedelta(days=0 if chup.hour >= GIO_CHUP_CUOI_NGAY else 1)


def ban_cho_ton(e, D, L, theo):
    """SL bán (ròng) 7 và 30 ngày đến D, cùng phạm vi hàng mới: {khóa: [b7, b30]}. Trả (dict | None, ghi chú)."""
    if e is None:
        return None, "không đọc được số bán của dashboard"
    if D > e.cuoi_ngay:
        return None, f"số bán mới đến {ngay_vn(e.cuoi_ngay)}, chưa có ngày {ngay_vn(D)}"
    okN = {i for i, n in enumerate(e.dm["nhom"]) if (n in L.nhom if L.nhom else
                                                     n != "Đã sử dụng" and "software" not in n.lower())}
    okH = {i for i, h in enumerate(e.dm["hang"]) if not L.hang or h in L.hang}
    cua_so = ((D - dt.timedelta(days=6), D), (D - dt.timedelta(days=29), D))
    kq = defaultdict(lambda: [0.0, 0.0])
    if L.vung or theo == "vung":  # theo siêu thị xuất (gồm đơn online siêu thị đó xuất), vùng của siêu thị
        if L.hang or theo in ("hang", "sanpham"):
            return None, "số bán theo vùng (siêu thị) chưa có theo hãng / sản phẩm"
        for j, (a, b) in enumerate(cua_so):
            for n in (sorted(okN) if theo == "nhom" else [None]):
                L2 = Loc.__new__(Loc)
                L2.okN = {n} if n is not None else okN
                st = cong_st(e, a, b, L2)
                if st is None:
                    return None, "số bán theo siêu thị chỉ có cho 7/30 ngày đến ngày chốt dashboard"
                for s, x in st.items():
                    v = e.D["kho"][s][3]
                    if L.vung and v not in L.vung:
                        continue
                    kq[e.dm["nhom"][n] if theo == "nhom" else v if theo == "vung" else ""][j] += x[1]
        return kq, "bán theo siêu thị xuất hàng (gồm đơn online do siêu thị đó xuất)"
    if theo == "sanpham":
        for j, (a, b) in enumerate(cua_so):
            rows, du = quet_lai(e, "P", a, b)
            if not du:
                return None, "không đủ số bán chi tiết theo sản phẩm"
            for T, r in rows:
                s = e.D["sp"][T["p"][r]]
                kq[str(s[0])][j] += T["sl"][r]
        return kq, ""
    C = e.D["C"]
    lo, hi = bisect_left(C["d"], e.i(cua_so[1][0])), bisect_right(C["d"], e.i(D))
    i7 = e.i(cua_so[0][0])
    for r in range(lo, hi):
        g = C["g"][r]
        if e.gbN[g] in okN and e.gbH[g] in okH:
            k = {"": "", "nhom": e.dm["nhom"][e.gbN[g]], "hang": e.dm["hang"][e.gbH[g]]}.get(theo, "")
            kq[k][1] += C["sl"][r]
            if C["d"][r] >= i7:
                kq[k][0] += C["sl"][r]
    return kq, ""


def ngay_ton_txt(sl, ban, n):
    if ban is None:
        return "–"
    return _vn(sl / (ban / n), 1) if ban > 0 else ("không bán trong kỳ" if sl > 0 else "–")


def lenh_ton(a):
    K, canh = nap_ton("ton")
    try:
        e = nap()
    except (Loi, OSError, ValueError):
        e = None
    L = LocTon(K, e, a.nhom, a.hang, a.vung)
    theo = BI_DANH_THEO_TON.get(bo_dau(a.theo or "").replace(" ", "-"), bo_dau(a.theo or "").replace(" ", "-"))
    if theo not in ("", "nhom", "hang", "vung", "sanpham", "tuoi"):
        raise Loi("--theo của lệnh ton: nhom, hang, vung, san-pham, tuoi")
    chup, D = ngay_ton_d(K)
    T = K["ton"]
    print(f"TỒN KHO: số chụp lúc {chup:%H:%M} ngày {ngay_vn(chup)} (file {T['file']}) = tồn cuối ngày {ngay_vn(D)}, "
          "KHÔNG phải tồn lúc này. Giá trị = giá vốn (chưa VAT).")
    print(f"PHẠM VI: {L.mo_ta()}")
    if canh:
        print(canh)
    nhom_tuoi = K["nhomTuoi"]
    gop = defaultdict(lambda: [0.0] * 10)  # SL, vốn, tổng tuổi×SL, SL có tuổi, 5 nhóm tuổi, vốn > 90 ngày (ước)
    k_theo = theo if theo in ("nhom", "hang", "vung", "sanpham") else ""
    for r in T["dong"]:
        s = K["dm"]["sp"][r[0]]
        if not L.ok(s, r[1]):
            continue
        for k in {"", khoa_theo(k_theo, K["dm"], s, r[1])}:
            x = gop[k]
            for i in range(9):
                x[i] += r[2 + i]
            x[9] += r[3] / r[2] * (r[9] + r[10]) if r[2] else 0
    t = gop.get("")
    if not t or t[0] <= 0:
        print("TỔNG: tồn 0 — không có dòng tồn nào trong phạm vi này lúc chụp")
        return
    b_tong, ghi_tong = ban_cho_ton(e, D, L, "")
    ban, ghi_ban = ban_cho_ton(e, D, L, k_theo) if k_theo else (b_tong, ghi_tong)
    bt = b_tong.get("", [0, 0]) if b_tong is not None else None
    a7, a30 = D - dt.timedelta(days=6), D - dt.timedelta(days=29)
    tren90 = lambda x: x[7] + x[8]  # noqa: E731
    print("TỔNG:")
    print(f"  - Tồn SL {so(t[0])}; giá trị vốn {tien(t[1])}; vốn TB {gia(t[1] / t[0])}/cái")
    if bt is None:
        print(f"  - Ngày tồn: KHÔNG ĐỦ SỐ ({ghi_tong})")
    else:
        print(f"  - Bán 30 ngày ({ngay_vn(a30)} – {ngay_vn(D)}) SL {so(bt[1])} → ngày tồn {ngay_ton_txt(t[0], bt[1], 30)} ngày; "
              f"bán 7 ngày ({ngay_vn(a7)} – {ngay_vn(D)}) SL {so(bt[0])} → ngày tồn {ngay_ton_txt(t[0], bt[0], 7)} ngày"
              + (f" ({ghi_tong})" if ghi_tong else ""))
    print(f"  - Tuổi tồn bình quân {_vn(t[2] / t[3], 1) if t[3] else '–'} ngày (tuổi = ngày chụp − Ngày nhập); "
          f"trên 90 ngày tuổi SL {so(tren90(t))} ({pt(tren90(t) / t[0])} SL), vốn ước {tien(t[9])}")
    print("  - Nhóm tuổi (ngày): " + "; ".join(f"{n}: {so(t[4 + i])}" for i, n in enumerate(nhom_tuoi))
          + (f"; không rõ ngày nhập: {so(t[0] - t[3])}" if t[0] - t[3] > 0 else ""))
    if theo == "tuoi":
        print("\nTHEO TUỔI TỒN (vốn ước = SL × vốn TB của từng mã × vùng):")
        v_bq = defaultdict(float)
        for r in T["dong"]:
            if r[2] and L.ok(K["dm"]["sp"][r[0]], r[1]):
                for i in range(5):
                    v_bq[i] += r[3] / r[2] * r[6 + i]
        for i, n in enumerate(nhom_tuoi):
            print(f"  - {n} ngày: SL {so(t[4 + i])} ({pt(t[4 + i] / t[0])}), vốn ước {tien(v_bq[i])}")
        return
    if not k_theo:
        return
    xep = {"von": lambda k: -gop[k][1], "sl": lambda k: -gop[k][0], "tren-90": lambda k: -tren90(gop[k]),
           "ngay-ton": lambda k: -(gop[k][0] / ((ban or {}).get(khoa_ban(k, k_theo), [0, 0])[1] or 1e-9))}[a.xep]
    ds = sorted((k for k in gop if k and gop[k][0] > 0), key=lambda k: (xep(k), k))
    print(f"\nTHEO {TEN_THEO_TON[k_theo].upper()} (xếp theo {dict(von='giá trị vốn', sl='SL', **{'tren-90': 'SL trên 90 ngày tuổi', 'ngay-ton': 'ngày tồn 30 ngày'})[a.xep]})"
          + (f" — {ghi_ban}" if ban is not None and ghi_ban else "") + ":")
    if ban is None:
        print(f"  (Ngày tồn theo {TEN_THEO_TON[k_theo]}: KHÔNG ĐỦ SỐ — {ghi_ban})")
    top = a.top if a.top and a.top > 0 else len(ds)
    for i, k in enumerate(ds[:top], 1):
        x = gop[k]
        b = (ban or {}).get(khoa_ban(k, k_theo), [0.0, 0.0]) if ban is not None else None
        print(f"  {i}. {k}: SL {so(x[0])}, vốn {tien(x[1])} ({pt(x[1] / t[1])})"
              + (f", bán 30 ngày {so(b[1])} → ngày tồn {ngay_ton_txt(x[0], b[1], 30)} (7 ngày: {ngay_ton_txt(x[0], b[0], 7)})" if b else "")
              + f", trên 90 ngày tuổi SL {so(tren90(x))} ({pt(tren90(x) / x[0])}), tuổi BQ {_vn(x[2] / x[3], 1) if x[3] else '–'} ngày")
    if len(ds) > top:
        con = ds[top:]
        print(f"  … còn {len(con)} dòng khác, cộng SL {so(sum(gop[k][0] for k in con))}, vốn {tien(sum(gop[k][1] for k in con))}")


def khoa_ban(k, theo):
    """Khóa tra số bán: sản phẩm theo mã (trong ngoặc vuông cuối), còn lại theo tên."""
    return k[k.rfind("[") + 1:-1] if theo == "sanpham" else k


def lenh_dat_hang(a):
    K, canh = nap_ton("po")
    try:
        e = nap()
    except (Loi, OSError, ValueError):
        e = None
    L = LocTon(K, e, a.nhom, a.hang, a.vung)
    theo = BI_DANH_THEO_TON.get(bo_dau(a.theo or "").replace(" ", "-"), bo_dau(a.theo or "").replace(" ", "-"))
    if theo not in ("", "nhom", "hang", "vung", "sanpham", "trangthai"):
        raise Loi("--theo của lệnh dat-hang: nhom, hang, vung, san-pham, trang-thai")
    P = K["po"]
    luc = dt.datetime.fromisoformat(P["fileLuc"])
    pv = lambda x: f"{ngay_vn(dt.date.fromisoformat(x[0]))} – {ngay_vn(dt.date.fromisoformat(x[1]))}" if x else "–"  # noqa: E731
    print(f"HÀNG ĐẶT / ĐANG VỀ: file {P['file']} (xuất {luc:%H:%M} ngày {ngay_vn(luc)}). File CHỈ phủ đơn đặt ngày {pv(P['ngayDat'])} "
          f"(hẹn nhập đến {pv(P['ngayNhapDen'])}); đơn đặt trước đó không có trong file → không phải toàn bộ hàng đang về.")
    print("Đang về = SL NCC duyệt − SL đã nhập ERP − SL treo không nhập (dòng chưa 'Đã nhập đủ'); "
          "giá trị = Đơn giá CÓ VAT × SL đang về (khác giá vốn chưa VAT của tồn).")
    print(f"PHẠM VI: {L.mo_ta()}")
    if canh:
        print(canh)
    gop = defaultdict(lambda: [0.0] * 7)  # dòng PO, SL đặt, SL NCC duyệt, đã nhập, treo, đang về, giá trị đang về (VAT)
    tt = defaultdict(float)
    for r in P["dong"]:
        s = K["dm"]["sp"][r[0]]
        if not L.ok(s, r[1]):
            continue
        tt[r[2]] += r[3]
        k = r[2] if theo == "trangthai" else khoa_theo(theo, K["dm"], s, r[1]) if theo else ""
        for kk in {"", k}:
            for i in range(7):
                gop[kk][i] += r[3 + i]
    t = gop.get("")
    if not t:
        print("TỔNG: không có dòng đặt hàng nào trong phạm vi này (trong các đơn file phủ)")
        return
    print("TỔNG:")
    print(f"  - Dòng PO {so(t[0])}; SL đặt {so(t[1])}; SL NCC duyệt {so(t[2])}; SL đã nhập ERP {so(t[3])}; SL treo không nhập {so(t[4])}")
    print(f"  - ĐANG VỀ SL {so(t[5])}; giá trị {tien(t[6])} (có VAT)")
    print("  - Trạng thái nhập (số dòng PO): " + "; ".join(f"{k}: {so(v)}" for k, v in sorted(tt.items(), key=lambda kv: -kv[1])))
    if not theo:
        return
    ds = sorted((k for k in gop if k), key=lambda k: (-gop[k][5], -gop[k][6], k))
    top = a.top if a.top and a.top > 0 else len(ds)
    print(f"\nTHEO {TEN_THEO_TON[theo].upper()} (xếp theo SL đang về):")
    for i, k in enumerate(ds[:top], 1):
        x = gop[k]
        print(f"  {i}. {k}: đang về SL {so(x[5])}, giá trị {tien(x[6])} (có VAT) | SL đặt {so(x[1])}, NCC duyệt {so(x[2])}, "
              f"đã nhập {so(x[3])}, treo {so(x[4])}, {so(x[0])} dòng PO")
    if len(ds) > top:
        con = ds[top:]
        print(f"  … còn {len(con)} dòng khác, cộng đang về SL {so(sum(gop[k][5] for k in con))}, giá trị {tien(sum(gop[k][6] for k in con))}")


def main():
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="lenh", required=True)
    sp.add_parser("thong-tin")
    p = sp.add_parser("so")
    p.add_argument("--ky", default="ytd")
    p.add_argument("--nhom")
    p.add_argument("--hang")
    p.add_argument("--loc", action="append", help="chiều=giá trị, vd. vung=Hà Nội, chip=AMD, kenh=Online")
    p.add_argument("--vung", help="viết tắt của --loc vung=...")
    p.add_argument("--tinh")
    p.add_argument("--theo")
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--so-voi")
    p = sp.add_parser("target")
    p.add_argument("--chieu", choices=["tong", "nhom", "vung"])
    p.add_argument("--ten")
    p.add_argument("--ky", choices=["thang", "quy", "nam"])
    p.add_argument("--chi-tieu", choices=["dt", "sl"], default="dt")
    p = sp.add_parser("hom-nay")
    p.add_argument("--nhom")
    sp.add_parser("du-bao")
    for ten in ("ton", "dat-hang"):
        p = sp.add_parser(ten)
        p.add_argument("--nhom")
        p.add_argument("--hang")
        p.add_argument("--vung")
        p.add_argument("--theo")
        p.add_argument("--top", type=int, default=10)
        if ten == "ton":
            p.add_argument("--xep", choices=["von", "sl", "tren-90", "ngay-ton"], default="von")
    a = ap.parse_args()
    try:
        if a.lenh in ("ton", "dat-hang"):
            return (lenh_ton if a.lenh == "ton" else lenh_dat_hang)(a)
        e = nap()
        if a.lenh == "so":
            if a.vung:
                a.loc = (a.loc or []) + [f"kv={a.vung}"]
            lenh_so(e, a)
        else:
            {"thong-tin": lenh_thong_tin, "target": lenh_target, "hom-nay": lenh_hom_nay, "du-bao": lenh_du_bao}[a.lenh](e, a)
    except Loi as loi:
        print(f"LỖI TRA SỐ: {loi}")
        sys.exit(1)


if __name__ == "__main__":
    main()
