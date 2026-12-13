"""
Ghép dữ liệu bán hàng theo năm từ các file tháng + danh mục, thay cho Power Query trong "Phân tích.xlsx"
(query "Số lượng bán"). Kết quả: 1 file YYYY.xlsx / năm, đúng 50 cột như file năm đang dùng.

Cách dùng:
  python -I scripts/ghep_du_lieu.py --cau-hinh cau-hinh.json            # ghi vào thuMucDuLieu
  python -I scripts/ghep_du_lieu.py --cau-hinh cau-hinh.json --ra D:/tam --nam 2026
  python -I scripts/ghep_du_lieu.py --cau-hinh cau-hinh.json --ghi-file-nam --bo-nho-tam <thư mục>
      chỉ ghi lại năm có nguồn đổi so với lần ghi trước (xu_ly_du_lieu.py gọi chạy nền sau mỗi lần cập nhật)

Dashboard (xu_ly_du_lieu.py) gọi ghep_mot_file trong bộ nhớ, không đọc file năm; file năm để mở bằng Excel
và cho doi_chieu.py đọc độc lập.

Tái tạo đúng Power Query, kể cả các điểm dễ sai:
  - Join trái NHÂN BẢN dòng khi bảng tra có mã trùng (ProductList, TTLT, Dòng sản phẩm, Online-Offline).
    Chỉ bảng Miền,vùng,tỉnh được bỏ trùng theo Mã chi nhánh (giữ dòng đầu).
  - Khóa bảng tra đổi sang chữ (số 487 → "487"); khóa bên file tháng giữ nguyên kiểu.
  - Thương hiệu trống vẫn giữ (chỉ loại đúng "Apple").
Khác Power Query (theo yêu cầu): lấy thêm dòng "2 - Đã sử dụng" thành ngành riêng: Ngành hàng = Nhóm hàng =
"Đã sử dụng" (Thương hiệu, cấu hình vẫn theo danh mục).
Chỉ ĐỌC file nguồn.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor

# Thư mục con trong thư mục "Cập nhật TSKB" (giống Folder.Files trong Power Query)
TM_THANG = "xxx"
TM_MIEN = "Miền,vùng,tỉnh"
TM_SAN_PHAM = "NSX,ngành hàng,nhóm hàng"
TM_TTLT = "TTLT"
TM_CHI_TIET = "Dòng sản phẩm"
TM_ONLINE = "Online-Offline"
TM_BANG_TRA = (TM_MIEN, TM_SAN_PHAM, TM_TTLT, TM_CHI_TIET, TM_ONLINE)
PHIEN_BAN_GHEP = 1  # tăng khi đổi cách ghép: bộ nhớ đệm dashboard và file năm đều làm lại

# Trong thư mục bộ nhớ tạm của dashboard (_bo-nho-tam)
FILE_DANG_GHI = "dang-ghi-file-nam.json"   # khóa: có tiến trình đang ghi file năm
FILE_TRANG_THAI = "file-nam.json"          # dấu vân tay nguồn của từng file năm đã ghi + kết quả lần ghi cuối
# Trong thuMucDuLieu: bản sao các file năm do Power Query làm, cất MỘT lần trước lần ghi đè đầu tiên
THU_MUC_SAO_LUU = "_sao-luu-truoc-ghep"
KHOA_CU_GIAY = 4 * 3600  # khóa cũ hơn thế coi như bỏ dở (máy tắt giữa chừng)

COT_GOC = ["Mã sản phẩm", "Tên sản phẩm", "Tên sản phẩm của hãng", "VAT", "% VAT", "IMEI", "Trạng thái sản phẩm",
           "Ngày xuất", "Số lượng", "Giá vốn", "Giá bán", "Giá niêm yết", "Giá chuẩn", "Hình thức xuất",
           "Mã yêu cầu xuất", "Tên khách hàng", "Kho tạo", "Kho xuất", "Giá nhập mua", "Ngày nhận hàng", "Nhà cung cấp"]
COT_CHI_TIET = ["PHÂN KHÚC", "DÒNG SẢN PHẨM", "CHIP", "GEN", "CORE", "RAM", "Ổ CỨNG", "SIZE", "CARD", "SẢN PHẨM",
                "CON/COM", "AI"]
TIEU_DE = (COT_GOC + ["MÃ KHO", "Vùng", "Tỉnh/TP", "Khu vực trên BCNB", "Ngành hàng", "Nhóm hàng", "Thương hiệu",
                      "TTLT.NHÓM SIÊU THỊ", "CHI TIẾT.PHÂN KHÚC"] + COT_CHI_TIET[1:-1]
           + ["CHI TIẾT.AI", "Online offline.Online/Offline", "DOANH THU CUỐI", "MỐC", "DAY", "MONTH", "TUẦN", "THỨ",
              "Mã kho tạo", "YEAR"])
TRANG_THAI_MOI = {"1 - Mới", "8 - Mới (Giảm giá)"}
TRANG_THAI_DSD = {"2 - Đã sử dụng"}
NGANH_DSD = "Đã sử dụng"
# Tên thứ đúng như Windows (vi-VN) trả cho Power Query: dấu thanh viết TÁCH (ư + dấu sắc rời), không phải NFC
THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm",
       "Thứ Sáu", "Thứ Bảy", "Chủ Nh\xe2̣t"]
I = {c: i for i, c in enumerate(COT_GOC)}


def in_ra(*a):
    print(*a, flush=True)


def cac_file(thu_muc):
    return sorted(os.path.join(thu_muc, f) for f in os.listdir(thu_muc)
                  if f.lower().endswith((".xlsx", ".xlsm")) and not f.startswith("~$"))


def cac_file_thang(tskb):
    """File tháng MMYYYY.xlsx theo thứ tự thời gian."""
    return sorted(cac_file(os.path.join(tskb, TM_THANG)),
                  key=lambda f: (os.path.basename(f)[-9:-5], os.path.basename(f)[-11:-9], f))


def nam_cua_file(files):
    """Các năm cần lấy = năm trong tên file tháng (dòng năm khác trong file bị bỏ, như Power Query)."""
    return sorted({int(os.path.basename(f)[-9:-5]) for f in files if os.path.basename(f)[-9:-5].isdigit()})


def khoa_nguon(duong_dan):
    st = os.stat(duong_dan)
    return [os.path.basename(duong_dan), st.st_size, int(st.st_mtime)]


def _bam(obj):
    return hashlib.sha1(json.dumps(obj, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def van_tay_bang_tra(tskb):
    """Tên + kích thước + giờ sửa của mọi file trong 5 thư mục bảng tra: đổi bất kỳ file nào là ghép lại hết."""
    return _bam([PHIEN_BAN_GHEP] + [[t] + khoa_nguon(f) for t in TM_BANG_TRA for f in cac_file(os.path.join(tskb, t))])


def van_tay_nam(vt_bang_tra, nguon):
    """nguon: [(khoa_nguon file tháng, [năm có dòng trong file])] → {"năm": dấu vân tay nguồn của file năm đó}."""
    cac_nam = sorted({n for _, ds in nguon for n in ds})
    return {str(n): _bam([vt_bang_tra, sorted(k for k, ds in nguon if n in ds)]) for n in cac_nam}


def cac_sheet(duong_dan):
    """Mỗi sheet → danh sách dòng (tuple). Bỏ dòng trống hoàn toàn."""
    import openpyxl
    wb = openpyxl.load_workbook(duong_dan, read_only=True, data_only=True)
    try:
        return [[r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)] for ws in wb.worksheets]
    finally:
        wb.close()


def chu(v):
    """Như 'type text' của Power Query: số nguyên 487 / 487.0 → "487"."""
    if v is None or isinstance(v, str):
        return v
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def ngay(v):
    if isinstance(v, dt.datetime):
        return dt.datetime(v.year, v.month, v.day)
    if isinstance(v, dt.date):
        return dt.datetime(v.year, v.month, v.day)
    return v  # trống (hoặc dạng lạ: để nguyên, sẽ báo trong thống kê)


def ngay_gio(v):
    if isinstance(v, dt.datetime):
        return v
    return ngay(v)


def trim(v):
    return v.strip() if isinstance(v, str) else v


def truoc(v, dau):
    """Text.BeforeDelimiter: không có dấu thì giữ cả chuỗi."""
    if v is None:
        return None
    v = chu(v)
    i = v.find(dau)
    return v if i < 0 else v[:i]


def bang_tra(dong, khoa, lay, khoa_chu=True):
    """dong[0] là tiêu đề. Trả về {khóa: [giá trị...]} giữ MỌI dòng trùng (như join trái của Power Query)."""
    td = [chu(h) for h in dong[0]]
    vt = {}
    for i, h in enumerate(td):
        vt.setdefault(h, i)
    thieu = [c for c in [khoa] + lay if c not in vt]
    if thieu:
        raise ValueError(f"Thiếu cột {thieu}")
    ik, il = vt[khoa], [vt[c] for c in lay]
    kq = {}
    for r in dong[1:]:
        r = tuple(r) + (None,) * (len(td) - len(r))
        k = chu(r[ik]) if khoa_chu else r[ik]
        kq.setdefault(k, []).append(tuple(r[i] for i in il))
    return kq


def noi_sheet(thu_muc, so_cot=None):
    """Mọi sheet của mọi file nối liền rồi lấy dòng đầu làm tiêu đề (Table.Combine / Expand + PromoteHeaders)."""
    dong = [r[:so_cot] if so_cot else r for f in cac_file(thu_muc) for sh in cac_sheet(f) for r in sh]
    if not dong:
        raise FileNotFoundError(f"Không có dữ liệu trong {thu_muc}")
    return dong


def doc_danh_muc(tskb):
    p = lambda t: os.path.join(tskb, t)  # noqa: E731
    mien = bang_tra(noi_sheet(p(TM_MIEN), 48), "Mã chi nhánh", ["Vùng", "Tỉnh/TP", "Khu vực trên BCNB"])
    mien = {k: v[:1] for k, v in mien.items()}  # Table.Distinct theo Mã chi nhánh
    sp = bang_tra(noi_sheet(p(TM_SAN_PHAM), 88), "Mã sản phẩm", ["Ngành hàng", "Nhóm hàng", "Thương hiệu"])
    ttlt = {}
    for f in cac_file(p(TM_TTLT)):  # TTLT: mỗi sheet tự lấy tiêu đề riêng
        for sh in cac_sheet(f):
            if sh:
                for k, v in bang_tra(sh, "Mã chi nhánh", ["NHÓM SIÊU THỊ"]).items():
                    ttlt.setdefault(k, []).extend(v)
    ct = bang_tra(noi_sheet(p(TM_CHI_TIET)), "Mã sản phẩm", COT_CHI_TIET)
    onl = bang_tra([tuple(chu(v) for v in r) for r in noi_sheet(p(TM_ONLINE), 2)], "Hình thức xuất", ["Online/Offline"])
    return {"mien": mien, "sp": sp, "ttlt": ttlt, "ct": ct, "onl": onl}


def ma_trung(dm):
    """Số mã có nhiều dòng trong từng bảng tra (gây nhân bản dòng khi ghép)."""
    return {t: sorted(str(k) for k, v in b.items() if len(v) > 1) for t, b in dm.items()}


_DM = {}
_RONG = {"mien": [(None,) * 3], "sp": [(None,) * 3], "ttlt": [(None,)], "ct": [(None,) * 12], "onl": [(None,)]}


def _khoi_tao(dm, hom_nay, cac_nam):
    _DM.update(dm=dm, hom_nay=hom_nay, cac_nam=cac_nam)


def ghep_mot_file(duong_dan):
    """Đọc 1 file tháng, ghép danh mục. Trả về ({năm: [dòng]}, thống kê)."""
    dm, hom_nay, cac_nam = _DM["dm"], _DM["hom_nay"], _DM["cac_nam"]
    tra = lambda b, k: dm[b].get(k) or _RONG[b]  # noqa: E731
    ra, tk = {}, {"dong_doc": 0, "ngay_la": 0}
    for sh in cac_sheet(duong_dan):
        if not sh:
            continue
        vt = {}
        for i, h in enumerate(sh[0]):
            vt.setdefault(chu(h), i)
        idx = [vt.get(c) for c in COT_GOC]
        for r in sh[1:]:
            tk["dong_doc"] += 1
            g = [r[i] if i is not None and i < len(r) else None for i in idx]
            tt = g[I["Trạng thái sản phẩm"]]
            dsd = tt in TRANG_THAI_DSD
            if not dsd and tt not in TRANG_THAI_MOI:
                continue
            nx = g[I["Ngày xuất"]] = ngay_gio(g[I["Ngày xuất"]])  # giữ giờ cho số theo giờ; file năm vẫn ghi ngày (ghi_xlsx)
            g[I["Ngày nhận hàng"]] = ngay(g[I["Ngày nhận hàng"]])
            if nx is not None and not isinstance(nx, dt.datetime):
                tk["ngay_la"] += 1
                continue
            nam = nx.year if nx else None
            if nam not in cac_nam:
                continue
            g[1], g[2] = trim(g[1]), trim(g[2])
            ma_kho = truoc(g[I["Kho xuất"]], " -")
            ma_sp, ban, sl = g[0], g[I["Giá bán"]], g[I["Số lượng"]]
            doanh_thu = ban * sl if ban is not None and sl is not None else None
            if nx:
                d = nx.date()
                duoi = [doanh_thu, (hom_nay - d).days, d.day, d.month,
                        (d.timetuple().tm_yday - 1 + dt.date(d.year, 1, 1).weekday()) // 7 + 1, THU[d.weekday()]]
            else:
                duoi = [doanh_thu] + [None] * 5
            ma_kho_tao = truoc(g[I["Kho tạo"]], "-")
            duoi += [ma_kho_tao.strip() if ma_kho_tao is not None else None, nam]
            mien = tra("mien", ma_kho)[0]
            for sp in tra("sp", ma_sp):
                if sp[2] == "Apple":
                    continue
                if dsd:
                    sp = (NGANH_DSD, NGANH_DSD, sp[2])
                for tt in tra("ttlt", ma_kho):
                    for ct in tra("ct", ma_sp):
                        for onl in tra("onl", g[I["Hình thức xuất"]]):
                            ra.setdefault(nam, []).append(tuple(g) + (ma_kho,) + mien + sp + tt + ct + onl + tuple(duoi))
    return ra, tk


def doc_danh_muc_bao(tskb):
    bd = time.time()
    dm = doc_danh_muc(tskb)
    in_ra(f"  ✓ Danh mục: {', '.join(f'{k} {len(v):,} mã' for k, v in dm.items())} ({time.time() - bd:.0f} giây)")
    for t, ds in ma_trung(dm).items():
        if ds:
            in_ra(f"    ! {t}: {len(ds)} mã trùng (ghép sẽ nhân bản dòng như Power Query): {', '.join(ds[:8])}")
    return dm


def chay_song_song(ham, files, dm, cac_nam, so_tien_trinh=8):
    """ham(file tháng) chạy ở các tiến trình con đã nạp danh mục; trả (file, kết quả) theo đúng thứ tự files.
    ham phải là hàm cấp module (tiến trình con import lại được)."""
    with ProcessPoolExecutor(max(1, min(so_tien_trinh, len(files))), initializer=_khoi_tao,
                             initargs=(dm, dt.date.today(), set(cac_nam))) as ex:
        yield from zip(files, ex.map(ham, files))


def ghep(tskb, cac_nam, so_tien_trinh=8):
    """Trả về ({năm: [dòng]}, danh mục, {file tháng: [năm có dòng]}). cac_nam: tập năm cần lấy.
    Thứ tự dòng đúng như Power Query (file theo tên A→Z)."""
    bd = time.time()
    dm = doc_danh_muc_bao(tskb)
    files = cac_file(os.path.join(tskb, TM_THANG))
    kq, tong, nam_theo_file = {}, {"dong_doc": 0, "ngay_la": 0}, {}
    for f, (ra, tk) in chay_song_song(ghep_mot_file, files, dm, cac_nam, so_tien_trinh):
        nam_theo_file[f] = sorted(ra)
        for nam, ds in ra.items():
            kq.setdefault(nam, []).extend(ds)
        for k in tong:
            tong[k] += tk[k]
        in_ra(f"  ✓ {os.path.basename(f)}: {tk['dong_doc']:,} dòng đọc, {sum(map(len, ra.values())):,} dòng giữ")
    if tong["ngay_la"]:
        in_ra(f"  ! {tong['ngay_la']:,} dòng có Ngày xuất không phải ngày: đã bỏ")
    in_ra(f"  ✓ Ghép xong {tong['dong_doc']:,} dòng nguồn trong {time.time() - bd:.0f} giây")
    return kq, dm, nam_theo_file


def ghi_xlsx(duong_dan, dong):
    import openpyxl
    from openpyxl.cell import WriteOnlyCell
    tam = duong_dan + ".dang-ghi"  # KHÔNG có đuôi .xlsx: không nơi nào đọc nhầm file đang ghi dở
    wb = openpyxl.Workbook(write_only=True)
    ws = wb.create_sheet("Sheet1")
    ws.append(TIEU_DE)

    def chu_thuan(v):  # chuỗi bắt đầu bằng "=" (vd. tên khách "=]") phải ghi là chữ, không thành công thức
        c = WriteOnlyCell(ws, value=v)
        c.data_type = "s"
        return c

    i_nx = TIEU_DE.index("Ngày xuất")
    for r in dong:
        if isinstance(r[i_nx], dt.datetime):
            r = r[:i_nx] + (ngay(r[i_nx]),) + r[i_nx + 1:]
        if any(isinstance(v, str) and v[:1] == "=" for v in r):
            r = [chu_thuan(v) if isinstance(v, str) and v[:1] == "=" else v for v in r]
        ws.append(r)
    thu_lai(lambda: wb.save(tam))
    try:
        thu_lai(lambda: os.replace(tam, duong_dan))
    except PermissionError:
        raise PermissionError(f"Không ghi đè được {duong_dan}: hãy đóng file này trong Excel rồi cập nhật lại")


def thu_lai(viec, so_lan=5):
    """OneDrive đôi khi báo lỗi tạm "Invalid argument" / file đang bị giữ."""
    for lan in range(so_lan):
        try:
            return viec()
        except OSError:
            if lan == so_lan - 1:
                raise
            time.sleep(2)


# ---------------------------------------------------------------- ghi file năm (chạy nền sau khi cập nhật dashboard)

def _doc_json(duong_dan, mac_dinh):
    try:
        with open(duong_dan, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return mac_dinh


def _ghi_json(duong_dan, obj):
    tam = duong_dan + ".tam"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    thu_lai(lambda: os.replace(tam, duong_dan))


def con_song(pid):
    """Tiến trình pid còn chạy không."""
    if os.name != "nt":
        try:
            os.kill(int(pid), 0)
            return True
        except OSError:
            return False
    import ctypes
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        ma = ctypes.c_ulong()
        return bool(k32.GetExitCodeProcess(h, ctypes.byref(ma))) and ma.value == 259  # STILL_ACTIVE
    finally:
        k32.CloseHandle(h)


def dang_ghi_file_nam(bo_nho_tam):
    """{pid, batDau, nam} của lần ghi file năm đang chạy, hoặc None. Khóa bỏ dở (tiến trình đã chết) coi như không có."""
    tt = _doc_json(os.path.join(bo_nho_tam, FILE_DANG_GHI), None)
    if not tt or not con_song(tt.get("pid", 0)) or time.time() - tt.get("luc", 0) > KHOA_CU_GIAY:
        return None
    return tt


def ket_qua_ghi_file_nam(bo_nho_tam):
    """Kết quả lần ghi file năm gần nhất ({batDau, ketThuc, nam, thanhCong, loi}) hoặc None."""
    return _doc_json(os.path.join(bo_nho_tam, FILE_TRANG_THAI), {}).get("lanCuoi")


def cho_ghi_file_nam_xong(bo_nho_tam, toi_da_giay=3 * 3600, moi_giay=10):
    """Chờ lần ghi file năm đang chạy (nếu có) xong. True = không còn ai ghi."""
    het = time.time() + toi_da_giay
    while dang_ghi_file_nam(bo_nho_tam):
        if time.time() > het:
            return False
        time.sleep(moi_giay)
    return True


def nam_can_ghi(van_tay, thu_muc_ra, bo_nho_tam):
    """Năm có dấu vân tay nguồn khác lần ghi trước (hoặc chưa có file), trừ năm đang được ghi từ đúng nguồn đó."""
    da = _doc_json(os.path.join(bo_nho_tam, FILE_TRANG_THAI), {}).get("vanTay", {})
    dang = (dang_ghi_file_nam(bo_nho_tam) or {}).get("vanTay", {})
    return [int(n) for n, v in sorted(van_tay.items())
            if (da.get(n) != v or not os.path.exists(os.path.join(thu_muc_ra, f"{n}.xlsx"))) and dang.get(n) != v]


def _lay_khoa(bo_nho_tam):
    """Giữ khóa ghi file năm; có tiến trình khác đang ghi thì chờ nó xong (lần này ghi phần còn đổi)."""
    p = os.path.join(bo_nho_tam, FILE_DANG_GHI)
    while True:
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if dang_ghi_file_nam(bo_nho_tam):
                in_ra("  … đang có lần ghi file năm khác, chờ nó xong")
                cho_ghi_file_nam_xong(bo_nho_tam)
            else:
                thu_lai(lambda: os.remove(p))  # khóa bỏ dở
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "luc": time.time(),
                       "batDau": dt.datetime.now().isoformat(timespec="seconds"), "nam": []}, f)
        return p


def sao_luu_mot_lan(thu_muc_ra):
    """Trước lần ghi đè đầu tiên: chép các file YYYY.xlsx đang có vào _sao-luu-truoc-ghep (có thư mục rồi thì thôi).
    Trả về (thư mục, [file]) khi vừa sao lưu, None khi đã có từ trước."""
    dich = os.path.join(thu_muc_ra, THU_MUC_SAO_LUU)
    if os.path.isdir(dich):
        return None
    tam = dich + ".dang-chep"  # chép đủ hết mới đổi tên: có thư mục sao lưu là có đủ file
    os.makedirs(tam, exist_ok=True)
    ds = [f for f in sorted(os.listdir(thu_muc_ra)) if re.fullmatch(r"\d{4}\.xlsx", f)]
    for f in ds:
        thu_lai(lambda: shutil.copy2(os.path.join(thu_muc_ra, f), os.path.join(tam, f)))
    thu_lai(lambda: os.replace(tam, dich))
    return dich, ds


def ghi_file_nam(tskb, thu_muc_ra, bo_nho_tam, cac_nam=None):
    """Ghép lại rồi ghi các file năm có nguồn (file tháng / bảng tra) đổi so với lần ghi trước."""
    goc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.normcase(os.path.abspath(thu_muc_ra)).startswith(os.path.normcase(goc) + os.sep):
        raise SystemExit(f"DỪNG: '{thu_muc_ra}' nằm trong repo. Dữ liệu thật phải lưu ngoài repo.")
    os.makedirs(bo_nho_tam, exist_ok=True)
    p_khoa = _lay_khoa(bo_nho_tam)
    p_tt = os.path.join(bo_nho_tam, FILE_TRANG_THAI)
    lan = {"batDau": dt.datetime.now().isoformat(timespec="seconds"), "nam": [], "thanhCong": False}
    try:
        tt = _doc_json(p_tt, {})
        tt.setdefault("vanTay", {})
        files = cac_file(os.path.join(tskb, TM_THANG))
        truoc_khi_doc = {f: khoa_nguon(f) for f in files}  # lấy TRƯỚC khi đọc: nguồn đổi giữa chừng thì lần sau ghi lại
        vt_bt = van_tay_bang_tra(tskb)
        kq, _, nam_theo_file = ghep(tskb, cac_nam or nam_cua_file(files))
        vt = van_tay_nam(vt_bt, [(truoc_khi_doc[f], ds) for f, ds in nam_theo_file.items()])
        can = [n for n in sorted(kq) if tt["vanTay"].get(str(n)) != vt[str(n)]
               or not os.path.exists(os.path.join(thu_muc_ra, f"{n}.xlsx"))]
        lan["nam"] = can
        _ghi_json(p_khoa, {**_doc_json(p_khoa, {}), "nam": can, "vanTay": {str(n): vt[str(n)] for n in can}})
        if not can:
            in_ra("  ✓ File năm đã khớp nguồn: không cần ghi")
        elif sl := sao_luu_mot_lan(thu_muc_ra):
            in_ra(f"  ✓ Đã cất bản sao {', '.join(sl[1]) or '(chưa có file năm nào)'} vào {sl[0]}")
        for n in can:
            bd = time.time()
            ghi_xlsx(os.path.join(thu_muc_ra, f"{n}.xlsx"), kq.pop(n))
            tt["vanTay"][str(n)] = vt[str(n)]
            _ghi_json(p_tt, tt)  # ghi xong năm nào nhớ năm đó
            in_ra(f"  ✓ {n}.xlsx ({time.time() - bd:.0f} giây)")
        lan["thanhCong"] = True
    except BaseException as e:
        lan["loi"] = f"{type(e).__name__}: {e}"
        raise
    finally:
        lan["ketThuc"] = dt.datetime.now().isoformat(timespec="seconds")
        try:
            tt = _doc_json(p_tt, {})
            tt["lanCuoi"] = lan
            _ghi_json(p_tt, tt)
        finally:
            thu_lai(lambda: os.remove(p_khoa))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--cau-hinh", default="cau-hinh.json")
    ap.add_argument("--tskb", help="thư mục 'Cập nhật TSKB' (mặc định: thuMucTSKB trong cấu hình)")
    ap.add_argument("--ra", help="thư mục ghi YYYY.xlsx (mặc định: thuMucDuLieu trong cấu hình)")
    ap.add_argument("--nam", type=int, nargs="*", help="chỉ ghép các năm này (mặc định: mọi năm có file tháng)")
    ap.add_argument("--ghi-file-nam", action="store_true",
                    help="chỉ ghi lại năm có nguồn đổi so với lần ghi trước (dấu vân tay trong --bo-nho-tam)")
    ap.add_argument("--bo-nho-tam", help="thư mục _bo-nho-tam của dashboard (mặc định: thuMucKetQua/_bo-nho-tam)")
    a = ap.parse_args()
    ch = {}
    if os.path.exists(a.cau_hinh):
        with open(a.cau_hinh, encoding="utf-8") as f:
            ch = json.load(f)
    tskb, ra = a.tskb or ch.get("thuMucTSKB"), a.ra or ch.get("thuMucDuLieu")
    if not tskb or not ra:
        ap.error("Thiếu đường dẫn: cần thuMucTSKB và thuMucDuLieu trong cấu hình (hoặc --tskb / --ra)")
    goc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.abspath(ra).lower().startswith(goc.lower() + os.sep):
        raise SystemExit(f"DỪNG: '{ra}' nằm trong repo. Dữ liệu thật phải lưu ngoài repo.")
    if a.ghi_file_nam:
        bo_nho_tam = a.bo_nho_tam or (ch.get("thuMucKetQua") and os.path.join(ch["thuMucKetQua"], "_bo-nho-tam"))
        if not bo_nho_tam:
            ap.error("Thiếu --bo-nho-tam (hoặc thuMucKetQua trong cấu hình)")
        in_ra(f"=== Ghi file năm {dt.datetime.now().isoformat(timespec='seconds')} ===")
        bd = time.time()
        ghi_file_nam(tskb, ra, bo_nho_tam, a.nam)
        in_ra(f"=== Xong sau {time.time() - bd:.0f} giây ===")
        return
    kq, _, _ = ghep(tskb, a.nam or nam_cua_file(cac_file(os.path.join(tskb, TM_THANG))))
    os.makedirs(ra, exist_ok=True)
    for nam in sorted(kq):
        bd = time.time()
        ghi_xlsx(os.path.join(ra, f"{nam}.xlsx"), kq[nam])
        in_ra(f"  ✓ {nam}.xlsx: {len(kq[nam]):,} dòng ({time.time() - bd:.0f} giây)")


if __name__ == "__main__":
    main()
