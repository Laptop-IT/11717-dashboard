"""
Chuyển dữ liệu bán hàng (Excel/CSV) thành số liệu tổng hợp cho dashboard.

Cách dùng:
  python scripts/xu_ly_du_lieu.py --cau-hinh cau-hinh.json
  python scripts/xu_ly_du_lieu.py --nguon du-lieu-mau --bo-nho-tam .bo-nho-tam-mau \
      --json-ra public/data/du-lieu-mau.json --html-ra demo/dashboard-mau.html --du-lieu-mau

Nguồn: có "thuMucTSKB" trong cấu hình thì ghép thẳng từ file tháng + bảng tra (ghep_du_lieu.py), đệm theo
từng file tháng; xong thì chạy nền ghi lại file năm có nguồn đổi vào thuMucDuLieu (--ghi-file-nam).
Không có thuMucTSKB (vd. dữ liệu mẫu): đọc mọi file .xlsx/.csv trong thư mục nguồn.

Nguyên tắc an toàn:
  - Chỉ ĐỌC file nguồn, không sửa / di chuyển (file năm chỉ do ghep_du_lieu.py ghi lại, có sao lưu lần đầu).
  - Không đưa tên khách hàng, IMEI, mã đơn vào kết quả: chỉ có số liệu cộng gộp.
"""

import argparse
import json
import os
import sys
import time

THU_MUC_GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # chạy kèm -I vẫn import được các module cùng thư mục
import ghep_du_lieu  # noqa: E402  ghép file tháng + bảng tra (thay Power Query)
import phan_loai  # noqa: E402  phân loại máy in / màn hình / phần mềm… theo tên sản phẩm
import ton_kho  # noqa: E402  tồn kho / hàng đặt cho "Hỏi số" (gộp nền khi có file mới)
from xu_ly_doc_nguon import doc_du_lieu, in_ra  # noqa: E402  đọc nguồn + bộ nhớ đệm
from xu_ly_tinh_toan import xay_dung_du_lieu  # noqa: E402  tổng hợp số liệu


# ---------------------------------------------------------------- sau khi cập nhật: ghi file năm, tồn kho (chạy nền)

def van_tay_nam(ds_tong_hop):
    """Dấu vân tay nguồn của từng file năm, tính từ khóa bộ nhớ đệm của các file tháng."""
    return ghep_du_lieu.van_tay_nam(ds_tong_hop[0]["khoa"]["bangTra"],
                                    [([th["khoa"]["ten"], th["khoa"]["kichThuoc"], th["khoa"]["suaLuc"]], th["namCoDong"])
                                     for th in ds_tong_hop])


def ghi_file_nam_sau(ds_tong_hop, tskb, thu_muc_du_lieu, thu_muc_tam, cach):
    """Sau khi cập nhật dashboard: ghi lại vào thuMucDuLieu các file năm có nguồn đổi so với lần ghi trước.
    cach "nen": chạy nền rồi thoát ngay (nút Cập nhật); "cho": chờ ghi xong (doi_chieu.py). Trả mã thoát (0 = ổn)."""
    import subprocess
    can = ghep_du_lieu.nam_can_ghi(van_tay_nam(ds_tong_hop), thu_muc_du_lieu, thu_muc_tam)
    if not can:
        in_ra("4) File năm đã khớp nguồn: không cần ghi lại")
        return 0
    lenh = [python_exe(), "-I", os.path.abspath(ghep_du_lieu.__file__), "--tskb", tskb, "--ra", thu_muc_du_lieu,
            "--bo-nho-tam", thu_muc_tam, "--ghi-file-nam", "--nam", *map(str, can)]
    ten = ", ".join(f"{n}.xlsx" for n in can)
    if cach == "cho":
        in_ra(f"4) Ghi lại {ten} vào {thu_muc_du_lieu} (~5 phút/năm) …")
        ma = subprocess.run(lenh, cwd=THU_MUC_GOC, env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode
        if ma:
            in_ra(f"   ⚠ Ghi file năm KHÔNG thành công (mã {ma})")
        return ma
    nhat_ky = os.path.join(thu_muc_tam, "ghi-file-nam.log")
    chay_nen(lenh, nhat_ky)
    in_ra(f"4) Đang ghi lại {ten} vào thư mục dữ liệu: chạy nền (~5 phút/năm), dashboard dùng được ngay. "
          f"Nhật ký: {nhat_ky}")
    return 0


def python_exe():
    exe = sys.executable
    if os.path.basename(exe).lower() == "pythonw.exe" and os.path.exists(os.path.join(os.path.dirname(exe), "python.exe")):
        exe = os.path.join(os.path.dirname(exe), "python.exe")
    return exe


def chay_nen(lenh, nhat_ky):
    """Chạy lenh nền, ghi ra nhat_ky, không chờ."""
    import subprocess
    co = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    with open(nhat_ky, "a", encoding="utf-8") as log:
        # stdout KHÔNG nối vào ống của may_chu.py (nếu nối, nút Cập nhật chờ tới khi việc nền xong mới báo xong)
        chung = dict(cwd=THU_MUC_GOC, env=dict(os.environ, PYTHONIOENCODING="utf-8"), stdin=subprocess.DEVNULL,
                     stdout=log, stderr=subprocess.STDOUT, close_fds=True)
        try:  # thoát khỏi job của Task Scheduler: tác vụ kết thúc không kéo theo việc nền
            subprocess.Popen(lenh, creationflags=co | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0), **chung)
        except OSError:
            subprocess.Popen(lenh, creationflags=co, **chung)


def cap_nhat_ton_kho(tskb, thu_muc_tam):
    """Tồn kho / PO cho "Hỏi số" (scripts/ton_kho.py): file nguồn mới hơn bản gộp thì đọc lại, chạy nền (~1,5 phút)."""
    kq = os.path.dirname(os.path.abspath(thu_muc_tam))
    try:
        if not ton_kho.can_doc_lai(tskb, kq):
            in_ra("5) Tồn kho / PO: không có file mới")
            return
        nhat_ky = os.path.join(kq, "ton-kho", "ton-kho.log")
        os.makedirs(os.path.dirname(nhat_ky), exist_ok=True)
        chay_nen([python_exe(), "-I", os.path.abspath(ton_kho.__file__), "--tskb", tskb, "--ket-qua", kq], nhat_ky)
        in_ra(f"5) Tồn kho / PO: có file mới, đang gộp nền (~1,5 phút). Nhật ký: {nhat_ky}")
    except OSError as e:  # lỗi phần tồn kho không làm hỏng lượt cập nhật dashboard
        in_ra(f"   ⚠ Tồn kho / PO: {e}")


# ---------------------------------------------------------------- ghi kết quả

def tao_html(du_lieu, file_mau):
    with open(file_mau, encoding="utf-8") as f:
        mau = f.read()
    cho_trong = '<script id="du-lieu" type="application/json">null</script>'
    if cho_trong not in mau:
        raise ValueError(f"Không tìm thấy chỗ chèn dữ liệu trong {file_mau}")
    js = json.dumps(du_lieu, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = mau.replace(cho_trong, f'<script id="du-lieu" type="application/json">{js}</script>')
    if not du_lieu["meta"]["duLieuMau"]:
        html = html.replace("<title>Ngành Hàng Laptop-IT – Báo cáo kinh doanh</title>", "<title>Ngành Hàng Laptop-IT – Báo cáo kinh doanh (nội bộ)</title>")
    return html


def ghi_html(du_lieu, file_mau, file_ra):
    ghi_an_toan(file_ra, tao_html(du_lieu, file_mau))


def ghi_an_toan(file_ra, noi_dung):
    os.makedirs(os.path.dirname(os.path.abspath(file_ra)), exist_ok=True)
    tam = file_ra + ".tam"
    with open(tam, "w", encoding="utf-8", newline="\n") as f:
        f.write(noi_dung)
    os.replace(tam, file_ra)


TRINH_DUYET = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]


def xuat_pdf(file_html, file_pdf):
    """Dùng Edge/Chrome có sẵn trên máy (chế độ chạy ngầm) để in file HTML ra PDF. Trả về True nếu thành công."""
    import pathlib
    import subprocess
    import tempfile

    exe = next((p for p in TRINH_DUYET if os.path.exists(p)), None)
    if not exe:
        in_ra("   (Bỏ qua PDF: không tìm thấy Microsoft Edge hoặc Google Chrome trên máy)")
        return False
    url = pathlib.Path(os.path.abspath(file_html)).as_uri() + "#ban-in"
    file_pdf = os.path.abspath(file_pdf)
    tam = file_pdf + ".tam.pdf"
    with tempfile.TemporaryDirectory() as ho_so:  # hồ sơ trình duyệt tạm, không đụng tới Edge đang mở
        lenh = [exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                f"--user-data-dir={ho_so}", "--window-size=1060,1500", "--virtual-time-budget=15000",
                "--no-pdf-header-footer", f"--print-to-pdf={tam}", url]
        try:
            subprocess.run(lenh, capture_output=True, timeout=180)
        except subprocess.TimeoutExpired:
            in_ra("   (Tạo PDF quá lâu, bỏ qua)")
            return False
    if not os.path.exists(tam) or os.path.getsize(tam) < 10_000:
        in_ra("   (Không tạo được PDF)")
        if os.path.exists(tam):
            os.remove(tam)
        return False
    try:
        os.replace(tam, file_pdf)
    except PermissionError:
        in_ra(f"   (Không ghi đè được {file_pdf}: hãy đóng file PDF đang mở rồi chạy lại)")
        os.remove(tam)
        return False
    return True


def ban_tren_may(file_html):
    """Bản KHÔNG khóa để xem trên máy này (link localhost). Không gửi file này cho ai."""
    # nằm trong _bo-nho-tam để thư mục chính chỉ còn các file gửi đi
    return os.path.join(os.path.dirname(os.path.abspath(file_html)), "_bo-nho-tam", "xem-tren-may.html")


def ghi_ban_co_khoa(du_lieu, a, nguoi_xem, mat_khau_pdf=None):
    """Có danh sách người xem: HTML gửi đi được khóa theo ID + mật khẩu từng người.
    PDF: có mat_khau_pdf thì một file chung khóa bằng mật khẩu đó, không thì mỗi người một file."""
    import glob
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # chạy bằng python -I
    import khoa_du_lieu as kd

    kd.kiem_tra_danh_sach(nguoi_xem)
    html = tao_html(du_lieu, a.mau_html)
    mo = ban_tren_may(a.html_ra)
    for cu in ("_xem-tren-may.html", "_xem-tren-may.pdf"):  # vị trí cũ (bản trước), bỏ đi cho khỏi gửi nhầm
        cu = os.path.join(os.path.dirname(os.path.abspath(a.html_ra)), cu)
        if os.path.exists(cu):
            os.remove(cu)
    ghi_an_toan(mo, html)
    ghi_an_toan(a.html_ra, kd.khoa_html(html, nguoi_xem))
    in_ra(f"   HTML có khóa (gửi đi): {a.html_ra}  – {len(nguoi_xem)} người xem")
    in_ra(f"   HTML xem trên máy:     {mo}  (KHÔNG gửi file này)")
    if not a.pdf_ra:
        return
    pdf_mo = os.path.splitext(mo)[0] + ".pdf"
    if not xuat_pdf(mo, pdf_mo):
        return
    thu_muc_pdf = os.path.join(os.path.dirname(os.path.abspath(a.pdf_ra)), "PDF từng người")
    goc = os.path.splitext(os.path.basename(a.pdf_ra))[0]
    if mat_khau_pdf:
        if len(str(mat_khau_pdf)) < 6:
            raise ValueError("cau-hinh.json: 'matKhauPdf' phải có ít nhất 6 ký tự")
        kd.khoa_pdf(pdf_mo, a.pdf_ra, str(mat_khau_pdf))
        # bỏ các PDF từng người của cách cũ để khỏi gửi nhầm
        for f in glob.glob(os.path.join(thu_muc_pdf, f"{goc} - *.pdf")):
            os.remove(f)
        if os.path.isdir(thu_muc_pdf) and not os.listdir(thu_muc_pdf):
            try:
                os.rmdir(thu_muc_pdf)
            except OSError:
                pass  # thư mục đang mở trong File Explorer: để lại thư mục rỗng cũng không sao
        in_ra(f"   PDF có khóa (gửi đi): {a.pdf_ra}  (một file chung, mật khẩu PDF chung)")
        return
    # bản PDF chung cùng tên file gửi đi (không khóa hoặc khóa chung cũ): xóa để khỏi gửi nhầm
    if os.path.exists(a.pdf_ra):
        os.remove(a.pdf_ra)
    os.makedirs(thu_muc_pdf, exist_ok=True)
    con_dung = set()
    for i, mk in nguoi_xem.items():
        f = os.path.join(thu_muc_pdf, f"{goc} - {kd.ten_file_an_toan(i)}.pdf")
        kd.khoa_pdf(pdf_mo, f, mk)
        con_dung.add(os.path.normcase(f))
    for f in glob.glob(os.path.join(thu_muc_pdf, f"{goc} - *.pdf")):
        if os.path.normcase(f) not in con_dung:
            os.remove(f)  # người đã bị xóa khỏi danh sách
    in_ra(f"   PDF có khóa: {thu_muc_pdf}  (mỗi người một file, mật khẩu = mật khẩu của người đó)")


def nam_trong_repo(duong_dan):
    p = os.path.normcase(os.path.abspath(duong_dan))
    goc = os.path.normcase(THU_MUC_GOC)
    return p == goc or p.startswith(goc + os.sep)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cau-hinh")
    ap.add_argument("--nguon")
    ap.add_argument("--bo-nho-tam")
    ap.add_argument("--json-ra")
    ap.add_argument("--html-ra")
    ap.add_argument("--mau-html", default=os.path.join(THU_MUC_GOC, "html", "dashboard.html"))
    ap.add_argument("--du-lieu-mau", action="store_true")
    ap.add_argument("--mo", action="store_true", help="mở file HTML sau khi tạo xong")
    ap.add_argument("--pdf-ra", help="đường dẫn file PDF (bản xem trên điện thoại)")
    ap.add_argument("--tskb", help="thư mục 'Cập nhật TSKB': ghép thẳng từ file tháng, không đọc file năm")
    ap.add_argument("--ghi-file-nam", choices=("nen", "cho", "khong"), default="nen",
                    help="sau khi cập nhật, ghi lại file năm có nguồn đổi: chạy nền (mặc định) / chờ xong / không ghi")
    a = ap.parse_args()
    muc_tieu = None
    cau_hinh_target = None
    nguoi_xem = None
    mat_khau_pdf = None
    chep_them = []

    if a.cau_hinh:
        with open(a.cau_hinh, encoding="utf-8") as f:
            ch = json.load(f)
        muc_tieu = ch.get("mucTieu")
        chep_them = ch.get("thuMucChepThem") or []
        if isinstance(chep_them, str):
            chep_them = [chep_them]
        cau_hinh_target = {k: ch.get(k) for k in ("targetTheoDong", "tangTruongTarget")}
        if cau_hinh_target["targetTheoDong"] and not a.du_lieu_mau and nam_trong_repo(cau_hinh_target["targetTheoDong"]):
            raise SystemExit("DỪNG: file target (targetTheoDong) nằm trong repo. Target thật phải để ngoài repo.")
        nguoi_xem = ch.get("nguoiXem") or None
        mat_khau_pdf = ch.get("matKhauPdf") or None
        a.nguon = a.nguon or ch.get("thuMucDuLieu")
        a.tskb = a.tskb or ch.get("thuMucTSKB")
        thu_muc_ra = ch.get("thuMucKetQua")
        if thu_muc_ra:
            a.bo_nho_tam = a.bo_nho_tam or os.path.join(thu_muc_ra, "_bo-nho-tam")
            if not a.html_ra:
                a.html_ra = os.path.join(thu_muc_ra, ch.get("tenFileHtml", "Nganh-Hang-Laptop-IT.html"))
            if ch.get("taoPdf", True):
                a.pdf_ra = a.pdf_ra or os.path.splitext(a.html_ra)[0] + ".pdf"
            if ch.get("ghiThemJson"):
                a.json_ra = a.json_ra or os.path.join(thu_muc_ra, "du-lieu-dashboard.json")
    if not (a.nguon or a.tskb) or not a.bo_nho_tam or not (a.json_ra or a.html_ra):
        ap.error("Thiếu đường dẫn. Dùng --cau-hinh cau-hinh.json hoặc --nguon (hoặc --tskb)/--bo-nho-tam/--html-ra")

    # Chặn ghi dữ liệu thật vào trong repo (trừ thư mục đã được .gitignore).
    if not a.du_lieu_mau:
        for p in (a.bo_nho_tam, a.json_ra, a.html_ra, a.pdf_ra):
            if p and nam_trong_repo(p):
                rel = os.path.relpath(os.path.abspath(p), THU_MUC_GOC).replace("\\", "/")
                if not rel.startswith(("dau-ra/", "du-lieu-that/", ".bo-nho-tam/")):
                    raise SystemExit(f"DỪNG: '{p}' nằm trong repo. Kết quả từ dữ liệu thật phải lưu ngoài repo.")

    # bảng tra cứu / quy tắc riêng / báo cáo đối chiếu phân loại: dữ liệu thật → cạnh thư mục bộ nhớ tạm (ngoài repo)
    thu_muc_pl = os.path.join(a.bo_nho_tam, "phan-loai") if a.du_lieu_mau else os.path.join(os.path.dirname(os.path.abspath(a.bo_nho_tam)), "phan-loai")
    if not a.du_lieu_mau and nam_trong_repo(thu_muc_pl) and not os.path.relpath(os.path.abspath(thu_muc_pl), THU_MUC_GOC).replace("\\", "/").startswith(("dau-ra/", "du-lieu-that/", ".bo-nho-tam/")):
        raise SystemExit(f"DỪNG: '{thu_muc_pl}' nằm trong repo. File phân loại từ dữ liệu thật phải lưu ngoài repo.")

    bat_dau = time.time()
    in_ra(f"1) Đọc dữ liệu từ: {a.tskb or a.nguon}")
    ds = doc_du_lieu(a.nguon, a.tskb, a.bo_nho_tam)
    in_ra("2) Tính toán số liệu tổng hợp …")
    du_lieu = xay_dung_du_lieu(ds, a.du_lieu_mau, [th["khoa"]["ten"] for th in ds], muc_tieu, thu_muc_pl, cau_hinh_target,
                               None if a.du_lieu_mau or not a.nguon else os.path.join(a.nguon, "Trong ngày"))
    m = du_lieu["meta"]
    if not a.du_lieu_mau:  # kết quả đối chiếu độc lập gần nhất (scripts/doi_chieu.py) → dấu "Đã đối chiếu" trên dashboard
        f_dc = os.path.join(os.path.dirname(os.path.abspath(a.bo_nho_tam)), "doi-chieu", "ket-qua-moi-nhat.json")
        try:
            with open(f_dc, encoding="utf-8") as fh:
                dc = json.load(fh)
            m["doiChieu"] = {k: dc.get(k) for k in ("luc", "duLieuDen", "soChiSo", "soLech", "dat")}
        except (OSError, ValueError):
            m["doiChieu"] = None
    for c in m.get("canhBao") or []:
        in_ra("   ⚠ " + c)
    if m.get("phanLoai"):
        in_ra("   Phân loại theo tên sản phẩm (tỷ trọng doanh thu chắc chắn / suy luận / chưa rõ):")
        ten_tt = {ck: ten for ck, ten, _n in phan_loai.ds_chieu()}
        for ck, v in m["phanLoai"].items():
            in_ra(f"     - {ten_tt.get(ck, ck)}: {v.get('chac', 0):.0%} / {v.get('doan', 0):.0%} / {v.get('chua', 0):.0%}")
        in_ra(f"   Báo cáo đối chiếu: {os.path.join(thu_muc_pl, 'doi-chieu-phan-loai.txt')}")
    in_ra(f"   Dữ liệu từ {m['ngayDau']} đến {m['ngayCuoi']}, tổng {m['soDong']:,} dòng")
    in_ra("3) Ghi kết quả …")
    if a.json_ra:
        ghi_an_toan(a.json_ra, json.dumps(du_lieu, ensure_ascii=False, separators=(",", ":")))
        in_ra(f"   JSON: {a.json_ra}")
    if a.html_ra and nguoi_xem:
        ghi_ban_co_khoa(du_lieu, a, nguoi_xem, mat_khau_pdf)
    elif a.html_ra:
        ghi_html(du_lieu, a.mau_html, a.html_ra)
        in_ra(f"   HTML: {a.html_ra}")
        if a.pdf_ra and xuat_pdf(a.html_ra, a.pdf_ra):
            in_ra(f"   PDF:  {a.pdf_ra}  (gửi file này cho người xem bằng iPhone)")
        if not a.du_lieu_mau:  # bản cho link localhost (tên cố định trong _bo-nho-tam)
            import shutil
            mo = ban_tren_may(a.html_ra)
            os.makedirs(os.path.dirname(mo), exist_ok=True)
            shutil.copyfile(a.html_ra, mo)
            if a.pdf_ra and os.path.exists(a.pdf_ra):
                shutil.copyfile(a.pdf_ra, os.path.splitext(mo)[0] + ".pdf")
    if a.html_ra and not a.du_lieu_mau:  # bản chép thêm (thuMucChepThem trong cau-hinh.json); lỗi chép không làm hỏng lượt cập nhật
        import shutil
        for d in chep_them:
            for f in (a.html_ra, a.pdf_ra):
                if f and os.path.exists(f):
                    try:
                        shutil.copy2(f, os.path.join(d, os.path.basename(f)))
                        in_ra(f"   Chép thêm: {os.path.join(d, os.path.basename(f))}")
                    except OSError as e:
                        in_ra(f"   ⚠ Không chép được sang {d}: {e}")
    ma_thoat = 0
    if a.tskb and a.nguon and not a.du_lieu_mau and a.ghi_file_nam != "khong":
        ma_thoat = ghi_file_nam_sau(ds, a.tskb, a.nguon, a.bo_nho_tam, a.ghi_file_nam)
    if a.tskb and not a.du_lieu_mau:
        cap_nhat_ton_kho(a.tskb, a.bo_nho_tam)
    in_ra(f"Xong sau {time.time() - bat_dau:.0f} giây.")
    if a.mo and a.html_ra and hasattr(os, "startfile"):
        in_ra("Đang mở dashboard …")
        mo = ban_tren_may(a.html_ra) if nguoi_xem else a.html_ra
        os.startfile(os.path.abspath(mo))
    return ma_thoat


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (FileNotFoundError, PermissionError, ValueError) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        sys.exit(1)
