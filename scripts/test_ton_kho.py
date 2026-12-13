"""
Kiểm thử tồn kho / hàng đặt (scripts/ton_kho.py + lệnh ton / dat-hang của tra_so.py) bằng DỮ LIỆU GIẢ, không đụng file thật.
Chạy: python -I scripts/test_ton_kho.py
"""

import argparse
import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openpyxl  # noqa: E402
import ton_kho  # noqa: E402
import tra_so  # noqa: E402

KET_QUA = []


def kiem(ten, dung, chi_tiet=""):
    KET_QUA.append(dung)
    print(("ĐẠT  " if dung else "SAI  ") + ten + ("" if dung else f"\n     {chi_tiet}"))


def ghi_xlsx(p, dong):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    wb = openpyxl.Workbook()
    for r in dong:
        wb.active.append(r)
    wb.save(p)


COT_TON = ["Mã siêu thị", "Tên siêu thị", "Thương hiệu công ty", "Ngành hàng", "Nhóm hàng", "Nhà sản xuất", "Mã sản phẩm",
           "Tên sản phẩm", "Mã hình thức nhập", "Tên hình thức nhập", "Ngày nhập", "Số hóa đơn", "Ngày hóa đơn",
           "Tên khách hàng", "IMEI_1", "Trạng thái sản phẩm", "Số lượng", "Giá vốn", "Giá nhập", "Giá chuẩn"]


def dong_ton(kho, ma, ten, ngay_nhap, sl, gv, nhom="42 - Laptop", nsx="Dell"):
    return [kho, f"{kho} - ST giả", "dienmayxanh", "22 - Laptop", nhom, nsx, ma, ten, 4, "Nhập mua", ngay_nhap, "HD-BI-MAT",
            None, "KHACH-BI-MAT", "IMEI-BI-MAT", "1 - Mới", sl, gv, gv, gv]


COT_PO = ["Mã sản phẩm", "Tên sản phẩm", "Số lượng đặt", "SL NCC duyệt", "Số lượng treo không nhập", "Trạng thái nhập hàng ERP",
          "Số lượng nhập ERP", "Mã Kho Nhập", "Mã PO", "Ngày đặt", "Ngày nhập đến", "Tên khách hàng", "Đơn giá VAT", "Nhóm hàng",
          "Tên Hãng"]


def tao_nguon(tskb):
    ghi_xlsx(os.path.join(tskb, "NSX,ngành hàng,nhóm hàng", "sp.xlsx"), [
        ["Mã sản phẩm", "Ngành hàng", "Nhóm hàng", "Thương hiệu"],
        ["L1", "Laptop", "Laptop", "Dell"], ["L2", "Laptop", "Laptop", "HP"], ["M1", "IT", "Máy in, Fax", "Canon"],
        ["P1", "IT", "Máy in, Fax", "HP"], ["AP1", "Laptop", "Laptop", "Apple"]])
    ghi_xlsx(os.path.join(tskb, "Miền,vùng,tỉnh", "mien.xlsx"), [
        ["Mã chi nhánh", "Vùng", "Tỉnh/TP", "Khu vực trên BCNB"], [1, "x", "Hà Nội", "Vùng Hà Nội +"],
        [2, "x", "Hồ Chí Minh", "Vùng Hồ Chí Minh"]])
    ghi_xlsx(os.path.join(tskb, ton_kho.TM_TON, "Tồn kho chi tiết (SLL)_20261203_2236.xlsx"), [
        COT_TON,
        dong_ton(1, "L1", "Dell A", dt.datetime(2026, 11, 20, 9), 1, 10e6),      # 13 ngày
        dong_ton(2, "L1", "Dell A", dt.datetime(2026, 7, 1), 1, 12e6),           # 155 ngày → 91-180
        dong_ton(1, "L2", "HP B", dt.datetime(2025, 11, 1), 2, 15e6, nsx="HP"),  # > 180
        dong_ton(99, "M1", "Canon C", None, 1, 3e6, "1131 - Máy in, Fax", "Canon"),  # kho ngoài bảng chi nhánh, thiếu ngày nhập
        dong_ton(1, "AP1", "Apple D", dt.datetime(2026, 11, 1), 5, 30e6, nsx="Apple"),
        dong_ton(2, "X9", "Switch E", dt.datetime(2026, 10, 1), 1, 1e6, "1272 - Thiết bị mạng", "D-LINK")])  # ngoài bảng tra
    ghi_xlsx(os.path.join(tskb, ton_kho.TM_PO, "Tình hình đặt hàng_20261203_2237.xlsx"), [
        COT_PO,
        ["P1   ", "Máy in HP", 5, 5, 1, "Chưa nhập", 2, 1, "PO-BI-MAT", "30/11/2026", "10/12/2026", "NCC-BI-MAT", "1,000,000", "Máy in, Fax", "HP"],
        ["P1", "Máy in HP", 3, 3, 0, "Đã nhập đủ", 3, 2, "PO-BI-MAT", "27/11/2026", "07/12/2026", "NCC-BI-MAT", "1,000,000", "Máy in, Fax", "HP"],
        ["L1", "Dell A", 4, 4, 0, "Chưa nhập", 0, 2, "PO-BI-MAT", "03/12/2026", "13/12/2026", "NCC-BI-MAT", "20,000,000", "Laptop", "Dell"],
        ["AP1", "Apple D", 9, 9, 0, "Chưa nhập", 0, 1, "PO-BI-MAT", "03/12/2026", "13/12/2026", "NCC-BI-MAT", "30,000,000", "Laptop", "Apple"]])


def dashboard_gia():
    """Dashboard giả tối thiểu: bán Laptop Dell 30 ngày = 30 (7 ngày cuối 14); Đã sử dụng Dell 100 (phải bị loại)."""
    dau = dt.date(2026, 1, 1)
    cuoi = dt.date(2026, 12, 3)
    i = lambda d: (d - dau).days  # noqa: E731
    C = {"d": [], "g": [], "sl": [], "dt": [], "tg": [], "ol": [], "don": []}

    def ban(d, g, sl):
        for k, v in (("d", i(d)), ("g", g), ("sl", sl), ("dt", 0), ("tg", 0), ("ol", 0), ("don", 0)):
            C[k].append(v)
    ban(dt.date(2026, 11, 1), 0, 50)   # ngoài cửa sổ 30 ngày
    ban(dt.date(2026, 11, 10), 0, 16)  # trong 30 ngày, ngoài 7 ngày
    ban(dt.date(2026, 11, 28), 0, 14)  # trong 7 ngày
    ban(dt.date(2026, 11, 28), 3, 100)  # Đã sử dụng – không tính
    D = {"meta": {"ngayDau": dau.isoformat(), "ngayCuoi": cuoi.isoformat(), "donVi": 1, "taoLuc": "2026-12-04T08:00:00"},
         "dm": {"nhom": ["Laptop", "Máy in, Fax", "Software (số Lượng)", "Đã sử dụng"], "hang": ["Dell", "HP", "Canon", "Microsoft"],
                "gb": [[0, 0], [0, 1], [1, 2], [3, 0]], "kv": ["Vùng Hà Nội +", "Vùng Online"]},
         "C": C, "D": {}, "P": {"M": {}, "N": {}}, "sp": [], "ST": {"R": [], "M": {}}, "kho": []}
    return tra_so.E(D)


def chay(ham, **kw):
    a = argparse.Namespace(**{"nhom": None, "hang": None, "vung": None, "theo": None, "top": 10, "xep": "von", **kw})
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            ham(a)
    except tra_so.Loi as e:
        return "LỖI TRA SỐ: " + str(e)
    return out.getvalue()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tm:
        tskb, kq = os.path.join(tm, "tskb"), os.path.join(tm, "kq")
        os.makedirs(kq)
        tao_nguon(tskb)
        tra_so.cau_hinh = lambda: {"thuMucKetQua": kq, "thuMucTSKB": tskb}
        e = dashboard_gia()
        tra_so.nap = lambda: e

        r = chay(tra_so.lenh_ton)
        kiem("Chưa gộp → KHÔNG ĐỦ SỐ", "KHÔNG ĐỦ SỐ" in r, r)
        kiem("Chưa gộp → cần đọc lại", ton_kho.can_doc_lai(tskb, kq))

        with contextlib.redirect_stdout(io.StringIO()):
            ton_kho.cap_nhat(tskb, kq)
        p = os.path.join(kq, ton_kho.TEN_FILE)
        tho = open(p, encoding="utf-8").read()
        K = json.loads(tho)
        kiem("Bản gộp không chứa IMEI / tên khách / số HĐ / mã PO / NCC",
             not any(x in tho for x in ("IMEI-BI-MAT", "KHACH-BI-MAT", "HD-BI-MAT", "PO-BI-MAT", "NCC-BI-MAT")))
        kiem("Gộp xong → không cần đọc lại", not ton_kho.can_doc_lai(tskb, kq))
        kiem("Bỏ Apple (tồn 1 dòng, PO 1 dòng)", K["ton"]["dem"].get("apple") == 1 and K["po"]["dem"].get("apple") == 1, K["ton"]["dem"])
        kiem("Mã ngoài bảng tra lấy nhóm/hãng trong file", "Thiết bị mạng" in K["dm"]["nhom"] and "D-LINK" in K["dm"]["hang"]
             and K["ton"]["dem"].get("ngoaiBangTra") == 1, K["dm"])
        kiem("Kho ngoài bảng chi nhánh → vùng chưa rõ", ton_kho.VUNG_CHUA_RO in K["dm"]["vung"])
        kiem("Mã SP có khoảng trắng thừa (PO) vẫn khớp", sum(1 for s in K["dm"]["sp"] if s[0] == "P1") == 1)

        r = chay(tra_so.lenh_ton)
        kiem("Tổng tồn SL 6, vốn 56,0 tr", "Tồn SL 6; giá trị vốn 56,0 tr" in r, r)
        kiem("Trên 90 ngày tuổi SL 3", "trên 90 ngày tuổi SL 3 (50,0% SL)" in r, r)
        kiem("Đếm thiếu ngày nhập", "không rõ ngày nhập: 1" in r, r)
        kiem("Ghi giờ chụp + 'không phải tồn lúc này'", "chụp lúc 22:36 ngày 03/12/2026" in r and "KHÔNG phải tồn lúc này" in r, r)
        kiem("Tổng: bán 30 ngày bỏ hàng Đã sử dụng (SL 30)", "Bán 30 ngày (04/11/2026 – 03/12/2026) SL 30 " in r, r)

        r = chay(tra_so.lenh_ton, nhom="laptop", hang="dell")
        kiem("Dell Laptop: SL 2, vốn 22,0 tr", "Tồn SL 2; giá trị vốn 22,0 tr" in r, r)
        kiem("Ngày tồn 30 ngày = 2 / (30/30) = 2,0", "SL 30 → ngày tồn 2,0 ngày" in r, r)
        kiem("Ngày tồn 7 ngày = 2 / (14/7) = 1,0", "SL 14 → ngày tồn 1,0 ngày" in r, r)

        r = chay(tra_so.lenh_ton, theo="hang")
        kiem("Theo hãng: HP đứng đầu theo vốn (30,0 tr), Dell kèm ngày tồn",
             "1. HP: SL 2, vốn 30,0 tr" in r and "2. Dell: SL 2, vốn 22,0 tr" in r and "ngày tồn 2,0" in r, r)
        r = chay(tra_so.lenh_ton, theo="san-pham", xep="tren-90")
        kiem("Xếp theo SL trên 90 ngày: HP B đầu, Dell A thứ hai", "1. HP B [L2]" in r and "2. Dell A [L1]" in r, r)
        kiem("Theo sản phẩm thiếu số bán chi tiết: dòng TỔNG vẫn có ngày tồn", "SL 30 → ngày tồn" in r
             and "(Ngày tồn theo sản phẩm: KHÔNG ĐỦ SỐ" in r, r)
        r = chay(tra_so.lenh_ton, theo="tuoi")
        kiem("Theo tuổi: >180 SL 2, vốn ước 30,0 tr", "- >180 ngày: SL 2 (33,3%), vốn ước 30,0 tr" in r, r)
        r = chay(tra_so.lenh_ton, theo="vung")
        kiem("Theo vùng: thiếu số bán theo siêu thị → KHÔNG ĐỦ SỐ ngày tồn, vẫn có SL",
             "KHÔNG ĐỦ SỐ" in r and "Vùng Hồ Chí Minh: SL 2" in r, r)
        r = chay(tra_so.lenh_ton, hang="microsoft")
        kiem("Hãng có trên dashboard nhưng không còn tồn → tồn 0", "tồn 0" in r, r)
        r = chay(tra_so.lenh_ton, hang="xyz")
        kiem("Hãng lạ → LỖI kèm danh sách", r.startswith("LỖI TRA SỐ") and "Dell" in r, r)
        r = chay(tra_so.lenh_ton, theo="ngay")
        kiem("--theo sai → LỖI", r.startswith("LỖI TRA SỐ"), r)

        tra_so.nap = lambda: (_ for _ in ()).throw(tra_so.Loi("không có dashboard"))
        r = chay(tra_so.lenh_ton, hang="dell")
        kiem("Không đọc được dashboard → vẫn có SL, ngày tồn KHÔNG ĐỦ SỐ", "Tồn SL 2" in r and "Ngày tồn: KHÔNG ĐỦ SỐ" in r, r)
        tra_so.nap = lambda: e

        r = chay(tra_so.lenh_dat_hang)
        kiem("PO: đang về = duyệt − nhập − treo, bỏ dòng 'Đã nhập đủ' (SL 6)", "ĐANG VỀ SL 6" in r, r)
        kiem("PO: giá trị đang về có VAT = 2×1 tr + 4×20 tr = 82,0 tr", "giá trị 82,0 tr (có VAT)" in r, r)
        kiem("PO: in khoảng ngày đặt / hẹn nhập", "đơn đặt ngày 27/11/2026 – 03/12/2026" in r and "06/12" not in r
             and "07/12/2026 – 13/12/2026" in r, r)
        r = chay(tra_so.lenh_dat_hang, hang="hp", theo="trang-thai")
        kiem("PO HP theo trạng thái", "Chưa nhập: đang về SL 2" in r and "Đã nhập đủ: đang về SL 0" in r, r)
        r = chay(tra_so.lenh_dat_hang, hang="canon")
        kiem("PO không có dòng → nói rõ", "không có dòng đặt hàng" in r, r)

        K2 = dict(K, ton=dict(K["ton"], chupLuc="2026-12-03T08:15"))
        kiem("Chụp trước 20h → tồn cuối ngày hôm trước", tra_so.ngay_ton_d(K2)[1] == dt.date(2026, 12, 2))

        ghi_xlsx(os.path.join(tskb, ton_kho.TM_TON, "Tồn kho chi tiết (SLL)_20261204_2230.xlsx"), [COT_TON])
        r = chay(tra_so.lenh_ton)
        kiem("Có file tồn mới hơn → cảnh báo, vẫn trả số file cũ", "⚠ Có file tồn/PO mới hơn" in r and "Tồn SL 6" in r, r)
        kiem("Có file tồn mới hơn → cần đọc lại", ton_kho.can_doc_lai(tskb, kq))
    print(f"\n{sum(KET_QUA)}/{len(KET_QUA)} ca đạt")
    sys.exit(0 if all(KET_QUA) else 1)


if __name__ == "__main__":
    main()
