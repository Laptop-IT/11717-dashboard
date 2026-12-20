"""
Phân loại sản phẩm theo TÊN cho các nhóm hàng chưa có cột phân loại (máy in, màn hình, phần mềm, máy bộ, hộp mực).

Thứ tự ưu tiên cho mỗi thuộc tính của mỗi sản phẩm:
  1. Quy tắc riêng    – file quy-tac-rieng.csv do người dùng ghi (luôn thắng)
  2. Tra cứu          – file tra-cuu.csv: kết quả đã tra trên trang hãng / nhà bán lẻ, có ghi nguồn
  3. Từ khóa          – quy tắc trong file này (vd. tên có "laser" → Laser)
  4. Mặc định         – thuộc tính có/không (vd. không ghi wifi → Không wifi)
  5. Suy luận         – học từ các sản phẩm đã phân loại chắc chắn (cùng hãng, cùng mã dòng máy…)
  6. Chưa phân loại

Đối chiếu (ghi vào kiem-tra-phan-loai.csv mỗi lần chạy):
  - Mâu thuẫn: quy tắc riêng / tra cứu khác với từ khóa trong tên → cần xem lại.
  - Vô lý giữa các thuộc tính: vd. máy in nhiệt mà đa năng, màn hình gaming mà ≤100Hz.
  - Kiểm tra lớp suy luận: che kết quả từ khóa của từng sản phẩm, cho máy đoán lại, đo tỷ lệ đoán đúng.
  - Tỷ trọng doanh thu theo cách phân loại (chắc chắn / suy luận / chưa rõ) → hiện trên dashboard.

File CSV dùng chung định dạng (UTF-8, có dòng tiêu đề):
  chuoi_trong_ten,thuoc_tinh,gia_tri,nguon,ghi_chu
  DCP-L,Công nghệ in,Laser,brother.com,Dòng DCP-L của Brother là laser
"chuoi_trong_ten" so khớp không phân biệt hoa/thường với tên sản phẩm; chuỗi dài hơn được ưu tiên.
"""

import csv
import os
import re
from collections import Counter, defaultdict

CHAC = ("quy tắc riêng", "tra cứu", "từ khóa", "mặc định")  # các cách được coi là chắc chắn
CHUA = "Chưa phân loại"


def _r(p):
    return re.compile(p, re.I)


def _theo_tu_khoa(*luat):
    """luat: (giá trị, regex) theo thứ tự ưu tiên → hàm(tên) trả về (giá trị, từ khóa khớp) hoặc None."""
    luat = [(gt, _r(p)) for gt, p in luat]

    def f(ten, _sp=None):
        for gt, rx in luat:
            m = rx.search(ten)
            if m:
                return gt, m.group(0)
        return None
    return f


def _tan_so(ten, _sp=None):
    m = re.search(r"(\d{2,3})\s*hz", ten, re.I)
    if not m:
        return None
    hz = int(m.group(1))
    return ("≤100Hz" if hz <= 100 else "120–144Hz" if hz <= 144 else "165Hz+"), m.group(0)


def _muc_dich_man_hinh(ten, sp=None):
    gt = (sp or {}).get("loai")  # cột "SẢN PHẨM" trong dữ liệu (Gaming / Non Gaming / Đồ họa / Văn phòng / Di động)
    if gt:
        return {"non gaming": "Phổ thông"}.get(gt.casefold(), gt), "cột SẢN PHẨM"
    # cột trống: suy từ thông số trong tên (dòng đồ họa, tần số quét)
    m = re.search(r"proart|ultrasharp|\bu\d{4}|\bsw\d{3}|\bpd\d{4}|đồ họa", ten, re.I)
    if m:
        return "Đồ họa", m.group(0)
    hz = re.search(r"(\d{2,3})\s*hz", ten, re.I)
    if hz:
        return ("Gaming" if int(hz.group(1)) >= 144 else "Phổ thông"), hz.group(0) + " (cột SẢN PHẨM trống)"
    return None


def _card_laptop(ten, sp=None):
    """Card đồ họa laptop: ưu tiên cột CARD (trống = card tích hợp); cột trống mà tên có RTX/MX thì lấy theo tên."""
    c, nguon = ((sp or {}).get("card") or "").upper().replace(" ", ""), "cột CARD"
    if not c:
        # chỉ nhận card khi có dung lượng VRAM đi trước ("2GB MX570A", "6GB RTX3050"): tránh nhầm mã SKU như "(MX050W)" của Asus
        m = re.search(r"\d{1,2}\s?gb\s?((?:rtx|gtx)\s?\d{4}\w*|mx\s?\d{3}\w*|rx\s?\d{4}\w*)", ten, re.I)
        if not m:
            return "Card tích hợp", "cột CARD trống"
        c, nguon = m.group(1).upper().replace(" ", ""), "tên có " + m.group(0)
    so = re.search(r"(\d{4})", c)
    if c.startswith(("MX", "RX")) or not so or re.fullmatch(r"\d{3}A?", c):  # MX570A ghi "570A"
        return "MX / Radeon", nguon
    the_he = int(so.group(1)) // 1000  # 3050 → thế hệ 3 → "RTX 30xx"
    return ("RTX %d0xx" % the_he if 2 <= the_he <= 9 else "MX / Radeon"), nguon


def _co_wifi(ten, _sp=None):
    if re.search(r"wi-?fi|wireless", ten, re.I):
        return "Có wifi", "wifi"
    for tk in re.split(r"[\s/(),]+", ten.lower()):  # mã máy kết thúc bằng w / dw: 108w, M211dw, T530DW
        if re.fullmatch(r"[a-z\-]*\d+[a-z]*w", tk):
            return "Có wifi", tk
    return None


# Nhóm hàng → các thuộc tính. Mỗi thuộc tính: mã chiều, tên hiển thị, hàm từ khóa, giá trị mặc định (None = không có).
NHOM = [
    {
        "khop": _r(r"^laptop$"), "ten": "Laptop",
        "tt": [("lt_card", "Card đồ họa", _card_laptop, None)],
    },
    {
        "khop": _r(r"^máy in"), "ten": "Máy in",
        "tt": [
            ("in_cn", "Công nghệ in", _theo_tu_khoa(
                ("Máy scan", r"^máy scan|scanner"),
                ("In nhiệt", r"\bnhiệt\b|thermal|máy in nhãn"),
                ("Laser", r"laser|\blbp\b|\blbp\s?\d"),
                ("In phun", r"\bphun\b|ink\s?jet|smart\s?tank|eco\s?tank|pixma|deskjet|ink advantage"),
            ), None),
            ("in_cnang", "Chức năng", _theo_tu_khoa(
                ("Máy scan", r"^máy scan|scanner"),
                ("Đơn năng", r"máy in nhãn|\bnhiệt\b"),
                ("Đa năng", r"đa\s?năng|đa chức năng|\bmfp\b|scan|copy|photo|\bdcp-|\bmfc-"),
                ("Đơn năng", r"đơn\s?năng|\bhl-|\blbp\b|\blbp\s?\d|\bnhiệt\b"),
            ), None),
            ("in_wifi", "Kết nối", _co_wifi, "Không wifi"),
        ],
    },
    {
        "khop": _r(r"^màn hình"), "ten": "Màn hình",
        "tt": [
            ("mh_dpg", "Độ phân giải", _theo_tu_khoa(
                # sau số inch có thể viết tắt: 27"F = Full HD, 27"Q = 2K, 27"U = 4K
                ("5K trở lên", r"\b[5-8]k\b|\bduhd\b|dual\s?uhd|5120"),
                ("4K", r"\b4k\b|\buhd\b|3840|(\"|''|”)\s?u(?=[/\s]|$)"),
                ("3K (siêu rộng)", r"\b3k\b|3440|\buwqhd\b"),
                ("2K", r"\b2k\b|\bw?qhd\b|2560|1440p|(\"|''|”)\s?q(?=[/\s]|$)"),
                ("Full HD", r"\bfhd\b|full\s?hd|1080|(\"|''|”)\s?f(?=[/\s]|$)"),
                ("HD", r"\bhd\b|1366|768p"),
            ), None),
            ("mh_tn", "Tấm nền", _theo_tu_khoa(
                ("OLED", r"oled"), ("IPS", r"\bips\b"), ("VA", r"\bva\b"), ("TN", r"\btn\b"),
            ), None),
            ("mh_hz", "Tần số quét", _tan_so, None),
            ("mh_md", "Mục đích", _muc_dich_man_hinh, None),
        ],
    },
    {
        "khop": _r(r"^software|phần mềm"), "ten": "Phần mềm",
        "tt": [
            ("sw_loai", "Sản phẩm", _theo_tu_khoa(
                ("Windows", r"\bwin(dows)?\b|\bwin\s?(home|pro|11|10)"),
                ("Diệt virus", r"kaspersky|norton|eset|bkav|mcafee|virus"),
                ("Office doanh nghiệp", r"business|doanh nghiệp"),
                ("Office 365 Family", r"family|gia đình"),
                ("Office 365 Personal", r"personal|cá nhân"),
                ("Office Home (mua đứt)", r"office home|home\s?20\d\d|home & student"),
            ), None),
            ("sw_ht", "Hình thức", _theo_tu_khoa(
                ("Thuê bao", r"\b365\b|\d+\s?năm|\d+\s?tháng|subscription"),
                ("Mua đứt", r"20\d\d|\bwin|vĩnh viễn|perpetual|dsp|oei"),
            ), None),
        ],
    },
    {
        "khop": _r(r"^máy tính nguyên bộ|^máy tính để bàn|^pc"), "ten": "Máy tính bộ",
        "tt": [
            ("pc_kieu", "Kiểu máy", _theo_tu_khoa(
                ("AIO (liền màn)", r"\baio\b|all.?in.?one|\d{2}(\.\d)?\"\s?f|\d{2}(\.\d)?\""),
                ("Mini PC", r"mini\s?pc|\bnuc\b"),
                # có bàn phím/chuột kèm theo hoặc card rời (không có cỡ màn hình) → máy bộ
                ("Máy bộ", r"máy tính nguyên bộ|\btower\b|\bcase\b|\bwl?kb\b|/mouse|\brtx\s?\d|\bgtx\s?\d|\brx\s?\d{3,4}"),
            ), None),
            ("pc_cpu", "CPU", _theo_tu_khoa(
                ("Core Ultra", r"\bultra\s?\d"),
                ("Core i9 · Ryzen 9", r"\bi9\b|\bi9[\s-]|core\s?9\b|\br9\b|ryzen\s?9"),
                ("Core i7 · Ryzen 7", r"\bi7\b|\bi7[\s-]|core\s?7\b|\br7\b|ryzen\s?7"),
                ("Core i5 · Ryzen 5", r"\bi5\b|\bi5[\s-]|core\s?5\b|\br5\b|ryzen\s?5"),
                ("Core i3 · Ryzen 3", r"\bi3\b|\bi3[\s-]|core\s?3\b|\br3\b|ryzen\s?3"),
                ("Intel N / Celeron", r"\bn\d{2,3}\b|celeron|pentium"),
            ), None),
            ("pc_card", "Card đồ họa", _theo_tu_khoa(("Card rời", r"\b[rg]tx(\s?\d|\b)|\brx\s?\d{3,4}\b|\barc\s?a\d")), "Card tích hợp"),
        ],
    },
    {
        "khop": _r(r"^hộp mực|mực in|giấy in"), "ten": "Mực & giấy",
        "tt": [
            ("muc_loai", "Loại", _theo_tu_khoa(
                ("Giấy in", r"giấy|paper"),
                ("Mực laser", r"laser|toner|canon\s3\d\d\b|\btnb?-?\s?[a-z]?\d|neverstop|drum|trống"),
                ("Mực in phun", r"\bphun\b|ink|bottle|\bgi-\d|\bbt\d|\bbtd\d|\bgt\d|\b(cl|pg)-?\s?\d"),
            ), None),
        ],
    },
]


# thuộc tính có thứ bậc: dashboard hiện theo thứ tự này thay vì theo doanh thu
THU_TU = {
    "mh_dpg": ["HD", "Full HD", "2K", "3K (siêu rộng)", "4K", "5K trở lên"],
    "mh_hz": ["≤100Hz", "120–144Hz", "165Hz+"],
    "lt_card": ["Card tích hợp", "MX / Radeon", "RTX 20xx", "RTX 30xx", "RTX 40xx", "RTX 50xx", "RTX 60xx"],
    "pc_cpu": ["Intel N / Celeron", "Core i3 · Ryzen 3", "Core i5 · Ryzen 5", "Core i7 · Ryzen 7", "Core i9 · Ryzen 9", "Core Ultra"],
}


def nhom_cua(ten_nhom):
    for n in NHOM:
        if n["khop"].search(ten_nhom or ""):
            return n
    return None


def ds_chieu():
    """[(mã chiều, tên thuộc tính, tên nhóm cấu hình)] cho mọi thuộc tính."""
    return [(ma, ten, n["ten"]) for n in NHOM for ma, ten, _f, _md in n["tt"]]


# ---------------------------------------------------------------- bảng tra cứu / quy tắc riêng

def doc_bang(duong_dan):
    """→ [(chuỗi thường, thuộc tính, giá trị, nguồn)] sắp chuỗi dài trước."""
    kq = []
    if duong_dan and os.path.exists(duong_dan):
        with open(duong_dan, newline="", encoding="utf-8-sig") as f:
            for d in csv.DictReader(f):
                c, tt, gt = (d.get("chuoi_trong_ten") or "").strip(), (d.get("thuoc_tinh") or "").strip(), (d.get("gia_tri") or "").strip()
                if c and tt and gt:
                    kq.append((c.casefold(), tt.casefold(), gt, (d.get("nguon") or "").strip()))
    kq.sort(key=lambda x: -len(x[0]))
    return kq


def tra_bang(bang, ten, ten_tt):
    t, k = ten.casefold(), ten_tt.casefold()
    for c, tt, gt, nguon in bang:
        if tt == k and c in t:
            return gt, c, nguon
    return None


# ---------------------------------------------------------------- suy luận theo sản phẩm tương tự

def dac_trung(ten, hang):
    """Đặc trưng để so sánh: hãng, từng từ, tiền tố chữ của mã máy (DCP-T530DW → dcp-t, l2520d → l), cặp từ liền nhau."""
    # Chỉ dùng MÃ MÁY và DÒNG SẢN PHẨM; bỏ thông số chung (1ms, HDMI, 8GB…) và riêng tên hãng (một hãng bán nhiều loại)
    t = ten.lower()
    h = (hang or "").lower()
    tu = [x for x in re.split(r"[\s/(),_]+", t) if x]
    thong_so = re.compile(r'"|^\d+(\.\d+)?(gb|tb|hz|ms|cd2?|va|mm|ml|gsm|w)?$|^(hdmi|dp|vga|usb|wifi|đen|trắng|xanh|đỏ)$')
    kq = set()
    for i, x in enumerate(tu):
        if thong_so.search(x):
            continue
        if re.search(r"[a-z]", x) and re.search(r"\d", x):  # mã máy: dcp-t530dw, lbp6030w, vg27q
            kq.add("w:" + x)
            m = re.match(r"^([a-z]+(?:-[a-z]+)?)-?\d", x)
            if m:
                kq.add("p:" + m.group(1))
                kq.add("hp:" + h + ":" + m.group(1))
        if x == h and i + 1 < len(tu) and not thong_so.search(tu[i + 1]):  # dòng sản phẩm ngay sau tên hãng
            kq.add("b:" + h + " " + re.sub(r"\d.*$", "", tu[i + 1]))
    return kq


class HocTuongTu:
    """Bỏ phiếu theo đặc trưng: đặc trưng chỉ thuộc 1 giá trị (ở ≥2 sản phẩm) nặng ký hơn đặc trưng chung chung."""

    def __init__(self):
        self.dem = defaultdict(Counter)  # đặc trưng -> giá trị -> số sản phẩm
        self.so = 0

    def them(self, dt, gt):
        self.so += 1
        for f in dt:
            self.dem[f][gt] += 1

    def doan(self, dt, bo_qua=None):
        diem, ly_do = Counter(), {}
        for f in dt:
            c = self.dem.get(f)
            if not c:
                continue
            if bo_qua is not None:  # kiểm tra chéo: trừ chính sản phẩm đang bị che
                c = c.copy(); c[bo_qua] -= 1
                c = +c
                if not c:
                    continue
            tong = sum(c.values())
            gt, n = c.most_common(1)[0]
            do_tinh = n / tong
            if tong < 2 or do_tinh < 0.8:
                continue
            w = do_tinh * min(tong, 6) * (2 if f.startswith(("hp:", "b:")) else 1)
            diem[gt] += w
            if gt not in ly_do or w > ly_do[gt][1]:
                ly_do[gt] = (f.split(":", 1)[1] if not f.startswith("hp:") else f.split(":", 2)[2], w)
        if not diem:
            return None
        (gt, d1), = diem.most_common(1)
        d2 = sum(diem.values()) - d1
        if d1 < 3 or d1 < 3 * d2:  # cần đủ bằng chứng và áp đảo
            return None
        return gt, ly_do[gt][0]


# ---------------------------------------------------------------- phân loại toàn bộ

def phan_loai(san_pham, thu_muc):
    """
    san_pham: {mã: {"ten", "hang", "nhom", "loai" (cột SẢN PHẨM), "dt" (doanh thu, để tính tỷ trọng)}}
    thu_muc: thư mục chứa quy-tac-rieng.csv / tra-cuu.csv; báo cáo ghi vào đây (None = không đọc/ghi).
    → (kq: {mã: {mã chiều: giá trị}}, tom_tat: {mã chiều: {cách: tỷ trọng doanh thu}}, so_lieu: dict cho báo cáo)
    """
    rieng = doc_bang(os.path.join(thu_muc, "quy-tac-rieng.csv")) if thu_muc else []
    tra = doc_bang(os.path.join(thu_muc, "tra-cuu.csv")) if thu_muc else []
    kq, cach, bang_chung, mau_thuan = defaultdict(dict), defaultdict(dict), defaultdict(dict), []
    hoc = defaultdict(lambda: defaultdict(HocTuongTu))  # nhóm -> chiều -> mô hình
    tu_khoa_kq = defaultdict(dict)
    can_doan = []

    for ma, sp in san_pham.items():
        n = nhom_cua(sp["nhom"])
        if not n:
            continue
        ten = sp["ten"] or ""
        for ck, ten_tt, ham, mac_dinh in n["tt"]:
            tk = ham(ten, sp)
            if tk:
                tu_khoa_kq[ma][ck] = tk[0]
            chon = None
            r = tra_bang(rieng, ten, ten_tt)
            if r:
                chon = (r[0], "quy tắc riêng", '"' + r[1] + '"')
            else:
                r = tra_bang(tra, ten, ten_tt)
                if r:
                    chon = (r[0], "tra cứu", '"' + r[1] + '"' + (" · " + r[2] if r[2] else ""))
            if chon and tk and tk[0] != chon[0]:
                mau_thuan.append([ma, sp["nhom"], ten, ten_tt, chon[1] + ": " + chon[0], 'tên có "' + tk[1] + '" → ' + tk[0]])
            if not chon and tk:
                chon = (tk[0], "từ khóa", '"' + tk[1] + '"')
            if not chon and mac_dinh:
                chon = (mac_dinh, "mặc định", "tên không ghi")
            if chon:
                kq[ma][ck], cach[ma][ck], bang_chung[ma][ck] = chon
                if chon[1] in CHAC and chon[1] != "mặc định":
                    hoc[n["ten"]][ck].them(dac_trung(ten, sp["hang"]), chon[0])
            else:
                can_doan.append((ma, n, ck, ten_tt))

    # kiểm tra chéo lớp suy luận TRƯỚC khi dùng: che từng kết quả từ khóa rồi cho máy đoán lại
    kiem_tra = defaultdict(lambda: [0, 0, 0])  # chiều -> [số thử, đoán đúng, đoán sai]
    for ma, m in tu_khoa_kq.items():
        sp = san_pham[ma]
        n = nhom_cua(sp["nhom"])
        for ck, gt in m.items():
            if cach[ma].get(ck) != "từ khóa":
                continue
            d = hoc[n["ten"]][ck].doan(dac_trung(sp["ten"] or "", sp["hang"]), bo_qua=gt)
            if d:
                a = kiem_tra[ck]; a[0] += 1; a[1 if d[0] == gt else 2] += 1

    # lớp suy luận: chỉ dùng cho thuộc tính đã chứng minh đoán đúng ≥ 90% (ít nhất 2 lần thử); còn lại để "Chưa phân loại" → tra cứu
    cho_doan = {ck for ck, (n_thu, dung, _s) in kiem_tra.items() if n_thu >= 2 and dung / n_thu >= 0.9}
    for ma, n, ck, ten_tt in can_doan:
        sp = san_pham[ma]
        d = hoc[n["ten"]][ck].doan(dac_trung(sp["ten"] or "", sp["hang"])) if ck in cho_doan else None
        if d:
            kq[ma][ck], cach[ma][ck], bang_chung[ma][ck] = d[0], "suy luận", 'giống sản phẩm có "' + d[1] + '"'
        else:
            kq[ma][ck], cach[ma][ck], bang_chung[ma][ck] = CHUA, "chưa rõ", "" if ck in cho_doan else "thuộc tính này máy đoán chưa đủ chính xác"

    # vô lý giữa các thuộc tính
    vo_ly = []
    for ma, m in kq.items():
        sp = san_pham[ma]
        if m.get("in_cn") == "In nhiệt" and m.get("in_cnang") == "Đa năng":
            vo_ly.append([ma, sp["nhom"], sp["ten"], "Máy in nhiệt nhưng xếp Đa năng"])
        if m.get("mh_md") == "Gaming" and m.get("mh_hz") == "≤100Hz":
            vo_ly.append([ma, sp["nhom"], sp["ten"], "Màn hình Gaming nhưng tần số ≤100Hz"])
        if m.get("pc_kieu") == "Mini PC" and m.get("pc_card") == "Card rời":
            vo_ly.append([ma, sp["nhom"], sp["ten"], "Mini PC nhưng có card rời"])
        if m.get("sw_loai") == "Windows" and m.get("sw_ht") == "Thuê bao":
            vo_ly.append([ma, sp["nhom"], sp["ten"], "Windows nhưng xếp thuê bao"])

    # tỷ trọng doanh thu theo cách phân loại
    tom_tat = defaultdict(Counter)
    for ma, m in cach.items():
        for ck, c in m.items():
            loai = "chac" if c in CHAC else "doan" if c == "suy luận" else "chua"
            tom_tat[ck][loai] += max(0, san_pham[ma].get("dt") or 0)
    tom_tat = {ck: {k: round(v / sum(c.values()), 4) for k, v in c.items()} for ck, c in tom_tat.items() if sum(c.values()) > 0}

    so_lieu = {"mau_thuan": mau_thuan, "vo_ly": vo_ly, "kiem_tra": dict(kiem_tra), "cho_doan": cho_doan, "cach": cach, "bang_chung": bang_chung}
    if thu_muc:
        ghi_bao_cao(thu_muc, san_pham, kq, so_lieu)
    return dict(kq), tom_tat, so_lieu


def ghi_bao_cao(thu_muc, san_pham, kq, so_lieu):
    os.makedirs(thu_muc, exist_ok=True)
    ten_tt = {ck: ten for ck, ten, _ in ds_chieu()}
    with open(os.path.join(thu_muc, "kiem-tra-phan-loai.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["can_xem", "ma_sp", "nhom", "ten_san_pham", "thuoc_tinh", "gia_tri", "cach_phan_loai", "can_cu", "doanh_thu"])
        dong = []
        for ma, m in kq.items():
            sp = san_pham[ma]
            for ck, gt in m.items():
                c = so_lieu["cach"][ma][ck]
                can = "CẦN XEM" if c in ("suy luận", "chưa rõ") else ""
                dong.append([can, ma, sp["nhom"], sp["ten"], ten_tt.get(ck, ck), gt, c, so_lieu["bang_chung"][ma][ck], round(sp.get("dt") or 0)])
        dong.sort(key=lambda x: (x[0] == "", x[2], -x[8]))
        w.writerows(dong)
    with open(os.path.join(thu_muc, "doi-chieu-phan-loai.txt"), "w", encoding="utf-8") as f:
        f.write("ĐỐI CHIẾU PHÂN LOẠI SẢN PHẨM\n\n1) Kiểm tra lớp suy luận (che kết quả từ khóa rồi cho máy đoán lại):\n")
        for ck, (n, dung, sai) in sorted(so_lieu["kiem_tra"].items()):
            f.write(f"   - {ten_tt.get(ck, ck)}: thử {n}, đúng {dung}, sai {sai}" + (f" → chính xác {dung / n:.0%}" if n else "") +
                    (" · ĐƯỢC dùng để đoán\n" if ck in so_lieu["cho_doan"] else " · KHÔNG dùng để đoán (chưa đủ chính xác)\n"))
        f.write(f"\n2) Mâu thuẫn giữa bảng tra cứu / quy tắc riêng và từ khóa trong tên: {len(so_lieu['mau_thuan'])}\n")
        for x in so_lieu["mau_thuan"]:
            f.write("   - " + " | ".join(map(str, x[1:])) + "\n")
        f.write(f"\n3) Thuộc tính vô lý với nhau: {len(so_lieu['vo_ly'])}\n")
        for x in so_lieu["vo_ly"]:
            f.write("   - " + " | ".join(map(str, x[1:])) + "\n")
        f.write("\nChi tiết từng sản phẩm: kiem-tra-phan-loai.csv (dòng 'CẦN XEM' là suy luận hoặc chưa rõ).\n"
                "Sửa sai: thêm dòng vào quy-tac-rieng.csv (chuoi_trong_ten,thuoc_tinh,gia_tri,nguon,ghi_chu).\n")
