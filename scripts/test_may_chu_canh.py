"""
Test chế độ --canh của may_chu.py (P1, PA-B — thư _trao-doi 0024/0026/0031).

  python -I scripts/test_may_chu_canh.py

Chỉ dùng cổng trống ngẫu nhiên + thư mục tạm; KHÔNG đụng máy chủ thật ở 8717.
Thoát 1 nếu có ca trượt.
"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import may_chu as mc  # noqa: E402

KET_QUA = []


def kiem(ten, dk, chi_tiet=""):
    KET_QUA.append(dk)
    print(("ĐẠT  " if dk else "TRƯỢT") + f" {ten}" + (f"  ({chi_tiet})" if chi_tiet and not dk else ""))


def cong_trong():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    c = s.getsockname()[1]
    s.close()
    return c


def bat_may_chu(cong, thu_muc):
    """Máy chủ thật của may_chu.py chạy trong luồng (giống tiến trình máy chủ)."""
    h = mc.tao_handler(mc.TrangThai(), os.path.join(thu_muc, "x.html"), "khong-dung.json", cong)
    sv = mc.MayChuMotBan(("127.0.0.1", cong), h)
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    return sv


def doc_log(thu_muc):
    f = os.path.join(thu_muc, "_bo-nho-tam", "may-chu.log")
    return open(f, encoding="utf-8").read() if os.path.exists(f) else ""


def tao_cau_hinh(thu_muc):
    f = os.path.join(thu_muc, "cau-hinh.json")
    with open(f, "w", encoding="utf-8") as g:
        json.dump({"thuMucKetQua": thu_muc}, g)
    return f


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    # 1. Máy chủ khoẻ -> 0, không dựng thêm, không ghi log
    with tempfile.TemporaryDirectory() as td:
        c = cong_trong()
        sv = bat_may_chu(c, td)
        goi = []
        ma = mc.che_do_canh("x.json", td, c, dung=lambda *a: goi.append(a))
        sv.shutdown(); sv.server_close()
        kiem("1a khoẻ -> mã 0", ma == mc.MA_KHOE, ma)
        kiem("1b khoẻ -> không dựng máy chủ", goi == [])
        kiem("1c khoẻ -> không ghi log (log không đầy mỗi 10 phút)", doc_log(td) == "")

    # 2. kiem_http gửi đúng Host (máy chủ chặn Host lạ bằng 403)
    with tempfile.TemporaryDirectory() as td:
        c = cong_trong()
        sv = bat_may_chu(c, td)
        kiem("2a kiem_http True với máy chủ thật", mc.kiem_http(c, 3))
        kiem("2b kiem_http False khi cổng trống", not mc.kiem_http(cong_trong(), 1))
        sv.shutdown(); sv.server_close()

    # 3. Cổng trống -> dựng (giả) -> máy chủ trả lời -> 0, gọi dựng đúng 1 lần
    with tempfile.TemporaryDirectory() as td:
        c = cong_trong()
        goi, giu = [], []

        def dung_gia(fch, cong):
            goi.append((fch, cong))
            giu.append(bat_may_chu(cong, td))
            return type("P", (), {"pid": 4242})()

        ma = mc.che_do_canh("x.json", td, c, han_http=1, cho_dung=5, dung=dung_gia)
        for sv in giu:
            sv.shutdown(); sv.server_close()
        kiem("3a cổng trống -> mã 0 sau khi dựng", ma == mc.MA_KHOE, ma)
        kiem("3b dựng đúng 1 lần, đúng cổng", goi == [("x.json", c)], goi)
        kiem("3c log ghi 'dựng lại' + PID", "dựng lại" in doc_log(td) and "4242" in doc_log(td), doc_log(td))

    # 4. Cổng trống, dựng mà không lên -> 1
    with tempfile.TemporaryDirectory() as td:
        c = cong_trong()
        ma = mc.che_do_canh("x.json", td, c, han_http=1, cho_dung=1.5, dung=lambda *a: None)
        kiem("4a dựng không lên -> mã 1", ma == mc.MA_DUNG_HONG, ma)
        kiem("4b log ghi LỖI", "LỖI" in doc_log(td), doc_log(td))

    # 5. Dựng ném OSError -> 1 (không văng lỗi)
    with tempfile.TemporaryDirectory() as td:
        def dung_loi(*a):
            raise OSError("giả lập")
        ma = mc.che_do_canh("x.json", td, cong_trong(), han_http=1, dung=dung_loi)
        kiem("5  dựng ném OSError -> mã 1", ma == mc.MA_DUNG_HONG, ma)

    # 6. Treo: cổng LISTEN nhưng không ai accept/trả lời -> 2, không dựng
    with tempfile.TemporaryDirectory() as td:
        s = socket.socket()
        s.bind(("127.0.0.1", 0)); s.listen(5)
        c = s.getsockname()[1]
        goi = []
        t0 = time.monotonic()
        ma = mc.che_do_canh("x.json", td, c, han_http=1, dung=lambda *a: goi.append(a))
        s.close()
        kiem("6a treo -> mã 2", ma == mc.MA_TREO, ma)
        kiem("6b treo -> KHÔNG dựng / không tự giết", goi == [])
        kiem("6c log ghi 'TREO' + PID", "TREO" in doc_log(td) and "PID" in doc_log(td), doc_log(td))
        kiem("6d treo -> kết luận trong hạn (~2 lần hỏi)", time.monotonic() - t0 < 10)

    # 7. Tích hợp thật: chạy CLI --canh trên cổng trống -> dựng tiến trình TÁCH RỜI,
    #    CLI thoát 0, máy chủ vẫn sống sau khi CLI thoát; chạy --canh lần 2 -> 0, không dựng thêm.
    with tempfile.TemporaryDirectory() as td:
        c = cong_trong()
        fch = tao_cau_hinh(td)
        lenh = [sys.executable, "-I", mc.__file__, "--cau-hinh", fch, "--cong", str(c), "--khong-mo", "--canh"]
        r1 = subprocess.run(lenh, capture_output=True, text=True, timeout=40)
        song = mc.kiem_http(c, 3)
        pid1 = mc.pid_giu_cong(c)
        r2 = subprocess.run(lenh, capture_output=True, text=True, timeout=40)
        pid2 = mc.pid_giu_cong(c)
        kiem("7a CLI --canh lần 1 thoát 0 (không kẹt)", r1.returncode == 0, f"{r1.returncode} {r1.stderr[-300:]}")
        kiem("7b máy chủ tách rời còn sống sau khi CLI thoát", song)
        kiem("7c CLI --canh lần 2 thoát 0", r2.returncode == 0, r2.returncode)
        kiem("7d lần 2 không dựng máy chủ thứ 2 (cùng PID)", pid1 is not None and pid1 == pid2, f"{pid1} {pid2}")
        log = doc_log(td)
        kiem("7e log: đúng 1 dòng 'dựng lại', đúng 1 dòng 'Khởi động'",
             log.count("dựng lại") == 1 and log.count("Khởi động") == 1, log)
        if pid1:
            subprocess.run(["taskkill", "/PID", pid1, "/F"], capture_output=True)
            time.sleep(0.5)
        kiem("7f dọn: đã tắt máy chủ thử", not mc.kiem_http(c, 1))

    # 8. Không --canh: hành vi cũ giữ nguyên (máy chủ đã chạy -> in 'đã chạy sẵn', thoát 0)
    with tempfile.TemporaryDirectory() as td:
        c = cong_trong()
        sv = bat_may_chu(c, td)
        r = subprocess.run([sys.executable, "-I", mc.__file__, "--cau-hinh", tao_cau_hinh(td), "--cong", str(c), "--khong-mo"],
                           capture_output=True, text=True, encoding="utf-8", timeout=20)
        sv.shutdown(); sv.server_close()
        kiem("8  không --canh: 'đã chạy sẵn', thoát 0", r.returncode == 0 and "chạy sẵn" in r.stdout, f"{r.returncode} {r.stdout!r}")

    dat = sum(KET_QUA)
    print(f"\n{dat}/{len(KET_QUA)} ĐẠT")
    sys.exit(0 if dat == len(KET_QUA) else 1)


if __name__ == "__main__":
    main()
