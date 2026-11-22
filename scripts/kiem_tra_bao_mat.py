"""
Kiểm tra trước khi commit / push: đảm bảo KHÔNG có dữ liệu thật lọt vào repo.

  python scripts/kiem_tra_bao_mat.py            -> kiểm tra mọi file sẽ nằm trong repo (đã theo dõi + chưa bị .gitignore)
  python scripts/kiem_tra_bao_mat.py --staged   -> chỉ kiểm tra file đã "git add" (dùng trong git hook pre-commit)

Các phép kiểm tra:
  1. Không có file Excel (.xlsx/.xls/...) và không có CSV nằm ngoài thư mục du-lieu-mau/.
  2. Không có file nào lớn hơn 5 MB.
  3. Không có file nào được tạo từ dữ liệu thật (phần meta có duLieuMau = false).
  4. Không có mã sản phẩm / tên sản phẩm THẬT nào (so với kết quả đã xử lý lưu ngoài repo).
Thoát với mã 1 nếu phát hiện vấn đề.
"""

import json
import os
import re
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUOI_CAM = (".xlsx", ".xls", ".xlsm", ".xlsb")
GIOI_HAN_MB = 5
DUOI_VAN_BAN = (".py", ".ts", ".tsx", ".js", ".json", ".html", ".css", ".md", ".csv", ".txt", ".bat", ".yml", ".yaml", ".svg")


def git(*args):
    return subprocess.run(["git", *args], cwd=GOC, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def danh_sach_file(staged):
    if staged:
        out = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    else:
        out = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    return sorted(set(f for f in out.split("\0") if f and os.path.isfile(os.path.join(GOC, f))))


def tai_dau_hieu_that():
    """Đọc mã/tên sản phẩm thật từ bộ nhớ tạm (nằm NGOÀI repo) để so khớp. Không in chúng ra."""
    ma, ten = set(), set()
    try:
        with open(os.path.join(GOC, "cau-hinh.json"), encoding="utf-8") as f:
            ch = json.load(f)
        thu_muc = os.path.join(ch["thuMucKetQua"], "_bo-nho-tam")
        for fn in os.listdir(thu_muc):
            if fn.endswith(".json"):
                with open(os.path.join(thu_muc, fn), encoding="utf-8") as f:
                    du = json.load(f)
                    for m, info in du.get("thongTinSanPham", {}).items():
                        if len(m) >= 6:
                            ma.add(m)
                        if info and len(info[0]) >= 10:
                            ten.add(info[0].casefold())
                    for info in du.get("thongTinCuaHang", {}).values():  # tên siêu thị thật
                        if info and len(info[0]) >= 10:
                            ten.add(info[0].casefold())
    except (OSError, KeyError, ValueError):
        return None
    return ma, ten


TACH = re.compile(r'[",\n\r\t<>\[\]{}|;]')


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    staged = "--staged" in sys.argv
    files = danh_sach_file(staged)
    dau_hieu = tai_dau_hieu_that()
    loi = []

    for f in files:
        p = os.path.join(GOC, f)
        thap = f.lower()
        if thap.endswith(DUOI_CAM):
            loi.append(f"{f}: file Excel – không được đưa lên GitHub")
            continue
        if thap.endswith(".csv") and not f.replace("\\", "/").startswith("du-lieu-mau/"):
            loi.append(f"{f}: file CSV nằm ngoài thư mục du-lieu-mau/")
        kich_thuoc = os.path.getsize(p)
        if kich_thuoc > GIOI_HAN_MB * 1024 * 1024:
            loi.append(f"{f}: lớn {kich_thuoc / 1048576:.1f} MB (> {GIOI_HAN_MB} MB) – kiểm tra xem có phải dữ liệu thật không")
        if not thap.endswith(DUOI_VAN_BAN):
            continue
        try:
            with open(p, encoding="utf-8") as fh:
                nd = fh.read()
        except (UnicodeDecodeError, OSError):
            continue
        if re.search(r'"meta"\s*:\s*\{[^{}]*"duLieuMau"\s*:\s*false', nd):
            loi.append(f"{f}: được tạo từ DỮ LIỆU THẬT (duLieuMau=false)")
        if dau_hieu and f != "scripts/kiem_tra_bao_mat.py":
            ma, ten = dau_hieu
            so_ma = len(set(re.findall(r"\d{6,}", nd)) & ma)
            manh = {x.strip().casefold() for x in TACH.split(nd)}
            so_ten = len(manh & ten)
            if so_ma or so_ten:
                loi.append(f"{f}: chứa {so_ma} mã sản phẩm thật và {so_ten} tên sản phẩm thật")

    print(("File đã git add" if staged else "Các file sẽ nằm trong repo") + f" ({len(files)} file):")
    for f in files:
        print(f"   {f}  ({os.path.getsize(os.path.join(GOC, f)) / 1024:,.0f} KB)")
    if dau_hieu is None:
        print("\n(Lưu ý: chưa có kết quả xử lý dữ liệu thật để so khớp mã/tên sản phẩm – bỏ qua kiểm tra số 4.)")
    if loi:
        print("\n❌ PHÁT HIỆN VẤN ĐỀ – KHÔNG commit/push:")
        for x in loi:
            print("   - " + x)
        sys.exit(1)
    print("\n✅ Không phát hiện dữ liệu thật.")


if __name__ == "__main__":
    main()
