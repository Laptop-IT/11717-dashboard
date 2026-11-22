"""
Tạo dữ liệu MẪU (hoàn toàn giả) có cùng cấu trúc cột với dữ liệu thật.
Tên sản phẩm, thương hiệu, cửa hàng, khu vực, khách hàng, IMEI và mọi con số đều là bịa.

  python scripts/tao_du_lieu_mau.py   -> ghi du-lieu-mau/2024.csv, 2025.csv, 2026.csv
"""

import csv
import datetime as dt
import math
import os
import random
import sys

THU_MUC_GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THU_MUC_RA = os.path.join(THU_MUC_GOC, "du-lieu-mau")
NGAY_DAU = dt.date(2024, 1, 1)  # giống dữ liệu thật: bắt đầu từ đầu năm 2024
NGAY_CUOI = dt.date(2026, 11, 21)
DONG_MOI_NGAY = 11

COT = ['Mã sản phẩm', 'Tên sản phẩm', 'Tên sản phẩm của hãng', 'VAT', '% VAT', 'IMEI', 'Trạng thái sản phẩm',
       'Ngày xuất', 'Số lượng', 'Giá vốn', 'Giá bán', 'Giá niêm yết', 'Giá chuẩn', 'Hình thức xuất',
       'Mã yêu cầu xuất', 'Tên khách hàng', 'Kho tạo', 'Kho xuất', 'Giá nhập mua', 'Ngày nhận hàng',
       'Nhà cung cấp', 'MÃ KHO', 'Vùng', 'Tỉnh/TP', 'Khu vực trên BCNB', 'Ngành hàng', 'Nhóm hàng',
       'Thương hiệu', 'TTLT.NHÓM SIÊU THỊ', 'DÒNG SẢN PHẨM', 'CHIP', 'GEN', 'CORE', 'RAM', 'Ổ CỨNG', 'SIZE',
       'CARD', 'SẢN PHẨM', 'CON/COM', 'CHI TIẾT.AI', 'CHI TIẾT.PMH OFFICE', 'Online offline.Online/Offline',
       'DOANH THU CUỐI', 'MỐC', 'DAY', 'MONTH', 'TUẦN', 'THỨ', 'Mã kho tạo', 'YEAR']

THUONG_HIEU_LAPTOP = ["Aurora", "Nimbus", "Vertex", "Kestrel", "Orion", "Lumen", "Zenith"]
THUONG_HIEU_IT = ["Inkwell", "Papyra", "Vistaro", "Pixelia"]
THUONG_HIEU_PM = ["Officium"]
KHU_VUC = ["Khu vực Bắc A", "Khu vực Bắc B", "Khu vực Duyên Hải", "Khu vực Cao Nguyên",
           "Khu vực Trung Tâm", "Khu vực Nam A", "Khu vực Nam B", "Khu vực Tây"]
TRONG_SO_KHU_VUC = [8, 5, 5, 9, 11, 9, 6, 7]
LOAI_SHOP = ["1.Shop Mẫu A", "2.Shop Mẫu B", "3.Shop Mẫu C", "4.Shop Mẫu D"]
HINH_THUC = [("3 - Bán tại cửa hàng", "Offline", 60), ("201 - Bán trả góp tại cửa hàng", "Offline", 24),
             ("8 - Bán online", "Online", 11), ("601 - Bán trả góp online", "Online", 3),
             ("2326 - Đổi bảo hành", "Offline", 2)]
THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
HO = ["Nguyễn Văn", "Trần Thị", "Lê Minh", "Phạm Thu", "Hoàng Anh", "Vũ Đức"]
TEN = ["An", "Bình", "Chi", "Dũng", "Giang", "Hà", "Khoa", "Linh", "Minh", "Ngọc"]


def tao_san_pham(r):
    ds = []
    ma = 9000000000001
    # Laptop
    dong_may = ["Air", "Pro", "Flex", "Edge", "Nova", "Max"]
    for th in THUONG_HIEU_LAPTOP:
        for j in range(r.randint(4, 6)):
            gaming = r.random() < 0.25
            chip = r.choices(["Intel", "AMD", "Qualcomm"], [70, 26, 4])[0]
            ram = r.choices(["8GB", "16GB", "24GB", "32GB"], [18, 64, 8, 10])[0]
            ai = r.choices(["Non AI", "AI PC", "Copilot+ PC"], [78, 18, 4])[0]
            size = r.choice(['14"', '15.6"', '16"'])
            gia = r.randint(11, 32 if gaming else 26) * 1_000_000 + r.choice([490_000, 990_000])
            ten = f"Laptop {th} {r.choice(dong_may)} {r.randint(13, 16)}{chr(65 + j)}"
            ds.append(dict(ma=str(ma), ten=ten, nganh="Laptop", nhom="Laptop", th=th, gia=gia, trong_so=r.uniform(1, 6),
                           chip=chip, ram=ram, ai=ai, size=size, sp="Gaming" if gaming else "Non Gaming"))
            ma += 1
    # IT
    for th, nhom, ten_loai, gia_min, gia_max in [
        ("Inkwell", "Máy in, Fax", "Máy in laser", 2, 7), ("Papyra", "Máy in, Fax", "Máy in phun", 3, 6),
        ("Vistaro", "Màn hình, Máy tính để bàn", "Màn hình", 2, 9), ("Pixelia", "Màn hình, Máy tính để bàn", "Màn hình", 3, 12),
        ("Vistaro", "Máy tính nguyên bộ", "PC văn phòng", 8, 18), ("Inkwell", "Hộp mực, giấy in", "Hộp mực", 0.4, 1.2),
        ("Zenith", "Màn hình, Máy tính để bàn", "Màn hình", 2, 8), ("Kestrel", "Máy in, Fax", "Máy in laser", 2, 5),
        ("Nimbus", "Máy tính nguyên bộ", "PC gaming", 15, 30), ("Papyra", "Hộp mực, giấy in", "Giấy in", 0.1, 0.3),
    ]:
        for j in range(r.randint(2, 4)):
            gia = int(r.uniform(gia_min, gia_max) * 1_000_000 // 10_000 * 10_000)
            size = r.choice(['23.8"', '24.5"', '27"', '34"']) if ten_loai == "Màn hình" else None
            ds.append(dict(ma=str(ma), ten=f"{ten_loai} {th} M{r.randint(100, 999)}", nganh="IT", nhom=nhom, th=th, gia=gia,
                           trong_so=r.uniform(0.6, 2.5), chip=None, ram=None, ai=None, size=size, sp=None))
            ma += 1
    # Phần mềm
    for ten, gia in [("Phần mềm Officium Gia đình 1 năm", 990_000), ("Phần mềm Officium Cá nhân 1 năm", 790_000),
                     ("Phần mềm Officium Doanh nghiệp", 2_490_000)]:
        ds.append(dict(ma=str(ma), ten=ten, nganh="Software", nhom="Software (số Lượng)", th="Officium", gia=gia,
                       trong_so=4.0, chip=None, ram=None, ai=None, size=None, sp=None))
        ma += 1
    return ds


def tao_cua_hang(r):
    ds = []
    for i in range(150):
        kv = r.choices(range(len(KHU_VUC)), TRONG_SO_KHU_VUC)[0]
        ma = str(10000 + i * 37)
        li = r.choices(range(len(LOAI_SHOP)), [1, 3, 4, 4])[0]
        ds.append(dict(ma=ma, ten=f"{ma} - CỬA HÀNG MẪU {i + 1:03d}", kv=KHU_VUC[kv], vung=f"Vùng mẫu {kv * 3 + i % 3 + 1:02d}",
                       tinh=f"Tỉnh mẫu {kv * 3 + i % 3 + 1:02d}", loai=LOAI_SHOP[li],
                       trong_so=[4.0, 2.2, 1.3, 0.8][li] * r.uniform(0.5, 1.5),
                       xu_huong=r.uniform(-0.35, 0.45)))  # cửa hàng tăng / giảm theo thời gian
    return ds


def he_so_mua_vu(d):
    # đỉnh mùa tựu trường (tháng 8–9), thấp sau Tết; cuối tuần đông hơn; tăng trưởng nhẹ theo năm
    mua = 1 + 0.55 * math.exp(-((d.timetuple().tm_yday - 240) / 28) ** 2) - 0.2 * math.exp(-((d.timetuple().tm_yday - 40) / 15) ** 2)
    tuan = [0.9, 0.88, 0.9, 0.87, 0.97, 1.2, 1.45][d.weekday()]
    tang = 1 + 0.12 * (d - NGAY_DAU).days / 365
    return mua * tuan * tang


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    r = random.Random(11717)
    san_pham = tao_san_pham(r)
    cua_hang = tao_cua_hang(r)
    os.makedirs(THU_MUC_RA, exist_ok=True)
    theo_nam = {}
    so_don = 1
    tong_ngay = (NGAY_CUOI - NGAY_DAU).days
    d = NGAY_DAU
    while d <= NGAY_CUOI:
        t = (d - NGAY_DAU).days / tong_ngay  # 0 → 1 theo thời gian
        # laptop AI bán ngày càng chạy; cửa hàng tăng/giảm dần theo xu hướng riêng
        trong_so_sp = [s["trong_so"] * ((0.25 + 2.2 * t) if s["ai"] and s["ai"] != "Non AI" else 1) for s in san_pham]
        trong_so_ch = [c["trong_so"] * max(0.15, 1 + c["xu_huong"] * (t - 0.5) * 2) for c in cua_hang]
        n = max(1, int(r.gauss(DONG_MOI_NGAY * he_so_mua_vu(d), 2)))
        for _ in range(n):
            sp = r.choices(san_pham, trong_so_sp)[0]
            ch = r.choices(cua_hang, trong_so_ch)[0]
            ht, kenh, _ = r.choices(HINH_THUC, [h[2] for h in HINH_THUC])[0]
            tra_lai = r.random() < 0.035
            sl = -1 if tra_lai else (r.choice([1, 1, 1, 2]) if sp["nganh"] != "Laptop" else 1)
            gia_niem_yet = sp["gia"] / 1.08
            gia_ban = gia_niem_yet * r.uniform(0.86, 1.0)
            gia_von = gia_niem_yet * r.uniform(0.80, 0.90)
            ngay_nhan = d - dt.timedelta(days=r.randint(3, 60))
            dong = {
                'Mã sản phẩm': sp["ma"], 'Tên sản phẩm': sp["ten"], 'Tên sản phẩm của hãng': sp["ten"].upper(),
                'VAT': 8, '% VAT': 100, 'IMEI': f"MAU{r.randint(10**9, 10**10 - 1)}" if sp["nganh"] != "Software" else "",
                'Trạng thái sản phẩm': "1 - Mới", 'Ngày xuất': d.isoformat(), 'Số lượng': sl,
                'Giá vốn': round(gia_von, 4), 'Giá bán': round(gia_ban, 4), 'Giá niêm yết': round(gia_niem_yet, 4),
                'Giá chuẩn': round(gia_von, 4), 'Hình thức xuất': ht, 'Mã yêu cầu xuất': f"MAU{so_don:08d}",
                'Tên khách hàng': f"{r.choice(HO)} {r.choice(TEN)} (mẫu)", 'Kho tạo': ch["ten"], 'Kho xuất': ch["ten"],
                'Giá nhập mua': round(gia_von, 4), 'Ngày nhận hàng': ngay_nhan.isoformat(),
                'Nhà cung cấp': f"NCC mẫu {int(sp['ma']) % 5 + 1}", 'MÃ KHO': ch["ma"], 'Vùng': ch["vung"],
                'Tỉnh/TP': ch["tinh"], 'Khu vực trên BCNB': ch["kv"], 'Ngành hàng': sp["nganh"], 'Nhóm hàng': sp["nhom"],
                'Thương hiệu': sp["th"], 'TTLT.NHÓM SIÊU THỊ': ch["loai"], 'DÒNG SẢN PHẨM': "",
                'CHIP': sp["chip"] or "", 'GEN': "", 'CORE': "", 'RAM': sp["ram"] or "", 'Ổ CỨNG': "512GB" if sp["chip"] else "",
                'SIZE': sp["size"] or "", 'CARD': "", 'SẢN PHẨM': sp["sp"] or "",
                'CON/COM': "Consumer" if sp["chip"] else "", 'CHI TIẾT.AI': sp["ai"] or "",
                'CHI TIẾT.PMH OFFICE': r.choice(["Có", "Không"]) if sp["chip"] else "",
                'Online offline.Online/Offline': kenh, 'DOANH THU CUỐI': round(gia_ban * sl, 4),
                'MỐC': (d - dt.date(d.year, 1, 1)).days, 'DAY': d.day, 'MONTH': d.month,
                'TUẦN': d.isocalendar()[1], 'THỨ': THU[d.weekday()], 'Mã kho tạo': ch["ma"], 'YEAR': d.year,
            }
            theo_nam.setdefault(d.year, []).append(dong)
            so_don += 1
        d += dt.timedelta(days=1)

    for nam, dong in theo_nam.items():
        duong_dan = os.path.join(THU_MUC_RA, f"{nam}.csv")
        with open(duong_dan, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=COT)
            w.writeheader()
            w.writerows(dong)
        print(f"Đã ghi {duong_dan}: {len(dong):,} dòng")


if __name__ == "__main__":
    main()
