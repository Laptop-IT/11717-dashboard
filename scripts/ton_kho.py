"""
TỒN KHO + HÀNG ĐẶT/ĐANG VỀ cho "Hỏi số" (tra_so.py lệnh ton / dat-hang). Chỉ ĐỌC file gốc trong "Cập nhật TSKB":
  - "Báo cáo tồn chi tiết theo IMEI\\" file mới nhất (giờ chụp lấy từ tên _yyyymmdd_hhmm)
  - "PO\\" file "Tình hình đặt hàng_<ngày>" mới nhất (chỉ phủ đơn đặt gần đây)
Cộng gộp thành <thuMucKetQua>/ton-kho/ton-kho.json (ngoài repo): CHỈ số đã cộng, không IMEI, không tên khách/NCC,
không số hóa đơn, không mã PO.

Cùng tên với dashboard: nhóm hàng / hãng tra theo Mã sản phẩm trong bảng "NSX,ngành hàng,nhóm hàng", vùng tra theo mã
siêu thị trong "Miền,vùng,tỉnh" (Khu vực trên BCNB) – như ghep_du_lieu.py. Bỏ Apple như dashboard. Mã không có trong
bảng tra: lấy nhóm/hãng ghi trong chính file (bỏ tiền tố "mã - "), đếm vào meta.
Tồn: giá trị theo Giá vốn × SL; tuổi = ngày chụp − Ngày nhập (cách của phong-3-ton-kho/tinh_ton.py dự án Dell).
Đang về / dòng PO: max(SL NCC duyệt − SL nhập ERP − SL treo không nhập, 0), dòng chưa "Đã nhập đủ"; giá trị = Đơn giá VAT × SL
đang về (CÓ VAT, khác giá vốn của tồn) – cách của phan-tich/doc_po.py dự án Dell.

xu_ly_du_lieu.py (mỗi lần dựng dashboard thật) chạy nền script này khi file tồn/PO mới nhất khác bản đã gộp (~1,5 phút).
Chạy tay:  python -I scripts/ton_kho.py [--cau-hinh cau-hinh.json]   (luôn đọc lại)
"""

import datetime as dt
import json
import os
import re
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ghep_du_lieu as gd  # noqa: E402  bảng tra sản phẩm / chi nhánh (giống dashboard)

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHIEN_BAN = 1
TM_TON = "Báo cáo tồn chi tiết theo IMEI"
TM_PO = "PO"
TEN_FILE = os.path.join("ton-kho", "ton-kho.json")
# Nhóm tuổi tồn (ngày, tính cả hai đầu) – như tinh_ton.py dự án Dell; thêm ô "không rõ" cho dòng thiếu Ngày nhập
NHOM_TUOI = [("0-30", 0, 30), ("31-60", 31, 60), ("61-90", 61, 90), ("91-180", 91, 180), (">180", 181, 10 ** 6)]
VUNG_CHUA_RO = "Chưa rõ vùng (mã kho ngoài bảng chi nhánh)"
COT_TON = ["Mã siêu thị", "Nhóm hàng", "Nhà sản xuất", "Mã sản phẩm", "Tên sản phẩm", "Ngày nhập", "Số lượng", "Giá vốn"]
COT_PO = ["Mã sản phẩm", "Tên sản phẩm", "Số lượng đặt", "SL NCC duyệt", "Số lượng treo không nhập", "Trạng thái nhập hàng ERP",
          "Số lượng nhập ERP", "Mã Kho Nhập", "Ngày đặt", "Ngày nhập đến", "Đơn giá VAT", "Nhóm hàng", "Tên Hãng"]


def in_ra(*a):
    print(*a, flush=True)


def gio_trong_ten(p):
    m = re.search(r"_(\d{8})_(\d{4})", os.path.basename(p))
    return dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M") if m else dt.datetime.fromtimestamp(os.stat(p).st_mtime)


def moi_nhat(thu_muc):
    ds = gd.cac_file(thu_muc) if os.path.isdir(thu_muc) else []
    return max(ds, key=gio_trong_ten) if ds else None


def bo_ma(s):
    """'42 - Laptop' → 'Laptop'."""
    s = " ".join(str(s or "").split())
    return re.sub(r"^\d+\s*-\s*", "", s) or None


def so(v):
    if v is None or v == "":
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip() or 0)
    except ValueError:
        return 0.0


def ngay(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = str(v or "").strip()[:10]
    for f in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def doc_bang_tra(tskb):
    """{mã SP: (nhóm, hãng)} và {mã chi nhánh: vùng} – cùng bảng tra ghep_du_lieu.py dùng cho dashboard."""
    sp = gd.bang_tra(gd.noi_sheet(os.path.join(tskb, gd.TM_SAN_PHAM), 88), "Mã sản phẩm", ["Nhóm hàng", "Thương hiệu"])
    mien = gd.bang_tra(gd.noi_sheet(os.path.join(tskb, gd.TM_MIEN), 48), "Mã chi nhánh", ["Khu vực trên BCNB"])
    return ({str(k).strip(): v[0] for k, v in sp.items() if k is not None},
            {str(k).strip(): v[0][0] for k, v in mien.items() if k is not None and v[0][0]})


class DanhMuc:
    """Gán chỉ số cho tên (nhóm, hãng, vùng, sản phẩm) để file gộp nhỏ."""

    def __init__(self):
        self.ds = {"nhom": [], "hang": [], "vung": [], "sp": []}
        self._ix = {k: {} for k in self.ds}

    def i(self, loai, khoa, gia_tri=None):
        ix = self._ix[loai]
        if khoa not in ix:
            ix[khoa] = len(self.ds[loai])
            self.ds[loai].append(gia_tri if gia_tri is not None else khoa)
        return ix[khoa]


def phan_loai(ma, bang_sp, nhom_file, hang_file, dem):
    """(nhóm, hãng) theo bảng tra như dashboard; None nếu là Apple (dashboard bỏ)."""
    t = bang_sp.get(ma)
    if t and t[0]:
        nhom, hang = t[0], t[1] or "Chưa phân loại"
    else:
        dem["ngoaiBangTra"] += 1
        nhom, hang = bo_ma(nhom_file) or "Chưa phân loại", bo_ma(hang_file) or "Chưa phân loại"
    if hang.lower() == "apple":
        dem["apple"] += 1
        return None
    return nhom, hang


def doc_ton(p, bang_sp, bang_vung, dm):
    chup = gio_trong_ten(p)
    import openpyxl
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    try:
        it = wb.worksheets[0].iter_rows(values_only=True)
        tieu_de = next((r for r in it if r and "Mã sản phẩm" in [gd.trim(gd.chu(x)) for x in r]), None)
        if tieu_de is None:
            raise ValueError(f"{os.path.basename(p)} không có dòng tiêu đề chứa 'Mã sản phẩm'")
        vt = {gd.trim(gd.chu(h)): i for i, h in enumerate(tieu_de) if h is not None}
        thieu = [c for c in COT_TON if c not in vt]
        if thieu:
            raise ValueError(f"{os.path.basename(p)} thiếu cột: {', '.join(thieu)}")
        ix = {c: vt[c] for c in COT_TON}
        # (sp, vùng) -> [SL, vốn, tổng tuổi × SL, SL có tuổi, SL theo 5 nhóm tuổi…]
        o = defaultdict(lambda: [0.0] * (4 + len(NHOM_TUOI)))
        dem = defaultdict(int)
        for r in it:
            if not r or r[ix["Mã sản phẩm"]] is None:
                continue
            dem["dong"] += 1
            ma = str(r[ix["Mã sản phẩm"]]).strip()
            pl = phan_loai(ma, bang_sp, r[ix["Nhóm hàng"]], r[ix["Nhà sản xuất"]], dem)
            if pl is None:
                continue
            kho = gd.chu(r[ix["Mã siêu thị"]])
            vung = bang_vung.get(str(kho).strip()) if kho is not None else None
            if not vung:
                dem["dongVungChuaRo"] += 1
                vung = VUNG_CHUA_RO
            sl, gv = so(r[ix["Số lượng"]]), so(r[ix["Giá vốn"]])
            dem["giaVonLe0"] += gv <= 0
            isp = dm.i("sp", ma, [ma, " ".join(str(r[ix["Tên sản phẩm"]] or ma).split()),
                                   dm.i("nhom", pl[0]), dm.i("hang", pl[1])])
            a = o[(isp, dm.i("vung", vung))]
            a[0] += sl
            a[1] += gv * sl
            nn = ngay(r[ix["Ngày nhập"]])
            if nn is None:
                dem["thieuNgayNhap"] += 1
                continue
            tuoi = max(0, (chup.date() - nn).days)
            a[2] += tuoi * sl
            a[3] += sl
            for k, (_, tu, den) in enumerate(NHOM_TUOI):
                if tu <= tuoi <= den:
                    a[4 + k] += sl
                    break
    finally:
        wb.close()
    return {"file": os.path.basename(p), "chupLuc": chup.isoformat(timespec="minutes"), "dem": dict(dem),
            "cot": ["sp", "vung", "sl", "von", "tongTuoi", "slCoTuoi"] + [f"tuoi{t}" for t, _, _ in NHOM_TUOI],
            "dong": [[isp, iv] + [round(x) for x in v] for (isp, iv), v in sorted(o.items())]}


def doc_po(p, bang_sp, bang_vung, dm):
    import openpyxl
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    try:
        it = wb.worksheets[0].iter_rows(values_only=True)
        vt = {gd.trim(gd.chu(h)): i for i, h in enumerate(next(it)) if h is not None}
        thieu = [c for c in COT_PO if c not in vt]
        if thieu:
            raise ValueError(f"{os.path.basename(p)} thiếu cột: {', '.join(thieu)}")
        ix = {c: vt[c] for c in COT_PO}
        # (sp, vùng, trạng thái) -> [dòng PO, SL đặt, SL NCC duyệt, SL đã nhập, SL treo, SL đang về, giá trị đang về (VAT)]
        o = defaultdict(lambda: [0.0] * 7)
        ngay_dat, ngay_den = set(), set()
        dem = defaultdict(int)
        for r in it:
            if not r or r[ix["Mã sản phẩm"]] is None:
                continue
            dem["dong"] += 1
            ma = str(r[ix["Mã sản phẩm"]]).strip()
            pl = phan_loai(ma, bang_sp, r[ix["Nhóm hàng"]], r[ix["Tên Hãng"]], dem)
            if pl is None:
                continue
            kho = gd.chu(r[ix["Mã Kho Nhập"]])
            vung = bang_vung.get(str(kho).strip()) if kho is not None else None
            if not vung:
                dem["dongVungChuaRo"] += 1
                vung = VUNG_CHUA_RO
            tt = " ".join(str(r[ix["Trạng thái nhập hàng ERP"]] or "Không ghi").split())
            duyet, nhap, treo = so(r[ix["SL NCC duyệt"]]), so(r[ix["Số lượng nhập ERP"]]), so(r[ix["Số lượng treo không nhập"]])
            ve = max(duyet - nhap - treo, 0) if tt != "Đã nhập đủ" else 0
            isp = dm.i("sp", ma, [ma, " ".join(str(r[ix["Tên sản phẩm"]] or ma).split()),
                                   dm.i("nhom", pl[0]), dm.i("hang", pl[1])])
            a = o[(isp, dm.i("vung", vung), tt)]
            for k, v in enumerate((1, so(r[ix["Số lượng đặt"]]), duyet, nhap, treo, ve, ve * so(r[ix["Đơn giá VAT"]]))):
                a[k] += v
            for tap, cot in ((ngay_dat, "Ngày đặt"), (ngay_den, "Ngày nhập đến")):
                d = ngay(r[ix[cot]])
                if d:
                    tap.add(d)
    finally:
        wb.close()
    pham_vi = lambda t: [min(t).isoformat(), max(t).isoformat()] if t else None  # noqa: E731
    return {"file": os.path.basename(p), "fileLuc": gio_trong_ten(p).isoformat(timespec="minutes"), "dem": dict(dem),
            "ngayDat": pham_vi(ngay_dat), "ngayNhapDen": pham_vi(ngay_den),
            "cot": ["sp", "vung", "trangThai", "dongPo", "slDat", "slDuyet", "slDaNhap", "slTreo", "slDangVe", "gtDangVeVat"],
            "dong": [[isp, iv, tt] + [round(x) for x in v] for (isp, iv, tt), v in sorted(o.items())]}


def khoa_file(p):
    st = os.stat(p)
    return [os.path.basename(p), st.st_size, int(st.st_mtime), PHIEN_BAN]


def nguon(tskb):
    """(file tồn mới nhất, file PO mới nhất, khóa nhận biết file đổi)."""
    p_ton, p_po = moi_nhat(os.path.join(tskb, TM_TON)), moi_nhat(os.path.join(tskb, TM_PO))
    return p_ton, p_po, {"ton": khoa_file(p_ton) if p_ton else None, "po": khoa_file(p_po) if p_po else None}


def can_doc_lai(tskb, thu_muc_ket_qua):
    """True khi file tồn/PO mới nhất khác bản đã gộp (kiểm nhanh, chỉ xem tên/cỡ/giờ sửa file)."""
    try:
        with open(os.path.join(thu_muc_ket_qua, TEN_FILE), encoding="utf-8") as f:
            cu = json.load(f).get("khoa")
    except (OSError, ValueError):
        cu = None
    return cu != nguon(tskb)[2]


def cap_nhat(tskb, thu_muc_ket_qua):
    """Đọc tồn / PO mới nhất, ghi <thuMucKetQua>/ton-kho/ton-kho.json (ghi file tạm rồi đổi tên). Trả về đường dẫn."""
    ra = os.path.join(thu_muc_ket_qua, TEN_FILE)
    p_ton, p_po, khoa = nguon(tskb)
    bd = time.time()
    bang_sp, bang_vung = doc_bang_tra(tskb)
    dm = DanhMuc()
    kq = {"phienBan": PHIEN_BAN, "khoa": khoa, "taoLuc": dt.datetime.now().isoformat(timespec="seconds"),
          "nhomTuoi": [t for t, _, _ in NHOM_TUOI], "ton": None, "po": None}
    if p_ton:
        in_ra(f"   Tồn kho: đọc {os.path.basename(p_ton)} (khoảng 1,5 phút) …")
        kq["ton"] = doc_ton(p_ton, bang_sp, bang_vung, dm)
    if p_po:
        in_ra(f"   PO: đọc {os.path.basename(p_po)} …")
        kq["po"] = doc_po(p_po, bang_sp, bang_vung, dm)
    kq["dm"] = dm.ds
    os.makedirs(os.path.dirname(ra), exist_ok=True)
    tam = ra + ".tmp"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(kq, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tam, ra)
    t = kq["ton"]
    in_ra(f"   Tồn kho / PO: ghi {ra} ({time.time() - bd:.0f} giây"
          + (f"; tồn {sum(r[2] for r in t['dong']):,} máy chụp {t['chupLuc'].replace('T', ' ')}" if t else "; KHÔNG có file tồn")
          + (f"; PO {kq['po']['dem'].get('dong', 0):,} dòng" if kq["po"] else "; KHÔNG có file PO") + ")")
    return ra


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--cau-hinh", default=os.path.join(GOC, "cau-hinh.json"))
    ap.add_argument("--tskb", help="thư mục 'Cập nhật TSKB' (mặc định theo cấu hình)")
    ap.add_argument("--ket-qua", help="thư mục kết quả ngoài repo (mặc định theo cấu hình)")
    a = ap.parse_args()
    if not (a.tskb and a.ket_qua):
        with open(a.cau_hinh, encoding="utf-8") as f:
            ch = json.load(f)
        a.tskb, a.ket_qua = a.tskb or ch["thuMucTSKB"], a.ket_qua or ch["thuMucKetQua"]
    khoa = os.path.join(a.ket_qua, "ton-kho", "dang-doc.lock")  # hai lượt dựng gần nhau: không đọc trùng
    os.makedirs(os.path.dirname(khoa), exist_ok=True)
    try:
        if time.time() - os.stat(khoa).st_mtime > 1800:  # khóa bỏ dở (máy tắt giữa chừng)
            os.remove(khoa)
    except OSError:
        pass
    try:
        fd = os.open(khoa, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        in_ra("Đang có lượt khác đọc tồn kho / PO, bỏ qua")
        return
    os.close(fd)
    try:
        cap_nhat(a.tskb, a.ket_qua)
    finally:
        os.remove(khoa)


if __name__ == "__main__":
    main()
