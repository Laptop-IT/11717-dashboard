"""Theo dõi target theo Nhóm hàng (xổ ra Hãng) và Vùng (xổ ra Tỉnh/TP): tháng hiện tại và năm hiện tại, doanh thu và số lượng.

Target: file Excel `targetTheoDong` (cau-hinh.json, để ngoài repo) nếu có dòng tương ứng; không có thì TẠM lấy
    thực tế cùng kỳ năm trước (cùng tháng / cả năm) × (1 + `tangTruongTarget`).
    File: sheet đầu, dòng tiêu đề có các cột "Chiều" (Tổng / Nhóm hàng / Vùng / Hãng / Tỉnh), "Dòng" (tên; Tổng để trống),
    "Thuộc" (chỉ cho Hãng / Tỉnh: tên nhóm hàng / vùng chứa nó), "Kỳ" (2026 = cả năm; 2026-Q4 hoặc Q4/2026 = quý; 2026-12 hoặc 12/2026 = tháng),
    "Doanh thu" (đồng), "Số lượng".
Mỗi dòng, mỗi kỳ, mỗi chỉ tiêu (xem `mot_ky`):
  td    tiến độ chuẩn theo mùa vụ = tỷ trọng năm trước (ghép ngày như du_bao) đã qua tới cùng ngày
  dang  đang bán/ngày = dự báo C8 phần còn lại (năm trước × tăng trưởng 8 tuần) / số ngày còn lại
  can   cần bán/ngày để về target
  f/lo/hi  dự kiến cuối kỳ + khoảng 5–95%: chỉ khi dòng đạt kiểm thử (WAPE dự báo cuối tháng ở ngày 10 ≤ NGUONG_WAPE;
        kỳ năm còn cần WAPE cuối năm khi đứng ở tháng này ≤ NGUONG_WAPE)
  den   xanh (chắc về) / vang (có khả năng) / do (nguy cơ) / kho (khó về) — xem `den`
"""

import datetime as dt
import os
import re
from collections import defaultdict

import du_bao

NGUONG_DONG = 0.01        # dòng < 1% doanh thu 12 tháng gần nhất gộp vào "Khác"
NGUONG_CON = 0.02         # dòng con (hãng trong nhóm, tỉnh trong vùng) < 2% của dòng cha gộp vào "Khác"
NGUONG_WAPE = 0.07        # kiểm thử: WAPE dự báo cuối tháng khi đứng ngày 10
NGAY_KIEM = 10
KHO_VE = 1.5              # cần bán/ngày > 1,5 × đang bán/ngày → khó về
TY_LE_DEN = ((0.85, "xanh"), (1.15, "vang"), (KHO_VE, "do"))  # dòng không đạt kiểm thử: đèn theo cần/đang, chừa biên ±15% vì không có khoảng dự báo
THAM_KHAO = {"đã sử dụng"}  # nhóm chỉ để tham khảo: không tô đèn
CHIEU = (("nhom", "hang"), ("vung", "tinh"))  # (chiều, chiều con khi xổ ra)
VUNG_ONLINE = "Vùng Online"  # đơn online không tính vào vùng của siêu thị xuất hàng mà gom vào vùng này


def chuoi_theo_dong(G):
    """{chiều: {tên: chuỗi}} và {chiều: {tên cha: {tên con: chuỗi}}}; chuỗi = {"dt": {date: số}, "sl": {...}}.
    Chiều "tong" gồm mọi nhóm (cả "Đã sử dụng"). Tỉnh lấy theo siêu thị xuất (mỗi kho chỉ thuộc một vùng/tỉnh);
    đơn online vào "Vùng Online" như chiều vùng."""
    moi = lambda: {"dt": defaultdict(float), "sl": defaultdict(float)}
    kq = {k: defaultdict(moi) for k in ("tong", "nhom", "vung")}
    con = {k: defaultdict(lambda: defaultdict(moi)) for k in ("nhom", "vung")}
    ds_gb = {v: k for k, v in G["gb"].items()}
    ten_n, ten_h, ten_v = G["nhom"].ten, G["hang"].ten, G["gia_tri"]["kv"].ten

    def cong(s, d, v):
        s["dt"][d] += v[0]
        s["sl"][d] += v[1]

    for ngay, m in G["goc"].items():
        d = dt.date.fromisoformat(ngay)
        for g, v in m.items():
            n, h = ds_gb[g]
            cong(kq["tong"]["Tổng"], d, v)
            cong(kq["nhom"][ten_n[n]], d, v)
            cong(con["nhom"][ten_n[n]][ten_h[h]], d, v)
    for ngay, m in G["chieu"]["kv"].items():
        d = dt.date.fromisoformat(ngay)
        for (_g, vi), v in m.items():
            cong(kq["vung"][ten_v[vi]], d, v)
    chua = "Chưa phân loại"
    for ngay, m in G["ch"].items():
        d = dt.date.fromisoformat(ngay)
        for (ma, _n), v in m.items():
            i = G["info_ch"].get(ma) or ["", "", "", ""]
            tinh = i[3] or chua
            if v[0] - v[2] or v[1] - v[3]:
                cong(con["vung"][i[2] or chua][tinh], d, (v[0] - v[2], v[1] - v[3]))
            if v[2] or v[3]:
                cong(con["vung"][VUNG_ONLINE][tinh], d, (v[2], v[3]))
    return kq, con


def gop_dong_nho(dong, cuoi, nguong=NGUONG_DONG):
    """Giữ dòng ≥ nguong doanh thu 12 tháng gần nhất (xếp giảm dần), phần còn lại cộng vào "Khác"."""
    tu = cuoi - dt.timedelta(days=364)
    dt12 = {t: sum(v for d, v in s["dt"].items() if d >= tu) for t, s in dong.items()}
    tong = sum(dt12.values()) or 1.0
    giu, khac = [], {"dt": defaultdict(float), "sl": defaultdict(float)}
    for t in sorted(dong, key=lambda t: (-dt12[t], t)):
        if dt12[t] >= nguong * tong and t.casefold() != "khác":
            giu.append((t, dt12[t] / tong, dong[t]))
            continue
        for m in ("dt", "sl"):
            for d, v in dong[t][m].items():
                khac[m][d] += v
    if khac["dt"]:
        giu.append(("Khác", sum(v for d, v in khac["dt"].items() if d >= tu) / tong, khac))
    return giu


def doc_target(duong_dan):
    """File target → {(chiều, tên casefold, kỳ "YYYY", "YYYY-Qn" hoặc "YYYY-MM"): {"dt": số, "sl": số}}."""
    import openpyxl

    wb = openpyxl.load_workbook(duong_dan, read_only=True, data_only=True)
    try:
        dong = list(wb.worksheets[0].iter_rows(values_only=True))
    finally:
        wb.close()
    tieu = [str(x or "").strip().casefold() for x in dong[0]]
    cot = {k: tieu.index(t) for k, t in (("chieu", "chiều"), ("dong", "dòng"), ("thuoc", "thuộc"), ("ky", "kỳ"), ("dt", "doanh thu"), ("sl", "số lượng")) if t in tieu}
    if not {"chieu", "ky"} <= set(cot) or not {"dt", "sl"} & set(cot):
        raise ValueError(f"File target {os.path.basename(duong_dan)} cần cột Chiều, Dòng, Kỳ và Doanh thu/Số lượng")
    ma_chieu = {"tổng": "tong", "hãng": "hang", "thương hiệu": "hang", "nhóm hàng": "nhom", "nhóm": "nhom", "vùng": "vung", "khu vực": "vung",
                "tỉnh": "tinh", "tỉnh/tp": "tinh", "tỉnh/thành phố": "tinh", "tỉnh thành": "tinh"}
    kq = {}
    for r in dong[1:]:
        chieu = ma_chieu.get(str(r[cot["chieu"]] or "").strip().casefold())
        ky = r[cot["ky"]]
        if isinstance(ky, (dt.date, dt.datetime)):
            ky = f"{ky.year}-{ky.month:02d}"
        else:
            s = str(ky or "").strip().removesuffix(".0").upper()
            m = re.fullmatch(r"(\d{4})(?:[-/.](\d{1,2}))?|(\d{1,2})[-/.](\d{4})", s)
            q = re.fullmatch(r"(\d{4})[-/. ]?Q([1-4])|Q([1-4])[-/. ]?(\d{4})", s)
            ky = (f"{q[1] or q[4]}-Q{q[2] or q[3]}" if q else None if not m else
                  m[1] + (f"-{int(m[2]):02d}" if m[2] else "") if m[1] else f"{m[4]}-{int(m[3]):02d}")
        if not chieu or not ky:
            continue
        ten = "tổng" if chieu == "tong" else str(r[cot["dong"]] or "").strip().casefold() if "dong" in cot else ""
        if chieu in ("hang", "tinh"):  # dòng con: khóa "cha|con"
            ten = str(r[cot["thuoc"]] or "").strip().casefold() + "|" + ten if "thuoc" in cot else ""
            if not ten:
                continue
        so = {m: float(r[cot[m]]) for m in ("dt", "sl") if m in cot and isinstance(r[cot[m]], (int, float))}
        if so:
            kq.setdefault((chieu, ten, ky), {}).update(so)
    return kq


def den(t, a, kh, can, dang, dat):
    """Đèn sức khỏe. kh: dự kiến {"f","lo","hi"} (dòng đạt kiểm thử) hoặc None."""
    if not t or t <= 0:
        return None
    if a >= t:
        return "xanh"
    ty = can / dang if dang and dang > 0 else float("inf")
    if dat and kh:
        if ty > KHO_VE:
            return "kho"
        lo, hi = kh.get("lo", kh["f"]), kh.get("hi", kh["f"])
        return "xanh" if lo >= t else "do" if hi <= t else "vang"
    return next((ten for nguong, ten in TY_LE_DEN if ty <= nguong), "kho")


def mot_ky(c, it, i_dau, i_cuoi, t, loai, kt, moc):
    """Một chỉ tiêu × một kỳ (loai: thang/quy/nam) của một dòng. kt: kết quả kiểm thử theo loại kỳ; moc: khóa kiểm thử của hôm nay."""
    la_thang = loai == "thang"
    a = c.tong(i_dau, it)
    con = i_cuoi - it
    x = {"t": round(t) if t else None, "a": round(a), "td": c.tien_do(it, i_dau, i_cuoi)}
    if x["td"] is not None:
        x["td"] = round(x["td"], 4)
        # đường lũy kế theo ngày (phần của target): target theo mùa vụ (tỷ trọng năm trước) và thực tế tới hôm nay
        ca = c.pl[i_cuoi + 1] - c.pl[i_dau]
        x["ly"] = [round((c.pl[i + 1] - c.pl[i_dau]) / ca, 3) for i in range(i_dau, i_cuoi + 1)]
        if t:
            x["lk"] = [round((c.pv[i + 1] - c.pv[i_dau]) / t, 3) for i in range(i_dau, it + 1)]
    kq10 = kt["thang"].get(NGAY_KIEM, [])
    tong10 = sum(tt for _f, tt in kq10)
    w10 = sum(abs(f - tt) for f, tt in kq10) / tong10 if tong10 and len(kq10) >= 3 else None
    x["w"] = round(w10, 4) if w10 is not None else None
    dat = w10 is not None and w10 <= NGUONG_WAPE
    tk = None
    if dat and not la_thang:  # quý/năm: thêm kiểm thử riêng của loại kỳ đó ở cùng mốc
        tk = du_bao.thong_ke(kt[loai].get(moc, []), 3 if loai == "quy" else 1)
        x["wKy"] = round(tk["wape"], 4) if tk else None
        dat = bool(tk) and tk["wape"] <= NGUONG_WAPE
    x["kt"] = dat
    kh = None
    if con > 0:
        dang = c.con_lai(it, i_cuoi) / con if not (c.thieu[i_cuoi + 1] - c.thieu[it + 1]) else None
        x["dang"] = round(dang) if dang is not None else None
        x["can"] = round(max(0.0, (t or 0) - a) / con) if t else None
        if dat:
            f = c.du_bao(it, i_dau, i_cuoi, la_thang)
            if f is not None:
                if la_thang:
                    kh = du_bao.khoang(f, a, du_bao.thong_ke(du_bao.cung_nhom_k(kt["thang"], it - i_dau + 1), 3))
                else:
                    kh = du_bao.khoang(f, a, tk, du_bao.NAM_TOI_THIEU * min(1.0, 2 * con / 365))
                x.update(kh)
        x["den"] = den(t, a, kh, x["can"] or 0, dang, dat)
    else:  # kỳ đã trọn
        x["den"] = None if not t else "xanh" if a >= t else "do"
    return x


def tinh(G, dau, cuoi, cau_hinh=None):
    """Kết quả cho DATA.meta.theoDoi."""
    ch = cau_hinh or {}
    he_so = 1.0 + float(ch.get("tangTruongTarget") or 0)
    file_t = ch.get("targetTheoDong") or ""
    canh_bao = []
    tf = {}
    if file_t:
        try:
            tf = doc_target(file_t)
        except (OSError, ValueError) as loi:
            canh_bao.append(f"Không đọc được file target ({loi}) — dùng tạm cùng kỳ năm trước")
    t_dau, t_cuoi = cuoi.replace(day=1), du_bao.cuoi_thang(cuoi)
    q_dau, q_cuoi = du_bao.dau_quy(cuoi), du_bao.cuoi_quy(cuoi)
    n_dau, n_cuoi = dt.date(cuoi.year, 1, 1), dt.date(cuoi.year, 12, 31)
    ky = {"thang": (t_dau, t_cuoi, f"{cuoi.year}-{cuoi.month:02d}", None),
          "quy": (q_dau, q_cuoi, f"{cuoi.year}-Q{(cuoi.month - 1) // 3 + 1}", cuoi.month - q_dau.month + 1),
          "nam": (n_dau, n_cuoi, str(cuoi.year), cuoi.month)}
    dem_file = [0, 0]

    def dong_ra(chieu, ten, ty_trong, s, cha=None):
        r = {"ten": ten, "tt": round(ty_trong, 4)}
        tham_khao = (cha or ten).casefold() in THAM_KHAO
        khoa = "tổng" if chieu == "tong" else (cha + "|" + ten if cha else ten).casefold()
        if tham_khao:
            r["thamKhao"] = True
        for m in ("dt", "sl"):
            c = du_bao.Chuoi(s[m], dau, cuoi)
            it = c.i(cuoi)
            kt = {"thang": du_bao.kiem_thu_thang(c), "quy": du_bao.kiem_thu_quy(c), "nam": du_bao.kiem_thu_nam(c)}
            r[m] = {}
            for tk, (d0, d1, ma_ky, moc) in ky.items():
                if d0 < dau:
                    continue
                ly0, ly1 = du_bao.lich_nam_truoc(d0), du_bao.lich_nam_truoc(d1)
                t = sum(v for d, v in s[m].items() if ly0 <= d <= ly1) * he_so if ly0 >= dau else None
                tu_file = tf.get((chieu, khoa, ma_ky), {}).get(m)
                if tu_file is not None:
                    t = tu_file
                dem_file[tu_file is not None] += 1
                x = mot_ky(c, it, c.i(d0), c.i(d1), t, tk, kt, moc)
                if tham_khao:
                    x["den"] = None
                r[m][tk] = x
        return r

    s, con = chuoi_theo_dong(G)
    kq = {"tong": dong_ra("tong", "Tổng", 1.0, s["tong"]["Tổng"])}
    for chieu, chieu_con in CHIEU:
        kq[chieu] = []
        for t, tt, ss in gop_dong_nho(s[chieu], cuoi):
            r = dong_ra(chieu, t, tt, ss)
            if t in con[chieu]:  # "Khác" (gộp nhiều dòng) không xổ ra
                r["con"] = [dong_ra(chieu_con, tc, ttc, sc, t) for tc, ttc, sc in gop_dong_nho(con[chieu][t], cuoi, NGUONG_CON)]
            kq[chieu].append(r)
    nguon = "file" if dem_file[1] and not dem_file[0] else "honHop" if dem_file[1] else "cungKy"
    if file_t and not dem_file[1] and not canh_bao:
        canh_bao.append(f"File target {os.path.basename(file_t)} không có dòng nào khớp kỳ hiện tại — dùng tạm cùng kỳ năm trước")
    kq.update({"ngay": cuoi.isoformat(), "nguon": nguon, "tangTruong": round(he_so - 1, 4), "nguongWape": NGUONG_WAPE, "ngayKiem": NGAY_KIEM,
               "khoVe": KHO_VE, "thang": {"k": cuoi.day, "n": t_cuoi.day}, "quy": {"q": (cuoi.month - 1) // 3 + 1, "k": (cuoi - q_dau).days + 1, "n": (q_cuoi - q_dau).days + 1}, "canhBao": canh_bao})
    return kq
