"""
Quản lý người xem (ID + mật khẩu) trong cau-hinh.json.

Cách dùng:
  python -I scripts/nguoi_xem.py                       menu chọn số (nguoi-xem.bat gọi cách này)
  python -I scripts/nguoi_xem.py them <ID> [mật-khẩu]  thêm người; bỏ trống mật khẩu = tự tạo
  python -I scripts/nguoi_xem.py doi <ID> [mật-khẩu]   đổi mật khẩu
  python -I scripts/nguoi_xem.py xoa <ID>              xóa người
  python -I scripts/nguoi_xem.py ds                    danh sách ID và mật khẩu
  python -I scripts/nguoi_xem.py pdf [mật-khẩu]        đặt/đổi mật khẩu PDF chung (bỏ trống = tự tạo)

Sau khi thêm/xóa/đổi, chạy cập nhật (hoặc bấm nút Cập nhật dữ liệu) để tạo lại file có khóa.
"""

import json
import os
import secrets
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE_CAU_HINH = os.path.join(GOC, "cau-hinh.json")
BANG_CHU = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # bỏ ký tự dễ nhầm 0 O 1 l I


def tao_mat_khau():
    return "-".join("".join(secrets.choice(BANG_CHU) for _ in range(4)) for _ in range(3))


def doc():
    with open(FILE_CAU_HINH, encoding="utf-8") as f:
        return json.load(f)


def ghi(ch):
    tam = FILE_CAU_HINH + ".tam"
    with open(tam, "w", encoding="utf-8", newline="\n") as f:
        json.dump(ch, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tam, FILE_CAU_HINH)


def tim(ds, i):
    k = i.strip().casefold()
    return next((x for x in ds if x.casefold() == k), None)


def them(i, mk=None, doi=False):
    i = i.strip()
    if not i:
        return print("ID không được để trống.")
    ch = doc()
    ds = ch.setdefault("nguoiXem", {})
    cu = tim(ds, i)
    if doi and not cu:
        return print(f"Không có ID '{i}'.")
    if not doi and cu:
        return print(f"ID '{cu}' đã có. Dùng 'đổi mật khẩu' nếu muốn cấp mật khẩu mới.")
    mk = (mk or "").strip() or tao_mat_khau()
    if len(mk) < 6:
        return print("Mật khẩu phải có ít nhất 6 ký tự.")
    ds[cu or i] = mk
    ghi(ch)
    print(f"\n  ID:        {cu or i}\n  Mật khẩu:  {mk}\n")
    print("Gửi ID + mật khẩu này cho người xem qua kênh riêng (tin nhắn riêng, không gửi chung với file).")
    print("Nhớ chạy cập nhật để file có khóa nhận người này.")


def xoa(i):
    ch = doc()
    ds = ch.get("nguoiXem", {})
    cu = tim(ds, i)
    if not cu:
        return print(f"Không có ID '{i}'.")
    del ds[cu]
    if not ds:
        ch.pop("nguoiXem", None)
        print("Danh sách trống: lần cập nhật tới file HTML/PDF sẽ KHÔNG còn khóa.")
    ghi(ch)
    print(f"Đã xóa '{cu}'. Từ lần cập nhật tới, người này không mở được file mới (file cũ đã gửi thì vẫn mở được).")


def danh_sach():
    ch = doc()
    ds = ch.get("nguoiXem", {})
    if not ds:
        return print("Chưa có người xem nào: file HTML/PDF đang KHÔNG khóa.")
    print(f"{len(ds)} người xem (mở file HTML):")
    for i, mk in ds.items():
        print(f"  {i:<20} {mk}")
    if ch.get("matKhauPdf"):
        print()
        print(f"Mật khẩu PDF chung (mọi người): {ch['matKhauPdf']}")
    else:
        print()
        print("Chưa có mật khẩu PDF chung: mỗi người nhận một PDF riêng (mật khẩu = mật khẩu của họ).")


def mat_khau_pdf(mk=None):
    ch = doc()
    mk = (mk or "").strip() or tao_mat_khau()
    if len(mk) < 6:
        return print("Mật khẩu phải có ít nhất 6 ký tự.")
    ch["matKhauPdf"] = mk
    ghi(ch)
    print(f"\n  Mật khẩu PDF chung:  {mk}\n")
    print("Gửi mật khẩu này cho người xem qua tin nhắn riêng. Nhớ chạy cập nhật để PDF mới dùng mật khẩu này.")


def menu():
    print("=== NGƯỜI XEM DASHBOARD ===\n")
    danh_sach()  # mở lên là thấy ngay danh sách + mật khẩu
    while True:
        print("\n1. Danh sách  2. Thêm người  3. Đổi mật khẩu  4. Xóa người  5. Mật khẩu PDF chung  0. Thoát")
        try:
            c = input("Chọn số rồi bấm Enter: ").strip().lstrip("﻿")
        except (EOFError, KeyboardInterrupt):
            return
        if c == "1":
            danh_sach()
        elif c in ("2", "3"):
            i = input("ID: ")
            mk = input("Mật khẩu (Enter để tự tạo): ")
            them(i, mk, doi=c == "3")
        elif c == "4":
            xoa(input("ID cần xóa: "))
        elif c == "5":
            mat_khau_pdf(input("Mật khẩu PDF chung mới (Enter để tự tạo): "))
        elif c == "0":
            return
        elif c:
            print("Chỉ chọn 0 đến 5.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if not os.path.exists(FILE_CAU_HINH):
        raise SystemExit("Chưa có cau-hinh.json (copy từ cau-hinh.example.json).")
    a = sys.argv[1:]
    if not a:
        return menu()
    lenh, thamso = a[0], a[1:]
    if lenh == "ds":
        danh_sach()
    elif lenh in ("them", "doi") and thamso:
        them(thamso[0], thamso[1] if len(thamso) > 1 else None, doi=lenh == "doi")
    elif lenh == "pdf":
        mat_khau_pdf(thamso[0] if thamso else None)
    elif lenh == "xoa" and thamso:
        xoa(thamso[0])
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
