"""
ĐỐI CHIẾU ĐỘC LẬP hằng tuần: đọc thẳng file Excel gốc bằng code RIÊNG (không dùng chung với dashboard),
tự cộng lại các con số rồi so với số liệu dashboard tính ra, từng chỉ số một.

So 3 kỳ (giống dashboard): từ đầu năm, 30 ngày, 7 ngày — mỗi kỳ so với cùng kỳ năm trước.
Chỉ số: doanh thu, số lượng, trả góp, online; theo nhóm hàng, khu vực, khoảng giá;
laptop theo chip, Laptop AI, gaming, phân khúc, card đồ họa. Kèm kiểm tra cộng chéo (tổng nhóm = tổng khu vực = tổng).

Kết quả ghi ra <thuMucKetQua>/doi-chieu/ (ngoài repo):
  bao-cao-<ngày>.txt        báo cáo đọc được, từng dòng ĐẠT / LỆCH
  ket-qua-moi-nhat.json     tóm tắt — dashboard đọc file này để hiện dấu "Đã đối chiếu"

Cách dùng:
  python -I scripts/doi_chieu.py                 chỉ đối chiếu
  python -I scripts/doi_chieu.py --cap-nhat      đối chiếu xong thì cập nhật dashboard (tác vụ tối Chủ nhật dùng cách này)

Có thuMucTSKB (dashboard ghép từ file tháng): --cap-nhat cập nhật dashboard + ghi lại file năm và CHỜ ghi xong rồi
mới so; đang có lần ghi file năm chạy nền thì chờ nó xong. Nhờ vậy file năm và dashboard luôn cùng một nguồn.
"""

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
from collections import defaultdict

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, "scripts"))

# Ngưỡng coi là khớp. Dashboard làm tròn tiền theo nghìn đồng, nên cho phép lệch rất nhỏ.
LECH_TIEN_TOI_DA = 0.0005      # 0,05% của giá trị
LECH_TIEN_TUYET_DOI = 5e6      # hoặc dưới 5 triệu đồng
LECH_TY_TRONG = 0.05           # 0,05 điểm %
LECH_TY_TRONG_CARD = 0.15      # card đồ họa: dashboard lấy card theo tên khi cột CARD trống → cho phép lệch nhỏ hơn 0,15 điểm


def in_ra(*a):
    if sys.stdout:
        print(*a, flush=True)


# ================================================================ 1. ĐỌC ĐỘC LẬP TỪ EXCEL GỐC (code riêng)

def _so(v):
    if v is None or v == "":
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(" ", "")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".") if s.count(",") == 1 and len(s.split(",")[1]) != 3 else s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def _ngay(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, (int, float)):
        return dt.date(1899, 12, 30) + dt.timedelta(days=int(v))
    s = str(v or "").strip()[:10]
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def _chu(v):
    s = " ".join(str(v).split()) if v is not None else ""
    return s or "Chưa phân loại"


def _card(v):
    """Phân bậc card theo cột CARD (cách riêng, không dùng code dashboard)."""
    c = str(v or "").strip().upper().replace(" ", "")
    if not c:
        return "Card tích hợp"
    so = "".join(ch for ch in c if ch.isdigit())
    if c.startswith(("MX", "RX")) or len(so) != 4:
        return "MX / Radeon"
    return "RTX %s0xx" % so[0]


KHOANG = [(2e6, "Dưới 2 tr"), (5e6, "2–5 tr"), (10e6, "5–10 tr"), (15e6, "10–15 tr"), (20e6, "15–20 tr"),
          (25e6, "20–25 tr"), (30e6, "25–30 tr"), (35e6, "30–35 tr"), (float("inf"), "Trên 35 tr")]


def doc_goc(thu_muc, cac_khoang):
    """Đọc mọi file Excel/CSV trong thư mục; chỉ cộng dòng nằm trong các khoảng ngày cần so."""
    import csv
    import openpyxl
    tu, den = min(k[0] for k in cac_khoang), max(k[1] for k in cac_khoang)
    A = defaultdict(lambda: [0.0, 0.0])
    cot = ["Ngày xuất", "Nhóm hàng", "Ngành hàng", "Khu vực trên BCNB", "Hình thức xuất", "Online offline.Online/Offline", "CHIP",
           "CHI TIẾT.AI", "SẢN PHẨM", "CHI TIẾT.PHÂN KHÚC", "CARD", "DOANH THU CUỐI", "Số lượng", "Giá bán", "VAT"]
    for f in sorted(os.listdir(thu_muc)):
        if f.startswith("~$") or not f.lower().endswith((".xlsx", ".xlsm", ".csv")):
            continue
        p = os.path.join(thu_muc, f)
        in_ra(f"   đọc {f} …")
        if f.lower().endswith(".csv"):
            fh = open(p, newline="", encoding="utf-8-sig"); it = csv.reader(fh); wb = None
        else:
            wb = openpyxl.load_workbook(p, read_only=True, data_only=True); it = wb.worksheets[0].iter_rows(values_only=True); fh = None
        h = [" ".join(str(x).split()) if x is not None else "" for x in next(it)]
        c = {k: (h.index(k) if k in h else None) for k in cot}
        g = lambda r, k: r[c[k]] if c[k] is not None and c[k] < len(r) else None
        for r in it:
            if not r:
                continue
            d = _ngay(g(r, "Ngày xuất"))
            if d is None or d < tu or d > den:
                continue
            nhom = " ".join(str(g(r, "Nhóm hàng") or "").split())
            if not nhom:  # dashboard không tính dòng không có nhóm hàng
                continue
            ht = str(g(r, "Hình thức xuất") or "").lower()
            kenh = str(g(r, "Online offline.Online/Offline") or "").strip().lower()
            online = kenh == "online" or (not kenh and "online" in ht)
            lap = str(g(r, "Ngành hàng") or "").strip().lower() == "laptop"
            sl, doanh = _so(g(r, "Số lượng")), _so(g(r, "DOANH THU CUỐI"))
            gia = (_so(g(r, "Giá bán")) or (abs(doanh / sl) if sl else 0)) * (1 + _so(g(r, "VAT")) / 100)
            kg = next(t for n, t in KHOANG if abs(gia) < n)
            vung = "Vùng Online" if online else _chu(g(r, "Khu vực trên BCNB"))  # đơn online tách riêng khỏi vùng của siêu thị
            khoa = (d, nhom, vung, "trả góp" in ht, online, kg, lap,
                    _chu(g(r, "CHIP")) if lap else "", _chu(g(r, "CHI TIẾT.AI")) if lap else "", _chu(g(r, "SẢN PHẨM")) if lap else "",
                    _chu(g(r, "CHI TIẾT.PHÂN KHÚC")) if lap else "", _card(g(r, "CARD")) if lap else "")
            a = A[khoa]; a[0] += doanh; a[1] += sl
        if wb:
            wb.close()
        if fh:
            fh.close()
    return A


def tong_goc(A, khoang):
    """→ {chỉ số: {mục: doanh thu}} cho một khoảng ngày."""
    tu, den = khoang
    o = defaultdict(lambda: defaultdict(float))
    for k, (doanh, sl) in A.items():
        if not (tu <= k[0] <= den):
            continue
        o["tong"]["Doanh thu"] += doanh; o["tong"]["Số lượng"] += sl
        if k[3]:
            o["tong"]["Trả góp"] += doanh
        if k[4]:
            o["tong"]["Online"] += doanh
        o["Nhóm hàng"][k[1]] += doanh; o["Khu vực"][k[2]] += doanh; o["Khoảng giá"][k[5]] += doanh
        if k[6]:
            o["Chip"][k[7]] += doanh; o["Laptop AI"][k[8]] += doanh; o["Gaming"][k[9]] += doanh
            o["Phân khúc"][k[10]] += doanh; o["Card đồ họa"][k[11]] += doanh
    return o


# ================================================================ 2. SỐ CỦA DASHBOARD (qua đúng quy trình dashboard)

CHIEU_DASH = {"kv": "Khu vực", "kg": "Khoảng giá", "chip": "Chip", "ai": "Laptop AI", "pk": "Gaming", "pkct": "Phân khúc", "lt_card": "Card đồ họa"}


def so_dashboard(ch):
    import xu_ly_tinh_toan as x
    from xu_ly_doc_nguon import doc_du_lieu
    ds = doc_du_lieu(ch["thuMucDuLieu"], ch.get("thuMucTSKB"), os.path.join(ch["thuMucKetQua"], "_bo-nho-tam"))
    G = x.gop(ds)
    x.them_chieu_phan_loai(G, None)
    ds_gb = {v: k for k, v in G["gb"].items()}
    return G, ds_gb, x


def tong_dash(G, ds_gb, khoang):
    tu, den = khoang[0].isoformat(), khoang[1].isoformat()
    o = defaultdict(lambda: defaultdict(float))
    for d, m in G["goc"].items():
        if not (tu <= d <= den):
            continue
        for g, v in m.items():
            o["tong"]["Doanh thu"] += v[0]; o["tong"]["Số lượng"] += v[1]; o["tong"]["Trả góp"] += v[2]; o["tong"]["Online"] += v[3]
            o["Nhóm hàng"][G["nhom"].ten[ds_gb[g][0]]] += v[0]
    for k, ten in CHIEU_DASH.items():
        names = G["gia_tri"][k].ten
        for d, m in G["chieu"][k].items():
            if tu <= d <= den:
                for (g, v), a in m.items():
                    o[ten][names[v]] += a[0]
    return o


# ================================================================ 3. SO SÁNH

def so_sanh(ten_ky, goc, dash, goc_ck, dash_ck):
    dong, lech = [], []

    def ghi(chi_so, ok, chi_tiet):
        dong.append(("ĐẠT " if ok else "LỆCH") + "  " + ten_ky + " · " + chi_so + " · " + chi_tiet)
        if not ok:
            lech.append(ten_ky + " · " + chi_so + " · " + chi_tiet)

    def khop_tien(a, b):
        return abs(a - b) <= max(LECH_TIEN_TUYET_DOI, LECH_TIEN_TOI_DA * max(abs(a), abs(b)))

    ty = lambda v: f"{v / 1e9:,.2f} tỷ".replace(",", "X").replace(".", ",").replace("X", ".")
    for k in ("Doanh thu", "Số lượng", "Trả góp", "Online"):
        a, b = goc["tong"][k], dash["tong"][k]
        ok = abs(a - b) <= 0.5 if k == "Số lượng" else khop_tien(a, b)
        ghi(k, ok, (f"gốc {a:,.0f} / dashboard {b:,.0f}" if k == "Số lượng" else f"gốc {ty(a)} / dashboard {ty(b)}"))
    # tăng trưởng so với cùng kỳ (cùng một phép tính hai phía)
    for k in ("Doanh thu", "Số lượng"):
        if goc_ck["tong"][k] and dash_ck["tong"][k]:
            ga, gb = goc["tong"][k] / goc_ck["tong"][k] - 1, dash["tong"][k] / dash_ck["tong"][k] - 1
            ghi("Tăng trưởng " + k.lower(), abs(ga - gb) < 0.0005, f"gốc {ga:+.2%} / dashboard {gb:+.2%}")
    def cf(d):  # dashboard gộp tên chỉ khác hoa/thường → so theo tên không phân biệt hoa/thường
        o = defaultdict(float)
        for k, v in d.items():
            o[k.casefold()] += v
        return o

    for nhom in ("Nhóm hàng", "Khu vực", "Khoảng giá", "Chip", "Laptop AI", "Gaming", "Phân khúc", "Card đồ họa"):
        A, B, Ac, Bc = cf(goc[nhom]), cf(dash[nhom]), cf(goc_ck[nhom]), cf(dash_ck[nhom])
        TA, TB, TAc, TBc = sum(A.values()), sum(B.values()), sum(Ac.values()), sum(Bc.values())
        nguong = LECH_TY_TRONG_CARD if nhom == "Card đồ họa" else LECH_TY_TRONG
        cac_muc = sorted(set(A) | set(B), key=lambda m: -max(A.get(m, 0), B.get(m, 0)))
        for m in cac_muc:
            a, b = A.get(m, 0), B.get(m, 0)
            if not a and not b:
                continue
            ta, tb = (a / TA * 100 if TA else 0), (b / TB * 100 if TB else 0)
            # dịch chuyển tỷ trọng so với cùng kỳ (đúng con số dashboard hiện "▲/▼ đ")
            da = ta - (Ac.get(m, 0) / TAc * 100 if TAc else 0)
            db = tb - (Bc.get(m, 0) / TBc * 100 if TBc else 0)
            ok = (khop_tien(a, b) or nhom == "Card đồ họa") and abs(ta - tb) <= nguong and abs(da - db) <= nguong
            ghi(nhom + ": " + m, ok, f"gốc {ty(a)} ({ta:.2f}%, {da:+.2f}đ) / dashboard {ty(b)} ({tb:.2f}%, {db:+.2f}đ)")
    # cộng chéo trong dashboard
    for nhom in ("Nhóm hàng", "Khu vực", "Khoảng giá"):
        s = sum(dash[nhom].values())
        ghi("Cộng chéo: tổng " + nhom.lower() + " = tổng doanh thu", khop_tien(s, dash["tong"]["Doanh thu"]), f"{ty(s)} / {ty(dash['tong']['Doanh thu'])}")
    return dong, lech


# ================================================================ chạy

def main():
    sys.stdout and sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cau-hinh", default=os.path.join(GOC, "cau-hinh.json"))
    ap.add_argument("--cap-nhat", action="store_true", help="đối chiếu xong thì cập nhật dashboard (để hiện dấu đã đối chiếu)")
    a = ap.parse_args()
    ch = json.load(open(a.cau_hinh, encoding="utf-8"))
    thu_muc = os.path.join(ch["thuMucKetQua"], "doi-chieu")
    os.makedirs(thu_muc, exist_ok=True)
    bat_dau = time.time()
    import ghep_du_lieu as gd
    bo_nho_tam = os.path.join(ch["thuMucKetQua"], "_bo-nho-tam")
    py = sys.executable.replace("pythonw.exe", "python.exe")
    cap_nhat = [py, "-I", os.path.join(GOC, "scripts", "xu_ly_du_lieu.py"), "--cau-hinh", a.cau_hinh]
    chay_an = dict(cwd=GOC, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    # Dashboard ghép từ file tháng, còn bước 2 đọc file năm: ghi lại file năm cho xong rồi mới so (hai bên cùng nguồn)
    if a.cap_nhat and ch.get("thuMucTSKB"):
        in_ra("0) Cập nhật dashboard và ghi lại file năm (chờ ghi xong) …")
        subprocess.run(cap_nhat + ["--ghi-file-nam", "cho"], **chay_an)
    if gd.dang_ghi_file_nam(bo_nho_tam):
        in_ra("   Đang ghi file năm (chạy nền): chờ xong rồi mới đối chiếu …")
        gd.cho_ghi_file_nam_xong(bo_nho_tam)
    lan_ghi = gd.ket_qua_ghi_file_nam(bo_nho_tam) if ch.get("thuMucTSKB") else None
    if lan_ghi and not lan_ghi.get("thanhCong"):
        in_ra(f"   ⚠ Lần ghi file năm gần nhất KHÔNG thành công ({lan_ghi.get('loi')}): file năm có thể cũ hơn dashboard")

    in_ra("1) Số liệu dashboard (qua đúng quy trình dashboard) …")
    G, ds_gb, x = so_dashboard(ch)
    cuoi = dt.date.fromisoformat(max(G["ngay"]))
    ky = {
        "Từ đầu năm": (dt.date(cuoi.year, 1, 1), cuoi),
        "30 ngày": (cuoi - dt.timedelta(days=29), cuoi),
        "7 ngày": (cuoi - dt.timedelta(days=6), cuoi),
        # kỳ liền kề trước đó (cột "30 ngày trước đó" / "7 ngày trước đó" trong bảng chi tiết)
        "30 ngày trước đó": (cuoi - dt.timedelta(days=59), cuoi - dt.timedelta(days=30)),
        "7 ngày trước đó": (cuoi - dt.timedelta(days=13), cuoi - dt.timedelta(days=7)),
    }
    ck = {t: (x.lui_mot_nam(k[0]), x.lui_mot_nam(k[1])) for t, k in ky.items()}
    in_ra(f"2) Đọc độc lập file gốc (dữ liệu đến {cuoi:%d/%m/%Y}) …")
    A = doc_goc(ch["thuMucDuLieu"], list(ky.values()) + list(ck.values()))

    in_ra("3) So sánh từng chỉ số …")
    tat_ca, lech = [], []
    for t in ky:
        d, l = so_sanh(t, tong_goc(A, ky[t]), tong_dash(G, ds_gb, ky[t]), tong_goc(A, ck[t]), tong_dash(G, ds_gb, ck[t]))
        tat_ca += d; lech += l
    bay_gio = dt.datetime.now().replace(microsecond=0)
    kq = {"luc": bay_gio.isoformat(), "duLieuDen": cuoi.isoformat(), "soChiSo": len(tat_ca), "soLech": len(lech),
          "dat": not lech, "lech": lech[:30], "giay": round(time.time() - bat_dau)}
    ten_bc = os.path.join(thu_muc, f"bao-cao-{bay_gio:%Y-%m-%d}.txt")
    with open(ten_bc, "w", encoding="utf-8") as f:
        f.write(f"ĐỐI CHIẾU ĐỘC LẬP — {bay_gio:%d/%m/%Y %H:%M} · dữ liệu đến {cuoi:%d/%m/%Y}\n")
        f.write(f"Kết quả: {'KHỚP 100%' if not lech else f'CÓ {len(lech)} CHỈ SỐ LỆCH'} ({len(tat_ca)} chỉ số)\n")
        f.write("Cách làm: đọc thẳng file gốc bằng code riêng, tự cộng lại, so với số dashboard tính ra (từng kỳ, so cùng kỳ năm trước).\n\n")
        if lech:
            f.write("=== CÁC CHỈ SỐ LỆCH ===\n" + "\n".join(lech) + "\n\n")
        f.write("=== TOÀN BỘ ===\n" + "\n".join(tat_ca) + "\n")
    with open(os.path.join(thu_muc, "ket-qua-moi-nhat.json"), "w", encoding="utf-8") as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    in_ra(f"   {'KHỚP 100%' if not lech else f'CÓ {len(lech)} CHỈ SỐ LỆCH'} trên {len(tat_ca)} chỉ số · báo cáo: {ten_bc}")

    if a.cap_nhat:
        in_ra("4) Cập nhật dashboard (gắn kết quả đối chiếu) …")
        subprocess.run(cap_nhat + ["--ghi-file-nam", "khong"], **chay_an)
    return 0 if not lech else 1


if __name__ == "__main__":
    import runpy
    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_canh_chung", "chi_victus.py"))["chan"]("Dashboard: doi_chieu.py")
    sys.exit(main())
