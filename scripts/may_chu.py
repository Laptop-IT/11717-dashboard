"""
Máy chủ nhỏ chạy TRÊN MÁY NÀY để mở dashboard bằng một link cố định
(http://localhost:8717) và có nút "Cập nhật dữ liệu" trên trang.

Cách dùng:
  python -I scripts/may_chu.py --cau-hinh cau-hinh.json
  pythonw -I scripts/may_chu.py --cau-hinh cau-hinh.json --khong-mo --canh   (tác vụ canh 10 phút)

Nguyên tắc an toàn:
  - Chỉ nghe ở 127.0.0.1: máy khác trong mạng KHÔNG mở được.
  - Chỉ phục vụ đúng file dashboard trong thuMucKetQua, không cho duyệt thư mục.
  - Nút cập nhật chỉ chạy đúng script xu_ly_du_lieu.py với cấu hình đã chọn.
  - POST /hoi (khung chat "Hỏi số liệu", cần header X-Hoi-So) chỉ chuyển câu hỏi cho hoi_so_lieu.py (chỉ đọc số).
"""

import argparse
import datetime as dt
import json
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

THU_MUC_GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_XU_LY = os.path.join(THU_MUC_GOC, "scripts", "xu_ly_du_lieu.py")
sys.path.insert(0, os.path.join(THU_MUC_GOC, "scripts"))  # chạy kèm -I vẫn import được
import ghep_du_lieu  # noqa: E402  trạng thái ghi file năm chạy nền
import hoi_so_lieu  # noqa: E402  khung chat "Hỏi số liệu" (Claude Code chạy ngầm, chỉ đọc)
SO_DONG_NHAT_KY = 200


class TrangThai:
    """Trạng thái lần cập nhật gần nhất (dùng chung giữa các luồng)."""

    def __init__(self):
        self.khoa = threading.Lock()
        self.dang_chay = False
        self.bat_dau = None
        self.ket_thuc = None
        self.ma_thoat = None
        self.nhat_ky = []

    def ghi(self, dong):
        with self.khoa:
            self.nhat_ky.append(dong)
            del self.nhat_ky[:-SO_DONG_NHAT_KY]

    def anh_chup(self):
        with self.khoa:
            return {
                "dangChay": self.dang_chay,
                "batDau": self.bat_dau,
                "ketThuc": self.ket_thuc,
                "thanhCong": None if self.ma_thoat is None else self.ma_thoat == 0,
                "nhatKy": self.nhat_ky[-30:],
            }


def chay_cap_nhat(tt, file_cau_hinh):
    exe = sys.executable
    # Đang chạy ẩn bằng pythonw.exe: dùng python.exe bên cạnh để đọc được thông báo tiến độ
    con = os.path.join(os.path.dirname(exe), "python.exe")
    if os.path.basename(exe).lower() == "pythonw.exe" and os.path.exists(con):
        exe = con
    lenh = [exe, "-I", SCRIPT_XU_LY, "--cau-hinh", file_cau_hinh]
    moi_truong = dict(os.environ, PYTHONIOENCODING="utf-8")
    ma = 1
    try:
        p = subprocess.Popen(lenh, cwd=THU_MUC_GOC, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env=moi_truong, encoding="utf-8", errors="replace",
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for dong in p.stdout:
            dong = dong.rstrip()
            if dong:
                print(dong, flush=True)
                tt.ghi(dong)
        ma = p.wait()
    except OSError as e:
        tt.ghi(f"LỖI: không chạy được script cập nhật: {e}")
    with tt.khoa:
        tt.dang_chay = False
        tt.ma_thoat = ma
        tt.ket_thuc = dt.datetime.now().isoformat(timespec="seconds")
    print("== Cập nhật " + ("xong" if ma == 0 else "KHÔNG thành công") + " ==", flush=True)


def bat_dau_cap_nhat(tt, file_cau_hinh, ly_do=""):
    """Chạy cập nhật ở luồng nền; đang có lượt chạy thì thôi. Trả về True nếu vừa bắt đầu lượt mới."""
    with tt.khoa:
        if tt.dang_chay:
            return False
        tt.dang_chay = True
        tt.bat_dau = dt.datetime.now().isoformat(timespec="seconds")
        tt.ket_thuc = None
        tt.ma_thoat = None
        tt.nhat_ky = []
    print(f"\n== Bắt đầu cập nhật dữ liệu{ly_do} ==", flush=True)
    threading.Thread(target=chay_cap_nhat, args=(tt, file_cau_hinh), daemon=True).start()
    return True


def dau_nguon(ch):
    """File nguồn mới nhất bot đổ vào: file tạm trong ngày và file tháng (giờ sửa, tên). Đổi = cần dựng lại."""
    dau = []
    for thu_muc, mau in ((os.path.join(ch.get("thuMucDuLieu") or "", "Trong ngày"), "trong-ngay_"),
                         (os.path.join(ch.get("thuMucTSKB") or "", ghep_du_lieu.TM_THANG), "")):
        try:
            ds = [(e.stat().st_mtime, e.name) for e in os.scandir(thu_muc)
                  if e.name.startswith(mau) and e.name.lower().endswith(".xlsx") and not e.name.startswith("~$")]
        except OSError:
            ds = []
        dau.append(max(ds, default=None))
    return dau


def canh_nguon(tt, file_cau_hinh, ch, chu_ky=60):
    """Bot xuất file tạm trong ngày / file tháng mới → tự dựng lại dashboard (đợi file ghi xong ít nhất một chu kỳ)."""
    da_dung = dau_nguon(ch)
    while True:
        time.sleep(chu_ky)
        moi = dau_nguon(ch)
        if moi != da_dung and time.time() - max(x[0] for x in moi if x) >= chu_ky \
                and bat_dau_cap_nhat(tt, file_cau_hinh, " (bot vừa xuất file mới)"):
            da_dung = moi


TRANG_CHUA_CO = """<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Chưa có dashboard</title>
<body style="font:15px system-ui,sans-serif;max-width:560px;margin:15vh auto;padding:0 16px;line-height:1.5">
<h2>Chưa có file dashboard</h2>
<p>Chưa tìm thấy <code>{ten}</code>. Bấm nút dưới đây để đọc dữ liệu và tạo dashboard (lần đầu mất vài phút).</p>
<button id="b" style="font:inherit;padding:8px 16px">Cập nhật dữ liệu</button>
<pre id="n" style="white-space:pre-wrap;font-size:12px;color:#555"></pre>
<script>
var b=document.getElementById('b'),n=document.getElementById('n');
function xem(){{fetch('/trang-thai',{{cache:'no-store'}}).then(function(r){{return r.json()}}).then(function(s){{
n.textContent=s.nhatKy.join('\\n');
if(s.dangChay)return setTimeout(xem,1500);
if(s.thanhCong)location.reload();else{{b.disabled=false;b.textContent='Thử lại'}}}})}}
b.onclick=function(){{b.disabled=true;b.textContent='Đang cập nhật…';
fetch('/cap-nhat',{{method:'POST',headers:{{'X-Cap-Nhat':'1'}}}}).then(xem)}};
</script></body></html>"""


def tao_handler(tt, file_html, file_cau_hinh, cong):
    host_hop_le = {f"localhost:{cong}", f"127.0.0.1:{cong}"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass  # không in mỗi lượt tải trang

        def _host_ok(self):
            # Chặn trang web lạ gọi vào máy chủ này bằng tên miền giả (DNS rebinding)
            if self.headers.get("Host", "") not in host_hop_le:
                self._gui(403, "text/plain; charset=utf-8", "Chỉ mở bằng http://localhost:%d".encode() % cong)
                return False
            return True

        def _gui(self, ma, loai, noi_dung):
            self.send_response(ma)
            self.send_header("Content-Type", loai)
            self.send_header("Content-Length", str(len(noi_dung)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(noi_dung)

        def _gui_json(self, ma, obj):
            self._gui(ma, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        def do_GET(self):
            if not self._host_ok():
                return
            duong = self.path.split("?", 1)[0]
            if duong == "/":
                # có danh sách người xem: file gửi đi bị khóa, trên máy này mở bản không khóa
                mo = os.path.join(os.path.dirname(file_html), "_bo-nho-tam", "xem-tren-may.html")
                mo = mo if os.path.exists(mo) else file_html
                if os.path.exists(mo):
                    with open(mo, "rb") as f:
                        self._gui(200, "text/html; charset=utf-8", f.read())
                else:
                    trang = TRANG_CHUA_CO.format(ten=os.path.basename(file_html))
                    self._gui(200, "text/html; charset=utf-8", trang.encode("utf-8"))
            elif duong == "/pdf":
                pdf = os.path.join(os.path.dirname(file_html), "_bo-nho-tam", "xem-tren-may.pdf")
                pdf = pdf if os.path.exists(pdf) else os.path.splitext(file_html)[0] + ".pdf"
                if os.path.exists(pdf):
                    with open(pdf, "rb") as f:
                        self._gui(200, "application/pdf", f.read())
                else:
                    self._gui(404, "text/plain; charset=utf-8", "Chưa có file PDF".encode("utf-8"))
            elif duong == "/trang-thai":
                # dangChay: cập nhật dashboard; dangGhiFileNam: bước ghi lại file năm chạy nền sau đó ({nam, batDau})
                bo_nho_tam = os.path.join(os.path.dirname(file_html), "_bo-nho-tam")
                self._gui_json(200, {**tt.anh_chup(),
                                     "dangGhiFileNam": ghep_du_lieu.dang_ghi_file_nam(bo_nho_tam),
                                     "ghiFileNamLanCuoi": ghep_du_lieu.ket_qua_ghi_file_nam(bo_nho_tam)})
            else:
                self._gui(404, "text/plain; charset=utf-8", b"Not found")

        def do_POST(self):
            if not self._host_ok():
                return
            # Header riêng: trình duyệt không cho trang web khác tự gửi header này tới đây
            if self.path == "/hoi" and self.headers.get("X-Hoi-So") == "1":
                return self._hoi()
            if self.path != "/cap-nhat" or self.headers.get("X-Cap-Nhat") != "1":
                self._gui(403, "text/plain; charset=utf-8", b"Forbidden")
                return
            bat_dau_cap_nhat(tt, file_cau_hinh)
            self._gui_json(202, tt.anh_chup())

        def _hoi(self):
            """Khung chat: {cauHoi, lichSu} → {ok, traLoi | loi, giay}. Một câu một lúc (hoi_so_lieu.KHOA)."""
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if not 0 < n <= 20000:
                    raise ValueError
                yc = json.loads(self.rfile.read(n).decode("utf-8"))
                cau_hoi, lich_su = yc.get("cauHoi"), yc.get("lichSu")
                if not isinstance(cau_hoi, str) or not isinstance(lich_su or [], list):
                    raise ValueError
            except (ValueError, UnicodeDecodeError, AttributeError):
                return self._gui_json(400, {"ok": False, "loi": "Yêu cầu không hợp lệ"})
            kq = hoi_so_lieu.hoi(cau_hoi, os.path.dirname(file_html), lich_su)
            self._gui_json(429 if kq.get("ban") else 200, kq)

    return Handler


class MayChuMotBan(ThreadingHTTPServer):
    """Chỉ cho MỘT máy chủ giữ cổng.

    HTTPServer mặc định bật SO_REUSEADDR; trên Windows cờ này cho nhiều socket
    cùng bind một cổng nên lần mở thứ 2 không báo lỗi mà thành máy chủ thứ 2.
    Tắt cờ đó (chỉ ở lớp con, không đổi hành vi toàn cục) và trên Windows bật
    thêm SO_EXCLUSIVEADDRUSE để bind thứ 2 chắc chắn ném OSError 10048.
    """

    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def ghi_nhat_ky_ra_file(thu_muc):
    """Chạy ẩn bằng pythonw thì không có cửa sổ: ghi thông báo vào _bo-nho-tam/may-chu.log."""
    thu_muc = os.path.join(thu_muc, "_bo-nho-tam")
    os.makedirs(thu_muc, exist_ok=True)
    cu = os.path.join(os.path.dirname(thu_muc), "_may-chu.log")  # vị trí cũ
    if os.path.exists(cu):
        os.replace(cu, os.path.join(thu_muc, "may-chu.log")) if not os.path.exists(os.path.join(thu_muc, "may-chu.log")) else os.remove(cu)
    f = open(os.path.join(thu_muc, "may-chu.log"), "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = f
    print(f"\n--- Khởi động {dt.datetime.now().isoformat(timespec='seconds')} ---")


#  Chế độ canh (--canh) — cho tác vụ Windows "Dashboard Laptop-IT - canh"
#
#  Tiến trình của tác vụ KHÔNG BAO GIỜ tự giữ máy chủ (nếu giữ, tác vụ kẹt Running
#  và mọi lượt sau bị IgnoreNew từ chối 0x800710E0). Mỗi lượt chỉ:
#    - HTTP /trang-thai trả lời trong hạn      -> thoát 0 (khoẻ)
#    - cổng trống                               -> dựng máy chủ TÁCH RỜI, chờ nó trả lời -> 0, không thấy -> 1
#    - cổng bị giữ mà HTTP không trả lời (treo) -> ghi log, thoát 2 (không tự giết máy chủ)

MA_KHOE, MA_DUNG_HONG, MA_TREO = 0, 1, 2


def kiem_http(cong, han=5.0):
    """True nếu máy chủ trả lời GET /trang-thai (JSON hợp lệ) trong `han` giây.

    Kiểm ở tầng HTTP chứ không chỉ kết nối TCP: hệ điều hành nhận kết nối vào hàng đợi
    listen ngay cả khi Python bên trong đã treo, nên chỉ connect được là chưa đủ.
    """
    import http.client
    kn = http.client.HTTPConnection("127.0.0.1", cong, timeout=han)
    try:
        kn.request("GET", "/trang-thai", headers={"Host": f"localhost:{cong}"})
        tl = kn.getresponse()
        return tl.status == 200 and "dangChay" in json.loads(tl.read().decode("utf-8"))
    except (OSError, ValueError, http.client.HTTPException):
        return False
    finally:
        kn.close()


def cong_bi_giu(cong):
    try:
        socket.create_connection(("127.0.0.1", cong), timeout=1).close()
        return True
    except OSError:
        return False


def pid_giu_cong(cong):
    """PID đang LISTENING ở 127.0.0.1:cong (đọc netstat; không tìm được thì None)."""
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                             timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    for dong in out.splitlines():
        p = dong.split()
        if len(p) >= 5 and p[1] == f"127.0.0.1:{cong}" and p[3].upper() == "LISTENING":
            return p[4]
    return None


def ghi_log_canh(thu_muc_ket_qua, dong):
    """Chỉ ghi khi có chuyện (dựng lại / treo / lỗi) để log không đầy dòng mỗi 10 phút."""
    try:
        thu_muc = os.path.join(thu_muc_ket_qua, "_bo-nho-tam")
        os.makedirs(thu_muc, exist_ok=True)
        with open(os.path.join(thu_muc, "may-chu.log"), "a", encoding="utf-8") as f:
            f.write(f"[canh {dt.datetime.now().isoformat(timespec='seconds')}] {dong}\n")
    except OSError:
        pass


def dung_tach_roi(file_cau_hinh, cong):
    """Chạy máy chủ ở tiến trình RIÊNG, tách khỏi tác vụ (để tác vụ thoát được)."""
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.exists(w):
        exe = w  # pythonw: không cửa sổ, sys.stdout=None -> máy chủ tự ghi may-chu.log
    # --ghi-log-file: stdout của máy chủ là NUL (không phải None) nên phải ép ghi may-chu.log
    lenh = [exe, "-I", os.path.abspath(__file__), "--cau-hinh", file_cau_hinh, "--cong", str(cong),
            "--khong-mo", "--ghi-log-file"]
    co = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    thoat_job = getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0)
    chung = dict(cwd=THU_MUC_GOC, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                 stderr=subprocess.DEVNULL, close_fds=True)
    try:
        # Thoát khỏi job của Task Scheduler: "End task" trên tác vụ không kéo theo máy chủ
        return subprocess.Popen(lenh, creationflags=co | thoat_job, **chung)
    except OSError:
        return subprocess.Popen(lenh, creationflags=co, **chung)  # job không cho breakaway


def che_do_canh(file_cau_hinh, thu_muc_ket_qua, cong, han_http=5.0, cho_dung=10.0, dung=None):
    """Một lượt canh. Trả mã thoát (MA_KHOE / MA_DUNG_HONG / MA_TREO)."""
    dung = dung or dung_tach_roi
    if kiem_http(cong, han_http):
        return MA_KHOE
    if cong_bi_giu(cong):
        # Có thể máy chủ vừa bận một nhịp: hỏi lại 1 lần trước khi kết luận treo
        if kiem_http(cong, han_http):
            return MA_KHOE
        ghi_log_canh(thu_muc_ket_qua, f"MÁY CHỦ TREO: cổng {cong} bị giữ (PID {pid_giu_cong(cong) or '?'}) "
                                      f"nhưng /trang-thai không trả lời trong {han_http:g}s. Không tự tắt - chạy tat-dashboard.bat rồi mo-dashboard.bat.")
        return MA_TREO
    ghi_log_canh(thu_muc_ket_qua, f"Cổng {cong} trống -> dựng lại máy chủ (tách rời).")
    try:
        p = dung(file_cau_hinh, cong)
    except OSError as e:
        ghi_log_canh(thu_muc_ket_qua, f"LỖI: không chạy được máy chủ: {e}")
        return MA_DUNG_HONG
    het = time.monotonic() + cho_dung
    while time.monotonic() < het:
        time.sleep(0.3)
        if kiem_http(cong, 2.0):
            ghi_log_canh(thu_muc_ket_qua, f"Máy chủ đã trả lời (PID {getattr(p, 'pid', '?')}).")
            return MA_KHOE
    ghi_log_canh(thu_muc_ket_qua, f"LỖI: dựng máy chủ nhưng sau {cho_dung:g}s vẫn chưa trả lời /trang-thai.")
    return MA_DUNG_HONG


def main():
    chay_an = sys.stdout is None
    if not chay_an:
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cau-hinh", default=os.path.join(THU_MUC_GOC, "cau-hinh.json"))
    ap.add_argument("--cong", type=int, default=8717, help="cổng (mặc định 8717)")
    ap.add_argument("--khong-mo", action="store_true", help="không tự mở trình duyệt")
    ap.add_argument("--canh", action="store_true",
                    help="dùng cho tác vụ canh: kiểm HTTP, cần thì dựng máy chủ tách rời rồi THOÁT "
                         "(0 = khoẻ, 1 = dựng không được, 2 = máy chủ treo)")
    ap.add_argument("--ghi-log-file", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    chay_an = chay_an or a.ghi_log_file

    file_cau_hinh = os.path.abspath(a.cau_hinh)
    with open(file_cau_hinh, encoding="utf-8") as f:
        ch = json.load(f)
    if not ch.get("thuMucKetQua"):
        raise SystemExit("LỖI: cau-hinh.json thiếu 'thuMucKetQua'")
    if a.canh:
        sys.exit(che_do_canh(file_cau_hinh, ch["thuMucKetQua"], a.cong))
    file_html = os.path.join(ch["thuMucKetQua"], ch.get("tenFileHtml", "Nganh-Hang-Laptop-IT.html"))
    url = f"http://localhost:{a.cong}/"

    tt = TrangThai()
    handler = tao_handler(tt, file_html, file_cau_hinh, a.cong)
    sv = None
    for lan in range(3):
        try:
            sv = MayChuMotBan(("127.0.0.1", a.cong), handler)
            break
        except OSError:
            # Phân biệt: đã có máy chủ đang phục vụ, hay cổng chỉ còn kẹt TIME_WAIT
            try:
                socket.create_connection(("127.0.0.1", a.cong), timeout=1).close()
            except OSError:
                if lan == 2:
                    raise
                time.sleep(1)  # cổng chưa nhả hẳn -> thử bind lại
                continue
            # Máy chủ đã chạy sẵn (mở lần trước): chỉ cần mở trình duyệt
            # (chạy ẩn thì không ghi log ở đây: tác vụ canh mỗi 10 phút sẽ làm log đầy dòng thừa)
            print(f"Máy chủ đã chạy sẵn. Mở {url}")
            if not a.khong_mo:
                webbrowser.open(url)
            return

    if chay_an:
        ghi_nhat_ky_ra_file(ch["thuMucKetQua"])
    print("=" * 60)
    print(f"  Dashboard: {url}")
    print(f"  File:      {file_html}")
    print("  Chỉ mở được trên máy này. Tắt bằng tat-dashboard.bat.")
    print("=" * 60, flush=True)
    if not a.khong_mo:
        webbrowser.open(url)
    threading.Thread(target=canh_nguon, args=(tt, file_cau_hinh, ch), daemon=True).start()
    try:
        sv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    import runpy
    runpy.run_path(os.path.join(os.path.dirname(THU_MUC_GOC), "_canh_chung", "chi_victus.py"))["chan"]("Dashboard: may_chu.py")
    main()
