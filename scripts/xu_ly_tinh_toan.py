"""
Dashboard – phần TỔNG HỢP: từ kết quả đọc nguồn dựng các khối số liệu cho trình duyệt (xay_dung_du_lieu), phân loại
theo tên sản phẩm, dự báo, target, ô "Hôm nay tạm". Gọi từ xu_ly_du_lieu.py; doi_chieu.py dùng gop / them_chieu_phan_loai / lui_mot_nam.
"""

import datetime as dt
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # chạy kèm -I vẫn import được phan_loai, du_bao, theo_doi
import phan_loai  # noqa: E402  phân loại máy in / màn hình / phần mềm… theo tên sản phẩm
import du_bao  # noqa: E402  dự báo cuối tháng / cuối năm
import theo_doi  # noqa: E402  theo dõi target theo hãng / nhóm hàng / vùng
from xu_ly_doc_nguon import (CHIEU, COT, HAU_TO_DSD, KHOANG_GIA, NGANH_DSD, SO_NGAY_CHI_TIET, TACH_NHOM,  # noqa: E402
                             VUNG_ONLINE, chon_moi_nhat, chu, doc_dong_excel, doc_ngay, doc_so, gio_cua)


# ---------------------------------------------------------------- tổng hợp

# Đơn sỉ: một mã bán từ chừng này cái trở lên trong một ngày (dự án / doanh nghiệp), không lặp lại đều đặn.
# Dashboard cắm cờ khi đơn sỉ chiếm đáng kể doanh thu của mục tăng mạnh nhất, kèm tăng trưởng nếu bỏ đơn sỉ.
# Không tính phần mềm: key bán lẻ hằng ngày đã vượt ngưỡng này (dữ liệu 2026: ~170 ngày/năm), không phải đơn sỉ.
NGUONG_DON_SI = 150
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
    sp_vung = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # ngày -> (vùng, mã sản phẩm) -> [dt, sl]
    ch = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))   # ngày -> (mã kho, số nhóm) -> [dt, sl, dt online, sl online]
    info, ngay_info, info_ch, ngay_info_ch = {}, {}, {}, {}
    # mốc 4 tuần của ô Hôm nay, chỉ 28 ngày cuối: gio: ngày -> (nhóm, hãng, giờ) -> [dt, sl]; gio_vung: ngày -> (vùng, giờ) -> [dt, sl]
    gio = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    gio_vung = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    tu_gio = max((max(th["ngay"]) for th in ds_tong_hop if th["ngay"]), default="")
    tu_gio = (dt.date.fromisoformat(tu_gio) - dt.timedelta(days=27)).isoformat() if tu_gio else ""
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
        for d, m in th["sanPhamVung"].items():
            for khoa, v in m.items():
                a = sp_vung[d][tuple(khoa.split(TACH_NHOM, 1))]
                a[0] += v[0]; a[1] += v[1]
        for bang, dich in (("gio", gio), ("gioVung", gio_vung)):
            for d, m in th[bang].items():
                if d < tu_gio:
                    continue
                for khoa, v in m.items():
                    *k, h = khoa.split(TACH_NHOM)
                    a = dich[d][(*k, int(h))]
                    a[0] += v[0]; a[1] += v[1]
        for ma, v in th["thongTinSanPham"].items():
            chon_moi_nhat(info, ngay_info, ma, th["ngayThongTinSanPham"][ma], v)
        for d, m in th["cuaHang"].items():
            for khoa, v in m.items():
                ma, _, n = khoa.partition(TACH_NHOM)  # "mã kho<TAB>nhóm hàng"
                a = ch[d][(ma, nhom.so(n))]
                a[0] += v[0]; a[1] += v[1]; a[2] += v[3]; a[3] += v[4]
        for ma, v in th["thongTinCuaHang"].items():
            chon_moi_nhat(info_ch, ngay_info_ch, ma, th["ngayThongTinCuaHang"][ma], v)
    return dict(ngay=ngay, goc=goc, chieu=chieu, sp=sp, sp_vung=sp_vung, info=info, ch=ch, info_ch=info_ch, so_dong=so_dong, gio=gio, gio_vung=gio_vung,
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


def them_chieu_phan_loai(G, thu_muc_pl):
    """Thêm các chiều phân loại theo tên sản phẩm (máy in, màn hình…) vào G. Trả về (danh sách chiều, tóm tắt, số liệu đối chiếu)."""
    info = G["info"]
    dt_sp = defaultdict(float)
    for m in G["sp"].values():
        for ma, v in m.items():
            dt_sp[ma] += v[0]
    sp = {ma: {"ten": i[0], "hang": i[2], "nhom": i[3] if len(i) > 3 else "", "loai": i[4] if len(i) > 4 else "", "card": i[5] if len(i) > 5 else "",
               "dt": dt_sp.get(ma, 0)} for ma, i in info.items()}
    kq, tom_tat, so_lieu = phan_loai.phan_loai(sp, thu_muc_pl)
    cac_chieu = [ck for ck, _t, _n in phan_loai.ds_chieu()]
    for ck in cac_chieu:
        G["gia_tri"][ck] = TuDien()
        G["chieu"][ck] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    cap_cua = {}
    for ma, gts in kq.items():
        i = info[ma]
        n = G["nhom"].vi_tri.get((i[3] or "Chưa phân loại").casefold())
        h = G["hang"].vi_tri.get((i[2] or "Chưa phân loại").casefold())
        if n is not None and h is not None and (n, h) in G["gb"]:
            cap_cua[ma] = G["gb"][(n, h)]
    for d, m in G["sp"].items():
        for ma, v in m.items():
            g = cap_cua.get(ma)
            if g is None:
                continue
            for ck, gt in kq[ma].items():
                a = G["chieu"][ck][d][(g, G["gia_tri"][ck].so(gt))]
                a[0] += v[0]; a[1] += v[1]
    return cac_chieu, tom_tat, so_lieu


def kiem_tra_nhanh(G, tom_tat_pl, cuoi):
    """Các kiểm tra rẻ chạy mỗi lần cập nhật. Trả về danh sách cảnh báo (rỗng = ổn)."""
    cb = []
    # 1) cộng chéo: tổng theo (nhóm, hãng) phải bằng tổng theo ngày
    t_ngay = sum(v[0] for v in G["ngay"].values())
    t_goc = sum(v[0] for m in G["goc"].values() for v in m.values())
    if abs(t_ngay - t_goc) > max(1e6, 1e-6 * abs(t_ngay)):
        cb.append(f"Cộng chéo không khớp: tổng theo ngày {t_ngay:,.0f} ≠ tổng theo nhóm hàng {t_goc:,.0f}")
    # 2) ngày không có doanh thu trong 60 ngày gần nhất (có thể thiếu file / thiếu dòng)
    thieu = [d for d in (cuoi - dt.timedelta(days=i) for i in range(60)) if not (G["ngay"].get(d.isoformat()) or [0])[0]]
    if thieu:
        cb.append("Không có doanh thu ngày " + ", ".join(d.strftime("%d/%m") for d in sorted(thieu)[:6]) +
                  (f" (và {len(thieu) - 6} ngày khác)" if len(thieu) > 6 else "") + " — kiểm tra có thiếu dữ liệu không")
    # 3) phân loại theo tên còn phần chưa chắc chắn
    ten_tt = {ck: ten for ck, ten, _n in phan_loai.ds_chieu()}
    for ck, v in (tom_tat_pl or {}).items():
        x = (v.get("doan") or 0) + (v.get("chua") or 0)
        if x >= 0.005:
            cb.append(f"Phân loại \"{ten_tt.get(ck, ck)}\": {x:.1%} doanh thu chưa chắc chắn — xem phan-loai/kiem-tra-phan-loai.csv")
    return cb


def tinh_du_bao(G, dau, cuoi):
    """Chuỗi ngày → du_bao.tinh. Cùng phạm vi với số thực tế hiển thị cạnh dự báo:
    "Tổng" = mọi nhóm (gồm "Đã sử dụng"), "Laptop" = nhóm Laptop hàng mới. Bỏ chuỗi không có doanh thu."""
    chuoi = {ten: {"dt": defaultdict(float), "sl": defaultdict(float)} for ten in ("Tổng", "Laptop")}
    for d, m in G["sp"].items():
        ngay = dt.date.fromisoformat(d)
        for ma, v in m.items():
            i = G["info"].get(ma)
            if not i:
                continue
            for ten in ("Tổng", "Laptop") if i[3].casefold() == "laptop" and i[1] != NGANH_DSD else ("Tổng",):
                chuoi[ten]["dt"][ngay] += v[0]
                chuoi[ten]["sl"][ngay] += v[1]
    return {ten: du_bao.tinh(c, dau, cuoi) for ten, c in chuoi.items() if c["dt"]}


def hom_nay_tam(thu_muc, G, cuoi):
    """Số tạm của ngày sau ngày chốt cuối, lấy từ file bot xuất trong ngày (trong-ngay_<yyyy-mm-dd>_<HHmm>.xlsx, bản mới nhất),
    so với mức thường của cùng thứ trong 4 tuần trước, cùng giờ (số chốt): mỗi nhóm lấy 4 ngày, bỏ ngày cao nhất và thấp nhất,
    trung bình 2 ngày giữa (ít hơn 4 ngày thì trung bình các ngày có), để một ngày đột biến (vd. sau Black Friday) không làm lệch.
    Hãng và vùng so cùng cách. Vùng như chiều khu vực: đơn online vào
    "Vùng Online", còn lại theo "Khu vực trên BCNB". Doanh thu = Giá bán × SL như cột DOANH THU CUỐI; chỉ tính dòng có Nhóm hàng
    (mã sản phẩm chưa tra được trong ngày thì chưa tính), bỏ Apple như số chốt. Không cộng vào số chốt nào."""
    if not thu_muc or not os.path.isdir(thu_muc):
        return None
    ds = []
    for f in os.listdir(thu_muc):
        m = re.fullmatch(r"trong-ngay_(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})\.xlsx", f)
        if m and m.group(1) > cuoi.isoformat():
            ds.append((m.group(1), m.group(2) + m.group(3), f))
    if not ds:
        return None
    ngay, hhmm, f = max(ds)
    it = iter(doc_dong_excel(os.path.join(thu_muc, f)))
    vt = {chu(h): i for i, h in enumerate(next(it)) if chu(h)}
    i_ng, i_sl, i_gb, i_nh, i_th, i_kv = (vt[k] for k in ("Ngày xuất", "Số lượng", "Giá bán", "Nhóm hàng", "Thương hiệu", "Khu vực trên BCNB"))
    i_kenh, i_ht = vt.get("Online/Offline", vt.get(COT["kenh"])), vt.get(COT["hinh_thuc"])
    nay = defaultdict(lambda: [0.0, 0.0])
    nay_hang = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    nay_vung = defaultdict(lambda: [0.0, 0.0])
    nay_gio = [0.0] * 24  # doanh thu tạm theo giờ (đường lũy kế trên ô)
    for r in it:
        if r is None or doc_ngay(r[i_ng]) is None or doc_ngay(r[i_ng]).isoformat() != ngay or not chu(r[i_nh]) or chu(r[i_th]) == "Apple":
            continue
        sl = doc_so(r[i_sl])
        kenh = (chu(r[i_kenh]) if i_kenh is not None else "") or ("Online" if i_ht is not None and "online" in (chu(r[i_ht]) or "").lower() else "")
        vung = VUNG_ONLINE if kenh.lower() == "online" else chu(r[i_kv]) or "Chưa phân loại"
        for a in (nay[chu(r[i_nh])], nay_hang[chu(r[i_nh])][chu(r[i_th]) or "Chưa phân loại"], nay_vung[vung]):
            a[0] += doc_so(r[i_gb]) * sl; a[1] += sl
        gh = gio_cua(r[i_ng])
        nay_gio[min(gh if gh is not None else int(hhmm[:2]), 23)] += doc_so(r[i_gb]) * sl
    h, ph = int(hhmm[:2]), int(hhmm[2:])
    hom = dt.date.fromisoformat(ngay)
    ngay_so = [d for d in ((hom - dt.timedelta(days=7 * k)).isoformat() for k in range(1, 5)) if d in G["gio"]]

    def muc_thuong(ds):  # 4 ngày: bỏ cao nhất, thấp nhất, trung bình 2 ngày giữa; ít hơn 4 thì trung bình các ngày có
        ds = sorted(ds)
        ds = ds[1:-1] if len(ds) == 4 else ds
        return sum(ds) / len(ds) if ds else 0.0

    def moc_theo(bang, khoa):  # mức thường lũy kế đến h:ph (giờ đang dở lấy theo tỷ lệ phút): {khóa: [dt, sl]}
        tai = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))  # tai[khóa][ngày]; ngày không bán khóa đó tính 0
        for d in ngay_so:
            for k, v in G[bang][d].items():
                w = 1 if k[-1] < h else ph / 60 if k[-1] == h else 0
                a = tai[khoa(k)][d]
                a[0] += v[0] * w; a[1] += v[1] * w
        return {k: [muc_thuong([tai[k][d][i] for d in ngay_so]) for i in (0, 1)] for k in tai}

    moc, moc_hang, moc_vung = moc_theo("gio", lambda k: k[0]), moc_theo("gio", lambda k: k[:2]), moc_theo("gio_vung", lambda k: k[0])
    luy = defaultdict(lambda: defaultdict(lambda: [0.0] * 25))  # doanh thu lũy kế theo nhóm tại đầu mỗi giờ 0..24
    for d in ngay_so:
        for (n, _, gh), v in G["gio"][d].items():
            for b in range(gh + 1, 25):
                luy[n][d][b] += v[0]
    duong_moc = [sum(muc_thuong([luy[n][d][b] for d in ngay_so]) for n in luy) for b in range(25)]
    co = bool(ngay_so)

    def so_moc(m, k):  # [dt mức thường (nghìn), sl mức thường]; không có ngày so sánh → None; khóa không bán ngày nào → 0
        return [nghin(m[k][0]), round(m[k][1])] if co and k in m else [0, 0] if co else [None, None]
    nhom = sorted(set(nay) | set(moc), key=lambda n: -nay[n][0] if n in nay else 0)
    return {"ngay": ngay, "gio": f"{hhmm[:2]}:{hhmm[2:]}",
            "ngaySoSanh": ngay_so,  # cùng thứ 1–4 tuần trước có số chốt theo giờ; rỗng → không có so sánh
            # [nhóm, dt tạm (nghìn), sl tạm, dt mức thường cùng giờ, sl mức thường, [[hãng, dt tạm, sl tạm, dt mức thường, sl mức thường]…]]
            "nhom": [[n, nghin(nay[n][0]), round(nay[n][1]), *so_moc(moc, n),
                      [[t, nghin(v[0]), round(v[1]), *so_moc(moc_hang, (n, t))] for t, v in sorted(nay_hang[n].items(), key=lambda x: -x[1][0])]]
                     for n in nhom],
            # [vùng, dt tạm, sl tạm, dt mức thường, sl mức thường]
            "vung": [[v, nghin(a[0]), round(a[1]), *so_moc(moc_vung, v)] for v, a in sorted(nay_vung.items(), key=lambda x: -x[1][0])],
            # đường lũy kế doanh thu (nghìn) tại đầu mỗi giờ: hôm nay 0..giờ hiện tại, mức thường 0..24 (tổng các nhóm, cùng cách tính)
            "duong": {"nay": [nghin(sum(nay_gio[:b])) for b in range(h + 1)],
                      "moc": [nghin(x) for x in duong_moc] if co else None}}


def xay_dung_du_lieu(ds_tong_hop,la_du_lieu_mau, ten_nguon, muc_tieu=None, thu_muc_pl=None, cau_hinh_target=None, thu_muc_trong_ngay=None):
    G = gop(ds_tong_hop)
    chieu_pl, tom_tat_pl, doi_chieu_pl = them_chieu_phan_loai(G, thu_muc_pl)
    tat_ca_chieu = list(CHIEU) + chieu_pl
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

    # Những ngày giữ chi tiết từng ngày: 180 ngày gần nhất + cùng kỳ năm trước của nút 30 ngày và của tháng đang dở.
    # Ngoài các ngày này, trình duyệt dùng số theo tháng (bộ lọc Tháng/Năm luôn là tháng trọn vẹn).
    gan = (cuoi - dt.timedelta(days=SO_NGAY_CHI_TIET - 1), cuoi)
    nam_truoc = (lui_mot_nam(min(cuoi - dt.timedelta(days=29), cuoi.replace(day=1))), lui_mot_nam(cuoi))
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

    def khoi_lai(theo_ngay, lay_khoa, so_cot, co_ngay=True):
        """{ngày: {khóa: [số…]}} -> {"M": theo tháng, "N": từng ngày trong các ngày chi tiết (co_ngay=False: bỏ, cho nhẹ file)}."""
        thang = defaultdict(lambda: [0] * so_cot)
        M, N = defaultdict(list), defaultdict(list)
        for d, m in theo_ngay.items():
            mi, chi = chi_so_thang(d), chi_tiet(dt.date.fromisoformat(d))
            di = chi_so_ngay(d)
            for khoa, v in m.items():
                a = thang[(mi,) + lay_khoa(khoa)]
                for i in range(so_cot):
                    a[i] += v[i]
                if co_ngay and chi and (v[0] or v[1]):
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
    for k in tat_ca_chieu:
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
    # sản phẩm theo vùng của kho xuất (hitlist trang Theo miền): chỉ theo tháng, số theo ngày nặng ~4 MB
    ten_vung = sorted({k[0] for m in G["sp_vung"].values() for k in m})
    so_vung = {v: i for i, v in enumerate(ten_vung)}
    COT_KHOA = ("v", "p", "dt", "sl")
    PV = khoi_lai({d: {k: [nghin(v[0]), round(v[1])] for k, v in m.items()} for d, m in G["sp_vung"].items()},
                  lambda k: (so_vung[k[0]], so_sp[k[1]]), 2, co_ngay=False)
    SI = {"d": [], "p": [], "dt": [], "sl": []}  # đơn sỉ: (ngày, sản phẩm) bán ≥ NGUONG_DON_SI cái
    la_phan_mem = lambda ma: len(info.get(ma) or []) > 3 and "software" in str(info[ma][3]).casefold()
    for d in sorted(G["sp"]):
        di = chi_so_ngay(d)
        for ma, v in sorted(G["sp"][d].items()):
            if v[1] >= NGUONG_DON_SI and not la_phan_mem(ma):
                SI["d"].append(di); SI["p"].append(so_sp[ma]); SI["dt"].append(nghin(v[0])); SI["sl"].append(round(v[1]))
    nganh_nhom = defaultdict(lambda: defaultdict(float))
    ds_sp = []
    for ma in ma_sp:
        i = info.get(ma, [ma, "", "", "Chưa phân loại"])
        n_cu = nhom.vi_tri.get((i[3] if len(i) > 3 else "Chưa phân loại").casefold())
        h_cu = hang.vi_tri.get((i[2] or "Chưa phân loại").casefold())
        ds_sp.append([ma.removesuffix(HAU_TO_DSD), i[0], moi_nhom.get(n_cu, -1), moi_hang.get(h_cu, -1)])
        if n_cu is not None and i[1]:
            nganh_nhom[moi_nhom[n_cu]][i[1]] += 1

    # ---- siêu thị: theo tháng + một số khoảng ngày tính sẵn (7/30/90 ngày, phần tháng cuối của năm trước)
    info_ch = G["info_ch"]
    loai_shop = chuan_hoa_loai_shop(info_ch)
    ma_kho = sorted({k[0] for m in G["ch"].values() for k in m})
    so_kho = {ma: i for i, ma in enumerate(ma_kho)}

    def gom_st(cac_d):
        # dòng: [kho, dt, sl] hoặc [kho, dt, sl, dt online, sl online] nếu kho có bán online
        kq = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))
        for d in cac_d:
            for (ma, n), v in G["ch"].get(d, {}).items():
                a = kq[moi_nhom[n]][so_kho[ma]]
                for i in range(4):
                    a[i] += v[i]
        return {str(n): [[s, nghin(v[0]), round(v[1])] + ([nghin(v[2]), round(v[3])] if v[2] or v[3] else [])
                         for s, v in sorted(m.items()) if any(v)] for n, m in kq.items()}

    st_thang = defaultdict(list)
    for d in G["ch"]:
        st_thang[chi_so_thang(d)].append(d)
    ST = {"M": {str(mi): gom_st(ds) for mi, ds in sorted(st_thang.items())}, "R": []}
    khoang = []
    for n_ngay in (7, 30):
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
    td = theo_doi.tinh(G, dau, cuoi, cau_hinh_target)
    return {
        "meta": {
            "phienBan": 2,
            "duLieuMau": bool(la_du_lieu_mau),
            "taoLuc": dt.datetime.now().replace(microsecond=0).isoformat(),
            "ngayDau": dau.isoformat(),
            "ngayCuoi": cuoi.isoformat(),
            "soDong": G["so_dong"],
            "nguon": ten_nguon,
            "donVi": 1000,
            "nguongDonSi": NGUONG_DON_SI,  # tiền trong các khối tính bằng nghìn đồng
            "chiTiet": [[(gan[0] - dau).days, (gan[1] - dau).days], [(nam_truoc[0] - dau).days, (nam_truoc[1] - dau).days]],
            # mục tiêu doanh thu năm: {năm: {"": tổng, "Laptop": ...}} (nhập trong cau-hinh.json)
            "mucTieu": chuan_hoa_muc_tieu(muc_tieu, la_du_lieu_mau, dt_nhom_nt, cuoi),
            # cơ cấu riêng theo nhóm hàng (phân loại theo tên sản phẩm): {nhóm: [[mã chiều, tên thuộc tính], …]}
            "coCauNhom": {n: [[ck, ten] for ck, ten, _f, _md in cfg["tt"]] for n in ten_nhom for cfg in [phan_loai.nhom_cua(n)] if cfg},
            "thuTuGiaTri": phan_loai.THU_TU,
            # tỷ trọng doanh thu theo cách phân loại: chac (chắc chắn) / doan (suy luận) / chua (chưa rõ)
            "phanLoai": tom_tat_pl,
            # kiểm tra nhanh mỗi lần cập nhật (cộng chéo, phân loại chưa chắc, ngày thiếu số liệu…)
            "canhBao": kiem_tra_nhanh(G, tom_tat_pl, cuoi) + du_bao.canh_bao(cuoi) + td.pop("canhBao"),
            # dự báo cuối tháng / cuối năm, cùng phạm vi số thực tế: {"Tổng": {...}, "Laptop": {...}} (xem tinh_du_bao)
            "duBao": tinh_du_bao(G, dau, cuoi),
            # số kinh tế cho cách 3 của trang Dự báo, kèm ngày cập nhật và nguồn (sửa trong scripts/du_bao.py)
            "kinhTe": du_bao.KINH_TE,
            # theo dõi target tháng / năm theo hãng, nhóm hàng, vùng (xem scripts/theo_doi.py)
            "theoDoi": td,
            # số tạm hôm nay từ file bot xuất trong ngày (xem hom_nay_tam); None nếu chưa có file mới hơn ngày chốt
            "homNay": hom_nay_tam(thu_muc_trong_ngay, G, cuoi),
        },
        "dm": {
            "nhom": ten_nhom,
            "hang": [hang.ten[i] for i in thu_tu_hang],
            "gb": cap,
            "nganh": [max(nganh_nhom[i], key=nganh_nhom[i].get) if nganh_nhom.get(i) else "Khác" for i in range(len(ten_nhom))],
            **{k: G["gia_tri"][k].ten for k in tat_ca_chieu},
            "kgThuTu": [t for _, t in KHOANG_GIA],
            "vungSp": ten_vung,
        },
        "C": C,
        "D": D,
        "P": P,
        "PV": PV,
        "sp": ds_sp,
        "SI": SI,
        "ST": ST,
        # siêu thị: [mã, tên, loại shop, khu vực, tỉnh/TP]
        "kho": [[ma] + list(info_ch.get(ma, [ma, "Chưa phân loại", "", ""]))[:4] for ma in ma_kho],
        "loaiShop": loai_shop,
        "donNgay": don_ngay,
    }
