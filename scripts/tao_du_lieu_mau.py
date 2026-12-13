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
import re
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
       'CARD', 'SẢN PHẨM', 'CON/COM', 'CHI TIẾT.AI', 'CHI TIẾT.PHÂN KHÚC', 'CHI TIẾT.PMH OFFICE', 'Online offline.Online/Offline',
       'DOANH THU CUỐI', 'MỐC', 'DAY', 'MONTH', 'TUẦN', 'THỨ', 'Mã kho tạo', 'YEAR']

def phan_khuc(gia):
    """Phân khúc theo giá bán (đồng, đã gồm VAT)."""
    return "Entry" if gia < 17_000_000 else "Mid" if gia < 24_000_000 else "Hi-End" if gia < 29_000_000 else "Premium"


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
            card = r.choices(["3050", "4050", "4060", "5050", "5060", "5070"], [30, 25, 10, 15, 12, 8])[0] if gaming else ("MX570" if r.random() < 0.08 else "")
            ds.append(dict(ma=str(ma), ten=ten, nganh="Laptop", nhom="Laptop", th=th, gia=gia, trong_so=r.uniform(1, 6),
                           chip=chip, ram=ram, ai=ai, size=size, sp="Gaming" if gaming else "Non Gaming", card=card))
            ma += 1
    # IT: tên sản phẩm có cấu trúc giống dữ liệu thật để thử phân loại theo tên
    # (vài tên cố ý không ghi loại, vd. "Máy in Inkwell HL-2450DW", để lớp suy luận đoán theo sản phẩm cùng dòng)
    IT = [
        ("Máy in, Fax", "Inkwell", "Máy in Laser Inkwell HL-2300D/đơn năng", 2.6, None),
        ("Máy in, Fax", "Inkwell", "Máy in laser Inkwell HL-2360DW wifi/đơn năng", 3.4, None),
        ("Máy in, Fax", "Inkwell", "Máy in Inkwell HL-2450DW/Trắng", 3.9, None),
        ("Máy in, Fax", "Inkwell", "Máy in laser đa năng Inkwell DCP-B760DW wifi (In/Scan/Copy)", 5.9, None),
        ("Máy in, Fax", "Papyra", "Máy in phun màu Papyra T-310 đa năng (In/Scan/Copy)/Đen", 3.5, None),
        ("Máy in, Fax", "Papyra", "Máy in phun màu Papyra T-530DW đa năng (In/Scan/Copy/Wifi)", 4.8, None),
        ("Máy in, Fax", "Papyra", "Máy in Papyra T-730DW (In/Scan/Copy)", 5.6, None),
        ("Máy in, Fax", "Kestrel", "Máy in nhiệt Kestrel N43 Bluetooth/Trắng", 1.9, None),
        ("Màn hình, Máy tính để bàn", "Vistaro", 'Màn hình máy tính Vistaro VP24 23.8"FHD/IPS/100Hz/1ms/HDMI', 2.4, "Non Gaming"),
        ("Màn hình, Máy tính để bàn", "Vistaro", 'Màn hình máy tính Vistaro VP27 27"FHD/IPS/100Hz/5ms/HDMI', 3.1, "Non Gaming"),
        ("Màn hình, Máy tính để bàn", "Vistaro", 'Màn hình máy tính Vistaro VG27Q 27"2K/IPS/165Hz/1ms/HDMI/DP', 5.9, "Gaming"),
        ("Màn hình, Máy tính để bàn", "Pixelia", 'Màn hình máy tính Pixelia PX22 21.45"FHD/VA/120Hz/1ms/HDMI', 1.9, "Non Gaming"),
        ("Màn hình, Máy tính để bàn", "Pixelia", 'Màn hình máy tính Pixelia PX25G 24.5"FHD/IPS/180Hz/1ms/HDMI/DP', 3.6, "Gaming"),
        ("Màn hình, Máy tính để bàn", "Pixelia", 'Màn hình máy tính Pixelia PX27U 27"4K/IPS/60Hz/5ms/HDMI', 7.9, "Đồ họa"),
        ("Màn hình, Máy tính để bàn", "Zenith", 'Màn hình máy tính Zenith ZO27 27"2K/OLED/240Hz/0.03ms/HDMI/DP', 15.9, "Gaming"),
        ("Màn hình, Máy tính để bàn", "Zenith", 'Màn hình máy tính Zenith ZM24 23.8"FHD/144Hz/1ms/HDMI', 2.9, "Gaming"),
        ("Máy tính nguyên bộ", "Vistaro", "Máy tính nguyên bộ Vistaro D5 i5 12400/16GB/512GB/KB/Mouse/Win11", 12.9, None),
        ("Máy tính nguyên bộ", "Vistaro", 'Máy tính để bàn AIO Vistaro A24 i3 1215U/8GB/256GB/23.8"F/WLKB/WLMouse', 10.9, None),
        ("Máy tính nguyên bộ", "Nimbus", "MiniPC Nimbus N1 N100/8GB/256GB/Win11", 5.5, None),
        ("Máy tính nguyên bộ", "Nimbus", "Nimbus N1 Pro i3 1215U/8GB/256GB/Đen", 6.9, None),
        ("Máy tính nguyên bộ", "Nimbus", "Máy tính nguyên bộ Nimbus G7 i7 13700F/16GB/1TB/RTX4060 8GB/Win11", 27.9, None),
        ("Hộp mực, giấy in", "Inkwell", "Hộp mực Inkwell TN-230 (HL-23xx/DCP-B7xx)", 0.9, None),
        ("Hộp mực, giấy in", "Papyra", "Mực in phun Papyra BT-500 Đen (T-xxx)", 0.25, None),
        ("Hộp mực, giấy in", "Papyra", "Mực in phun Papyra BT-500 Xanh (T-xxx)", 0.22, None),
        ("Hộp mực, giấy in", "Papyra", "Giấy in Papyra A4 70gsm 500 tờ", 0.09, None),
    ]
    for nhom, th, ten, gia_tr, loai in IT:
        gia = int(gia_tr * r.uniform(0.95, 1.05) * 1_000_000 // 10_000 * 10_000)
        m = re.search(r'(\d{2}(?:\.\d+)?)"', ten) if nhom.startswith("Màn hình") else None
        ds.append(dict(ma=str(ma), ten=ten, nganh="IT", nhom=nhom, th=th, gia=gia,
                       trong_so=r.uniform(0.6, 2.5), chip=None, ram=None, ai=None, size=(m.group(1) + '"') if m else None, sp=loai))
        ma += 1
    # Phần mềm
    for ten, gia, ts in [("Officium 365 Personal 1 năm 1 user Key Online", 790_000, 6.0),
                         ("Officium Home 2024 Retail Online", 2_390_000, 2.5),
                         ("Officium 365 Family 1 năm 6 users Key Online", 990_000, 1.2),
                         ("Officium Win Home 11 64-bit Online", 2_990_000, 0.3),
                         ("Officium Home & Business 2024 Retail Key", 5_990_000, 0.1)]:
        ds.append(dict(ma=str(ma), ten=ten, nganh="Software", nhom="Software (số Lượng)", th="Officium", gia=gia,
                       trong_so=ts, chip=None, ram=None, ai=None, size=None, sp=None))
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
                'SIZE': sp["size"] or "", 'CARD': sp.get("card") or "", 'SẢN PHẨM': sp["sp"] or "",
                'CON/COM': "Consumer" if sp["chip"] else "", 'CHI TIẾT.AI': sp["ai"] or "",
                'CHI TIẾT.PHÂN KHÚC': phan_khuc(sp["gia"]) if sp["chip"] else "",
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
