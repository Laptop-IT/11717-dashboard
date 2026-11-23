"""
Máy chủ nhỏ chạy TRÊN MÁY NÀY để mở dashboard bằng một link cố định
(http://localhost:8717) và có nút "Cập nhật dữ liệu" trên trang.

Cách dùng:
  python -I scripts/may_chu.py --cau-hinh cau-hinh.json

Nguyên tắc an toàn:
  - Chỉ nghe ở 127.0.0.1: máy khác trong mạng KHÔNG mở được.
  - Chỉ phục vụ đúng file dashboard trong thuMucKetQua, không cho duyệt thư mục.
  - Nút cập nhật chỉ chạy đúng script xu_ly_du_lieu.py với cấu hình đã chọn.
"""

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

THU_MUC_GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_XU_LY = os.path.join(THU_MUC_GOC, "scripts", "xu_ly_du_lieu.py")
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
                self._gui_json(200, tt.anh_chup())
            else:
                self._gui(404, "text/plain; charset=utf-8", b"Not found")

        def do_POST(self):
            if not self._host_ok():
                return
            # Header riêng: trình duyệt không cho trang web khác tự gửi header này tới đây
            if self.path != "/cap-nhat" or self.headers.get("X-Cap-Nhat") != "1":
                self._gui(403, "text/plain; charset=utf-8", b"Forbidden")
                return
            with tt.khoa:
                if tt.dang_chay:
                    da_chay = True
                else:
                    da_chay = False
                    tt.dang_chay = True
                    tt.bat_dau = dt.datetime.now().isoformat(timespec="seconds")
                    tt.ket_thuc = None
                    tt.ma_thoat = None
                    tt.nhat_ky = []
            if not da_chay:
                print("\n== Bắt đầu cập nhật dữ liệu ==", flush=True)
                threading.Thread(target=chay_cap_nhat, args=(tt, file_cau_hinh), daemon=True).start()
            self._gui_json(202, tt.anh_chup())

    return Handler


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


def main():
    chay_an = sys.stdout is None
    if not chay_an:
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cau-hinh", default=os.path.join(THU_MUC_GOC, "cau-hinh.json"))
    ap.add_argument("--cong", type=int, default=8717, help="cổng (mặc định 8717)")
    ap.add_argument("--khong-mo", action="store_true", help="không tự mở trình duyệt")
    a = ap.parse_args()

    file_cau_hinh = os.path.abspath(a.cau_hinh)
    with open(file_cau_hinh, encoding="utf-8") as f:
        ch = json.load(f)
    if not ch.get("thuMucKetQua"):
        raise SystemExit("LỖI: cau-hinh.json thiếu 'thuMucKetQua'")
    if chay_an:
        ghi_nhat_ky_ra_file(ch["thuMucKetQua"])
    file_html = os.path.join(ch["thuMucKetQua"], ch.get("tenFileHtml", "Nganh-Hang-Laptop-IT.html"))
    url = f"http://localhost:{a.cong}/"

    try:
        sv = ThreadingHTTPServer(("127.0.0.1", a.cong), tao_handler(TrangThai(), file_html, file_cau_hinh, a.cong))
    except OSError:
        # Máy chủ đã chạy sẵn (mở lần trước): chỉ cần mở trình duyệt
        print(f"Máy chủ đã chạy sẵn. Mở {url}")
        if not a.khong_mo:
            webbrowser.open(url)
        return

    print("=" * 60)
    print(f"  Dashboard: {url}")
    print(f"  File:      {file_html}")
    print("  Chỉ mở được trên máy này. Tắt bằng tat-dashboard.bat.")
    print("=" * 60, flush=True)
    if not a.khong_mo:
        webbrowser.open(url)
    try:
        sv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
