"""
Tự động commit + push code lên GitHub mỗi Chủ Nhật, sau 10 giờ sáng.

Chỉ push khi TẤT CẢ các điều kiện an toàn đều đạt; chỉ cần một điều kiện không đạt là DỪNG, không push gì:
  1. Đúng repo (github.com/Laptop-IT/11717-dashboard), đúng nhánh main, tên/email commit là Laptop-IT + email ẩn.
  2. Chỉ có các file trong danh sách cho phép (mã nguồn, hướng dẫn, dữ liệu MẪU). File lạ → dừng.
  3. scripts/kiem_tra_bao_mat.py đạt, và đã so được với dữ liệu thật (không bỏ qua bước so mã/tên sản phẩm).
  4. Phần thay đổi không chứa email cá nhân, tên tài khoản cũ hay đường dẫn trên máy.
  5. Không bị lệch với GitHub (chỉ push nối tiếp, không bao giờ ghi đè / force push).

Ghi nhật ký vào <thuMucKetQua>/_bo-nho-tam/tu-dong-push.log (ngoài repo).
Chạy thử không push:  python -I scripts/tu_dong_push.py --thu
"""

import datetime as dt
import json
import os
import re
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_DUNG = "github.com/Laptop-IT/11717-dashboard"
TEN_DUNG = "Laptop-IT"
EMAIL_DUNG = "359565701+Laptop-IT@users.noreply.github.com"
# chỉ những file/thư mục này mới được tự động đưa lên GitHub
CHO_PHEP = re.compile(r"^(scripts/[^/]+\.py|html/dashboard\.html|demo/dashboard-mau\.html|src/.+|public/(icons/.+|data/du-lieu-mau\.json)|"
                      r"du-lieu-mau/\d{4}\.csv|[^/]+\.(bat|vbs)|README\.md|package(-lock)?\.json|tsconfig\.json|vite\.config\.ts|"
                      r"index\.html|\.gitignore|\.gitattributes|cau-hinh\.example\.json)$")
# không được xuất hiện trong phần thay đổi (thông tin cá nhân)
# (ghép từng mảnh để chính file này không tự khớp)
CAM = re.compile("|".join(["g" + "mail", "louis" + "duc", r"C:\\{1,2}Users\\{1,2}" + "louis", r"OneDrive\\{1,2}" + "\u0110\u1ee9c"]), re.I)

NHAT_KY = []


def ghi(msg):
    dong = f"{dt.datetime.now():%d/%m/%Y %H:%M:%S}  {msg}"
    NHAT_KY.append(dong)
    if sys.stdout:
        print(dong, flush=True)


def git(*args, kiem=True):
    r = subprocess.run(["git", *args], cwd=GOC, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if kiem and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def dung(ly_do):
    raise RuntimeError("DỪNG, không push: " + ly_do)


def chay(thu):
    bay_gio = dt.datetime.now()
    if not thu and (bay_gio.weekday() != 6 or bay_gio.hour < 10):
        ghi("Chưa đến Chủ Nhật sau 10 giờ sáng: bỏ qua.")
        return

    # 1. đúng repo, nhánh, danh tính
    url = git("remote", "get-url", "origin").strip()
    if REPO_DUNG not in url.replace(".git", ""):
        dung(f"remote origin không phải {REPO_DUNG}")
    if git("rev-parse", "--abbrev-ref", "HEAD").strip() != "main":
        dung("không ở nhánh main")
    if git("config", "user.email").strip() != EMAIL_DUNG or git("config", "user.name").strip() != TEN_DUNG:
        dung("tên/email commit không phải Laptop-IT + email ẩn")

    # 5. đồng bộ với GitHub: chỉ push nối tiếp
    git("fetch", "-q", "origin", "main")
    sau = int(git("rev-list", "--count", "HEAD..origin/main").strip() or 0)
    if sau:
        dung(f"GitHub có {sau} commit mà máy chưa có (không tự gộp, không ghi đè)")

    thay_doi = [l for l in git("status", "--porcelain", "-uall").splitlines() if l.strip()]
    chua_push = int(git("rev-list", "--count", "origin/main..HEAD").strip() or 0)
    if not thay_doi and not chua_push:
        ghi("Không có thay đổi nào: không cần push.")
        return

    # 2. chỉ file trong danh sách cho phép
    files = []
    for l in thay_doi:
        f = l[3:].split(" -> ")[-1].strip().strip('"')
        files.append(f)
        if not CHO_PHEP.match(f):
            dung(f"có file ngoài danh sách cho phép: {f}")
    for f in git("diff", "--name-only", "origin/main..HEAD").splitlines():
        if f.strip() and not CHO_PHEP.match(f.strip()):
            dung(f"commit chưa push có file ngoài danh sách cho phép: {f}")

    # 3. kiểm tra bảo mật (bắt buộc so được với dữ liệu thật)
    r = subprocess.run([sys.executable.replace("pythonw.exe", "python.exe"), "-I", os.path.join(GOC, "scripts", "kiem_tra_bao_mat.py")],
                       cwd=GOC, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0:
        dung("kiểm tra bảo mật phát hiện vấn đề:\n" + r.stdout[-1500:])
    if "bỏ qua kiểm tra số 4" in r.stdout:
        dung("không so được với dữ liệu thật (thiếu bộ nhớ tạm), không đủ chắc chắn")

    # 4. không có thông tin cá nhân trong phần thay đổi
    git("add", "-A")
    noi_dung = git("diff", "--cached") + git("diff", "origin/main..HEAD")
    if CAM.search(noi_dung):
        git("reset", "-q")
        dung("phần thay đổi có thông tin cá nhân (email / tên cũ / đường dẫn trên máy)")

    ghi(f"Đạt mọi kiểm tra. File thay đổi ({len(files)}): " + ", ".join(files) if files else "Đạt mọi kiểm tra (chỉ có commit chưa push).")
    if thu:
        git("reset", "-q")
        ghi("Chạy thử: KHÔNG commit, KHÔNG push.")
        return
    if files:
        git("commit", "-q", "-m", f"Cập nhật tự động cuối tuần {bay_gio:%d/%m/%Y}", f"--author={TEN_DUNG} <{EMAIL_DUNG}>")
    git("push", "-q", "origin", "main")  # không --force
    ghi(f"Đã push lên GitHub: {git('log', '-1', '--format=%h %s').strip()}")


def main():
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8")
    thu = "--thu" in sys.argv
    try:
        chay(thu)
    except Exception as e:  # mọi lỗi đều dừng an toàn
        ghi(str(e))
        try:
            git("reset", "-q", kiem=False)
        except Exception:
            pass
    finally:
        try:
            with open(os.path.join(GOC, "cau-hinh.json"), encoding="utf-8") as f:
                thu_muc = os.path.join(json.load(f)["thuMucKetQua"], "_bo-nho-tam")
            os.makedirs(thu_muc, exist_ok=True)
            with open(os.path.join(thu_muc, "tu-dong-push.log"), "a", encoding="utf-8") as f:
                f.write("\n".join(NHAT_KY) + "\n")
        except Exception:
            pass


if __name__ == "__main__":
    import runpy
    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_canh_chung", "chi_victus.py"))["chan"]("Dashboard: tu_dong_push.py")
    main()
