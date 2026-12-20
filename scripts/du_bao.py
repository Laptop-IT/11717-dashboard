"""Dự báo doanh thu / số lượng cuối tháng và cuối năm cho dashboard.

C8 (cuối năm): phần còn lại = doanh thu ngày cùng thứ năm trước (lùi 364 ngày) × tăng trưởng 8 tuần gần nhất
    so với các ngày tương ứng năm trước. Ngày đặc biệt ghép với đúng ngày đặc biệt năm trước: quanh Tết căn theo âm lịch,
    ngày 1–2 (ngày lương), lễ, 11/11, 12/12, Black Friday; ngày thường thì tránh rơi vào ngày đặc biệt năm trước.
D8 (cuối tháng): pha C8 với chạy đều (bình quân ngày từ đầu tháng), trọng số chạy đều = phần tháng đã qua.
Khoảng dự báo: phân vị 5–95% của sai số khi chạy lại đúng cách này trên lịch sử có trong dữ liệu
    (tính lại mỗi lần cập nhật nên code không chứa số liệu thật).
"""

import datetime as dt

# Mùng 1 Tết Nguyên đán. 2029–2030 theo lịch âm tính sẵn, chưa đối chiếu lịch nhà nước công bố.
# Năm chưa có trong bảng: không căn theo Tết, dashboard có cảnh báo.
TET = {2023: dt.date(2023, 1, 22), 2024: dt.date(2024, 2, 10), 2025: dt.date(2025, 1, 29), 2026: dt.date(2026, 2, 17),
       2027: dt.date(2027, 2, 6), 2028: dt.date(2028, 1, 26), 2029: dt.date(2029, 2, 13), 2030: dt.date(2030, 2, 3)}
TET_TRUOC, TET_SAU = 20, 10        # cửa sổ quanh Tết căn theo âm lịch
LE = {(1, 1), (4, 30), (5, 1), (9, 2), (11, 11), (12, 12)}
NGAY_LUONG = {1, 2}                # đầu tháng bán cao hơn rõ
TUAN = 8                           # cửa sổ tăng trưởng
PHAN_VI = (0.05, 0.95)
MOC_K = (5, 10, 15, 20, 25, 31)    # nhóm số ngày đã qua trong tháng (mốc trên)
NAM_TOI_THIEU = 0.05               # khoảng cuối năm ít nhất ±5% khi còn ≥ nửa năm, hẹp dần về cuối năm
THANG_KEM = {8, 9}                 # mùa tựu trường: kiểm thử từng lệch 15–25%

# Số thị trường cho cách 3 và 3 kịch bản quý/năm của trang Dự báo (nguồn công khai, không phải số liệu thật của công ty).
# Kịch bản: luong = số máy × so năm trước, gia = giá bình quân ×, da = phần đà tăng 12 và 3 tháng gần nhất còn giữ
# (chạy thử 2025–2026: da 0,6 lệch ít nhất; năm 2026 có đợt mua dồn trước khi tăng giá nên không giữ hết đà).
# Lịch "review-tuan-dashboard-laptop-it" rà khi quá TUOI_KINH_TE ngày: tra nguồn chính thức, sửa số + link + capNhat.
KINH_TE = {
    "capNhat": "2026-12-18",
    "kichBan": {
        "thap": {"luong": 0.89, "gia": 1.157, "da": 0.25, "moTa": "lượng giảm như IDC, hết đà mua dồn"},
        "goc": {"luong": 0.95, "gia": 1.157, "da": 0.6, "moTa": "lượng giữa IDC và Counterpoint, đà tăng còn khoảng một nửa"},
        "cao": {"luong": 1.0, "gia": 1.157, "da": 1.0, "moTa": "lượng đi ngang như Counterpoint, giữ nguyên đà"},
    },
    "moTa": "máy tính thế giới 2027: lượng −11% (IDC) đến đi ngang (Counterpoint), giá +16% do thiếu bộ nhớ (IDC); GDP Việt Nam 2027 dự báo 8,2–8,9%, bán lẻ 11 tháng 2026 tăng thực 8,4%",
    "nguon": [
        ["GDP 2027 – WB 8,6%, ADB 8,2%, IMF 8,9%, OECD 8,3%", [
            ["World Bank", "https://www.worldbank.org/en/news/press-release/2026/12/09/viet-nam-set-for-fastest-growth-in-three-decades-wb"],
            ["ADB", "https://www.adb.org/where-we-work/viet-nam/economy"],
            ["IMF", "https://www.imf.org/en/news/articles/2026/11/13/pr26361-vietnam-imf-staff-completes-2026-article-iv-mission"],
            ["OECD", "https://www.oecd.org/en/topics/sub-issues/economic-surveys/viet-nam-economic-snapshot.html"]]],
        ["Bán lẻ 11 tháng 2026 +13,9% (thực +8,4%)", [
            ["Cục Thống kê", "https://www.nso.gov.vn/bai-top/2026/12/bao-cao-tinh-hinh-kinh-te-xa-hoi-thang-muoi-mot-va-11-thang-nam-2026/"]]],
        ["Bán lẻ năm 2025 +9,2%", [
            ["Cục Thống kê", "https://www.nso.gov.vn/tin-tuc-thong-ke/2026/01/mot-so-net-chinh-tinh-hinh-kinh-te-xa-hoi-quy-iv-va-nam-2025/"]]],
        ["Laptop 2027: Counterpoint đi ngang, TrendForce giảm một con số", [
            ["Counterpoint", "https://counterpointresearch.com/de/insights/global-pc-shipments-plunge-21-percent-in-q3-2026"],
            ["TrendForce", "https://www.trendforce.com/presscenter/news/20261008-13264.html"]]],
        ["Thị trường PC thế giới 2026 −13,9%, 2027 −11,2%, giá +15,7% do thiếu bộ nhớ (IDC)", [
            ["IDC", "https://www.idc.com/resource-center/blog/pc-market-enters-volatile-territory-as-memory-shortage-persists-through-2027/"],
            ["IDC 2027", "https://www.idc.com/resource-center/blog/smartphones-and-pcs-forecast-to-drop-by-double-digits-in-2027/"]]],
    ],
}
TUOI_KINH_TE = 90


def black_friday(y):
    d = dt.date(y, 11, 1)
    return d + dt.timedelta((3 - d.weekday()) % 7 + 22)  # thứ Sáu sau thứ Năm thứ tư của tháng 11


def lich_nam_truoc(d):
    try:
        return d.replace(year=d.year - 1)
    except ValueError:  # 29/02
        return d.replace(year=d.year - 1, day=28)


def lech_tet(d):
    if d.year not in TET:
        return None
    o = (d - TET[d.year]).days
    return o if -TET_TRUOC <= o <= TET_SAU else None


def dac_biet(d):
    """Ngày đặc biệt theo dương lịch / Black Friday: trả ngày tương ứng năm trước, ngày thường trả None."""
    if d == black_friday(d.year):
        return black_friday(d.year - 1)
    if (d.month, d.day) in LE or d.day in NGAY_LUONG:
        return lich_nam_truoc(d)
    return None


def ngay_nam_truoc(d):
    o = lech_tet(d)
    if o is not None and d.year - 1 in TET:
        return TET[d.year - 1] + dt.timedelta(o)
    x = dac_biet(d)
    if x is not None:
        return x
    for lui in (364, 371, 357, 378, 350):  # cùng thứ trong tuần
        y = d - dt.timedelta(lui)
        if lech_tet(y) is None and dac_biet(y) is None:
            return y
    return d - dt.timedelta(364)


class Chuoi:
    """Một chuỗi theo ngày từ ngày đầu dữ liệu tới 31/12 năm của ngày cuối (ngày sau ngày cuối chưa có số)."""

    def __init__(self, theo_ngay, dau, cuoi):
        self.dau, self.cuoi = dau, cuoi
        het = dt.date(cuoi.year, 12, 31)
        n = (het - dau).days + 1
        v = [theo_ngay.get(dau + dt.timedelta(i), 0.0) for i in range(n)]
        ly = []
        for i in range(n):
            x = ngay_nam_truoc(dau + dt.timedelta(i))
            ly.append(v[(x - dau).days] if dau <= x <= cuoi else None)
        self.pv, self.pl, self.cv, self.cl, self.thieu = [0.0], [0.0], [0.0], [0.0], [0]
        for a, b in zip(v, ly):
            co = b is not None
            self.pv.append(self.pv[-1] + a)
            self.pl.append(self.pl[-1] + (b or 0.0))
            self.cv.append(self.cv[-1] + (a if co else 0.0))
            self.cl.append(self.cl[-1] + (b if co else 0.0))
            self.thieu.append(self.thieu[-1] + (not co))

    def i(self, d):
        return (d - self.dau).days

    def tong(self, i, j):  # thực tế [i, j]
        return self.pv[j + 1] - self.pv[i]

    def du_bao(self, it, i_dau, i_cuoi, pha_chay_deu):
        """Tổng kỳ [i_dau, i_cuoi] khi đứng ở it. None nếu năm trước thiếu số."""
        if self.thieu[i_cuoi + 1] - self.thieu[it + 1]:
            return None
        da = self.tong(i_dau, it)
        c = da + self.con_lai(it, i_cuoi)
        if not pha_chay_deu:
            return c
        k, n = it - i_dau + 1, i_cuoi - i_dau + 1
        return (k / n) * (da / k * n) + (1 - k / n) * c

    def con_lai(self, it, i_cuoi):
        """Dự báo phần (it, i_cuoi] theo C8: năm trước (ghép ngày) × tăng trưởng TUAN tuần gần nhất."""
        i0 = max(0, it - 7 * TUAN + 1)
        mau = self.cl[it + 1] - self.cl[i0]
        g = (self.cv[it + 1] - self.cv[i0]) / mau if mau > 0 else 1.0
        return g * (self.pl[i_cuoi + 1] - self.pl[it + 1])

    def tien_do(self, it, i_dau, i_cuoi):
        """Tỷ trọng năm trước (ghép như C8) đã qua tính tới it."""
        if self.thieu[i_cuoi + 1] - self.thieu[i_dau]:
            return None
        ca = self.pl[i_cuoi + 1] - self.pl[i_dau]
        return (self.pl[it + 1] - self.pl[i_dau]) / ca if ca > 0 else None


def phan_vi(a, q):
    a = sorted(a)
    x = q * (len(a) - 1)
    lo = int(x)
    return a[lo] + (a[min(lo + 1, len(a) - 1)] - a[lo]) * (x - lo)


def thong_ke(ds, it_nhat):
    """ds: [(dự báo, thực tế)] → khoảng sai số tương đối và WAPE; None nếu ít hơn it_nhat kỳ."""
    if not ds or len({t for _f, t in ds}) < it_nhat:  # mỗi kỳ (tháng/năm) có một giá trị thực tế
        return None
    r = [t / f - 1 for f, t in ds if f > 0]
    tong = sum(t for _f, t in ds)
    return {"lo": phan_vi(r, PHAN_VI[0]), "hi": phan_vi(r, PHAN_VI[1]),
            "wape": sum(abs(f - t) for f, t in ds) / tong if tong else None, "soKy": len({t for _f, t in ds})}


def nhom_k(k):
    return next(i for i, m in enumerate(MOC_K) if k <= m)


def cung_nhom_k(kq, k):
    """Gộp kết quả kiểm thử tháng của các ngày cùng nhóm với ngày thứ k."""
    return [x for kk, ds in kq.items() if nhom_k(kk) == nhom_k(k) for x in ds]


def cuoi_thang(d):
    return (d.replace(day=28) + dt.timedelta(4)).replace(day=1) - dt.timedelta(1)


def kiem_thu_thang(c):
    """Chạy lại D8 trên mọi ngày của các tháng trọn vẹn đã qua → {số ngày đã qua: [(dự báo, thực tế)]}."""
    kq = {}
    d = c.dau.replace(day=1) if c.dau.day == 1 else cuoi_thang(c.dau) + dt.timedelta(1)
    while cuoi_thang(d) <= c.cuoi:
        i_dau, i_cuoi = c.i(d), c.i(cuoi_thang(d))
        thuc = c.tong(i_dau, i_cuoi)
        for it in range(i_dau, i_cuoi):
            f = c.du_bao(it, i_dau, i_cuoi, True)
            if f is not None:
                kq.setdefault(it - i_dau + 1, []).append((f, thuc))
        d = cuoi_thang(d) + dt.timedelta(1)
    return kq


def dau_quy(d):
    return dt.date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)


def cuoi_quy(d):
    return cuoi_thang(dt.date(d.year, 3 * ((d.month - 1) // 3) + 3, 1))


def kiem_thu_quy(c):
    """Chạy lại C8 trên mọi ngày của các quý trọn vẹn đã qua → {tháng thứ mấy trong quý: [(dự báo, thực tế)]}."""
    kq = {}
    d = c.dau if c.dau == dau_quy(c.dau) else cuoi_quy(c.dau) + dt.timedelta(1)
    while cuoi_quy(d) <= c.cuoi:
        i_dau, i_cuoi = c.i(d), c.i(cuoi_quy(d))
        thuc = c.tong(i_dau, i_cuoi)
        for it in range(i_dau, i_cuoi):
            f = c.du_bao(it, i_dau, i_cuoi, False)
            if f is not None:
                kq.setdefault((c.dau + dt.timedelta(it)).month - d.month + 1, []).append((f, thuc))
        d = cuoi_quy(d) + dt.timedelta(1)
    return kq


def kiem_thu_nam(c):
    """Chạy lại C8 trên mọi ngày của các năm trọn vẹn đã qua → {tháng đứng: [(dự báo, thực tế)]}."""
    kq = {}
    for y in range(c.dau.year, c.cuoi.year):
        i_dau, i_cuoi = c.i(dt.date(y, 1, 1)), c.i(dt.date(y, 12, 31))
        if i_dau < 0:
            continue
        thuc = c.tong(i_dau, i_cuoi)
        for it in range(i_dau, i_cuoi):
            f = c.du_bao(it, i_dau, i_cuoi, False)
            if f is not None:
                kq.setdefault((c.dau + dt.timedelta(it)).month, []).append((f, thuc))
    return kq


def khoang(f, da, tk, rong_them=0.0):
    lo, hi = (tk["lo"], tk["hi"]) if tk else (0.0, 0.0)
    lo, hi = min(lo, -rong_them), max(hi, rong_them)
    if not tk and not rong_them:
        return {"f": round(f)}
    return {"f": round(f), "lo": round(max(da, f * (1 + lo))), "hi": round(f * (1 + hi))}


def tinh(theo_ngay, dau, cuoi):
    """theo_ngay: {"dt": {date: số}, "sl": {...}} của một chuỗi (vd. Tổng hàng mới, Laptop). Trả dict cho DATA.meta."""
    cs = {m: Chuoi(theo_ngay[m], dau, cuoi) for m in ("dt", "sl")}
    it = cs["dt"].i(cuoi)
    kq = {}
    d_dau, d_cuoi = cuoi.replace(day=1), cuoi_thang(cuoi)
    if cuoi < d_cuoi and d_dau >= dau:
        k = cuoi.day
        thang = {"k": k, "n": d_cuoi.day}
        for m, c in cs.items():
            f = c.du_bao(it, c.i(d_dau), c.i(d_cuoi), True)
            if f is None:
                continue
            tk = thong_ke(cung_nhom_k(kiem_thu_thang(c), k), 3)
            thang[m] = khoang(f, c.tong(c.i(d_dau), it), tk)
            if m == "dt" and tk:
                thang["wape"], thang["soKy"] = round(tk["wape"], 4), tk["soKy"]
        ly_do = [t for t, co in (("đầu tháng", k <= 7), ("tháng Tết", TET.get(cuoi.year, dt.date(1, 1, 1)).month == cuoi.month),
                                 (f"tháng {cuoi.month} (mùa tựu trường)", cuoi.month in THANG_KEM),
                                 ("chưa đủ lịch sử để tính khoảng", "wape" not in thang)) if co]
        if "dt" in thang:
            thang["doTinThap"] = ly_do
            kq["thang"] = thang
    c = cs["dt"]
    n_dau, n_cuoi = c.i(dt.date(cuoi.year, 1, 1)), c.i(dt.date(cuoi.year, 12, 31))
    if n_dau >= 0:
        kq["tienDo"] = c.tien_do(it, n_dau, n_cuoi)
        f = c.du_bao(it, n_dau, n_cuoi, False) if it < n_cuoi else None
        if f is not None:
            tk = thong_ke(kiem_thu_nam(c).get(cuoi.month, []), 1)
            con = n_cuoi - it
            kq["nam"] = {"dt": khoang(f, c.tong(n_dau, it), tk, NAM_TOI_THIEU * min(1.0, 2 * con / 365))}
            if tk:
                kq["nam"]["wape"] = round(tk["wape"], 4)
    return kq


def canh_bao(cuoi):
    thieu = [y for y in (cuoi.year - 1, cuoi.year, cuoi.year + 1) if y not in TET]
    cb = [f"Dự báo: chưa có ngày Tết năm {', '.join(map(str, thieu))} trong scripts/du_bao.py (bảng TET) — dự báo quanh Tết sẽ kém"] if thieu else []
    tuoi = (dt.date.today() - dt.date.fromisoformat(KINH_TE["capNhat"])).days
    if tuoi > TUOI_KINH_TE:
        cb.append(f"Dự báo: số thị trường (cách 3, 3 kịch bản) cập nhật {tuoi} ngày trước — cần rà lại KINH_TE trong scripts/du_bao.py")
    return cb
