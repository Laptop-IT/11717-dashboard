"""
Khóa dashboard bằng ID + mật khẩu riêng cho từng người xem.

- HTML: số liệu được nén rồi MÃ HÓA (AES-256-GCM). Mở file phải nhập đúng ID + mật khẩu
  thì trình duyệt mới giải mã được. Không có mật khẩu thì trong file chỉ là chuỗi vô nghĩa.
  Mỗi người có một "chìa" riêng (khóa dữ liệu được bọc bằng mật khẩu của họ qua PBKDF2).
- PDF: mỗi người một file PDF riêng, khóa bằng mật khẩu của chính người đó (AES-256).

Danh sách người xem nằm trong cau-hinh.json, mục "nguoiXem": {"ID": "mật khẩu", ...}.
"""

import base64
import gzip
import hashlib
import json
import os
import re
import secrets

try:  # chạy bằng "python -I" thì thư viện cài với --user bị bỏ qua: thêm lại thư mục đó
    import cryptography  # noqa: F401
except ImportError:
    import site
    import sys
    sys.path.append(site.getusersitepackages())

SO_VONG_LAP = 310_000  # PBKDF2-SHA256, theo khuyến nghị OWASP
THE_DU_LIEU = re.compile(r'<script id="du-lieu" type="application/json">(.*?)</script>', re.S)
THE_MA_CHINH = '<script id="du-lieu" type="application/json">null</script>\n\n<script>\n'


def _b64(b):
    return base64.b64encode(b).decode("ascii")


def chuan_hoa_id(i):
    return str(i).strip().casefold()


def kiem_tra_danh_sach(nguoi_xem):
    """Trả về dict {ID: mật khẩu} hợp lệ, báo lỗi nếu cấu hình sai."""
    if not isinstance(nguoi_xem, dict) or not nguoi_xem:
        raise ValueError("cau-hinh.json: 'nguoiXem' phải có dạng {\"ID\": \"mật khẩu\", ...}")
    da_co = set()
    for i, mk in nguoi_xem.items():
        if not str(i).strip():
            raise ValueError("cau-hinh.json: có ID người xem để trống")
        if not isinstance(mk, str) or len(mk) < 6:
            raise ValueError(f"cau-hinh.json: mật khẩu của '{i}' phải có ít nhất 6 ký tự")
        if chuan_hoa_id(i) in da_co:
            raise ValueError(f"cau-hinh.json: ID '{i}' bị trùng (không phân biệt hoa/thường)")
        da_co.add(chuan_hoa_id(i))
    return nguoi_xem


def khoa_html(html, nguoi_xem):
    """Từ HTML đầy đủ số liệu, tạo bản HTML đã khóa theo danh sách người xem."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    m = THE_DU_LIEU.search(html)
    if not m or m.group(1).strip() == "null":
        raise ValueError("Không tìm thấy số liệu trong HTML để khóa")
    du_lieu = m.group(1).replace("<\\/", "</").encode("utf-8")

    khoa = AESGCM.generate_key(bit_length=256)
    iv = secrets.token_bytes(12)
    ma_hoa = AESGCM(khoa).encrypt(iv, gzip.compress(du_lieu, 9), None)

    muoi_id = secrets.token_bytes(16)
    ds = []
    for i, mk in nguoi_xem.items():
        muoi = secrets.token_bytes(16)
        kek = hashlib.pbkdf2_hmac("sha256", mk.encode("utf-8"), muoi, SO_VONG_LAP, 32)
        h = hashlib.sha256(muoi_id + chuan_hoa_id(i).encode("utf-8")).hexdigest()
        iv_k = secrets.token_bytes(12)
        ds.append({"h": h, "s": _b64(muoi), "iv": _b64(iv_k),
                   "k": _b64(AESGCM(kek).encrypt(iv_k, khoa, h.encode("ascii")))})
    secrets.SystemRandom().shuffle(ds)  # không lộ thứ tự thêm người

    goi = json.dumps({"v": 1, "vong": SO_VONG_LAP, "sid": _b64(muoi_id), "ds": ds,
                      "iv": _b64(iv), "d": _b64(ma_hoa)}, separators=(",", ":"))

    # Thay số liệu rõ bằng gói đã mã hóa, tạm "đóng băng" mã chính cho tới khi đăng nhập
    html = html[:m.start()] + '<script id="du-lieu" type="application/json">null</script>' + html[m.end():]
    if THE_MA_CHINH not in html:
        raise ValueError("Mẫu HTML đã đổi cấu trúc, không chèn được màn hình đăng nhập")
    html = html.replace(THE_MA_CHINH, (
        '<script id="du-lieu" type="application/json">null</script>\n'
        f'<script id="du-lieu-khoa" type="application/json">{goi}</script>\n'
        f'{MAN_HINH_DANG_NHAP}\n'
        '<script type="text/plain" id="ma-chinh">\n'), 1)
    return html


def khoa_pdf(file_vao, file_ra, mat_khau):
    from pypdf import PdfReader, PdfWriter

    w = PdfWriter(clone_from=PdfReader(file_vao))
    w.encrypt(user_password=mat_khau, owner_password=secrets.token_urlsafe(24), algorithm="AES-256")
    tam = file_ra + ".tam"
    with open(tam, "wb") as f:
        w.write(f)
    os.replace(tam, file_ra)


def ten_file_an_toan(i):
    return re.sub(r'[\\/:*?"<>|\s]+', "_", str(i).strip()) or "nguoi-xem"


MAN_HINH_DANG_NHAP = r"""<style>
#dang-nhap{position:fixed;inset:0;z-index:9999;display:grid;place-items:center;padding:16px;background:var(--bg,#f6f7f9);font-family:inherit}
#dang-nhap form{width:100%;max-width:360px;background:var(--surface,#fff);border:1px solid var(--border,#e3e5e8);border-radius:14px;padding:28px 24px;box-shadow:0 8px 30px rgba(0,0,0,.08);display:flex;flex-direction:column;gap:14px}
#dang-nhap h1{font-size:18px;margin:0;color:var(--ink,#111)}
#dang-nhap p{margin:0;font-size:13px;color:var(--ink-2,#555)}
#dang-nhap label{display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:550;color:var(--ink,#111)}
#dang-nhap input{height:40px;border:1px solid var(--border,#d6d9de);border-radius:8px;padding:0 12px;font:inherit;font-size:15px;background:var(--surface,#fff);color:var(--ink,#111)}
#dang-nhap button{height:42px;border:0;border-radius:8px;background:var(--accent,#2563eb);color:#fff;font:inherit;font-size:15px;font-weight:600;cursor:pointer}
#dang-nhap button:disabled{opacity:.6;cursor:progress}
#dn-loi{color:#dc2626!important;min-height:18px}
</style>
<div id="dang-nhap">
  <form id="dn-form" autocomplete="on">
    <h1>Ngành Hàng Laptop-IT</h1>
    <p>Báo cáo nội bộ. Nhập ID và mật khẩu được cấp để xem.</p>
    <label>ID<input id="dn-id" name="username" autocomplete="username" autocapitalize="none" spellcheck="false" required></label>
    <label>Mật khẩu<input id="dn-mk" name="password" type="password" autocomplete="current-password" required></label>
    <p id="dn-loi" role="alert"></p>
    <button id="dn-nut" type="submit">Mở báo cáo</button>
  </form>
</div>
<script>
(function () {
  var G = JSON.parse(document.getElementById('du-lieu-khoa').textContent);
  var $ = function (i) { return document.getElementById(i); };
  var enc = new TextEncoder();
  function b(s) { var x = atob(s), u = new Uint8Array(x.length); for (var i = 0; i < x.length; i++) u[i] = x.charCodeAt(i); return u; }
  function hex(buf) { return Array.prototype.map.call(new Uint8Array(buf), function (v) { return ('0' + v.toString(16)).slice(-2); }).join(''); }
  function loi(t) { $('dn-loi').textContent = t; $('dn-nut').disabled = false; $('dn-nut').textContent = 'Mở báo cáo'; }
  if (!window.crypto || !crypto.subtle || !window.DecompressionStream) {
    loi('Trình duyệt này không mở được báo cáo có khóa. Hãy mở bằng Chrome hoặc Edge bản mới.');
    $('dn-nut').disabled = true;
  }
  try { var cu = localStorage.getItem('dn-id'); if (cu) { $('dn-id').value = cu; } } catch (e) {}
  ($('dn-id').value ? $('dn-mk') : $('dn-id')).focus();
  $('dn-form').addEventListener('submit', function (ev) {
    ev.preventDefault();
    var id = $('dn-id').value.trim().toLowerCase(), mk = $('dn-mk').value;
    $('dn-nut').disabled = true; $('dn-nut').textContent = 'Đang mở…'; $('dn-loi').textContent = '';
    var sid = b(G.sid), idb = enc.encode(id), dau = new Uint8Array(sid.length + idb.length);
    dau.set(sid); dau.set(idb, sid.length);
    crypto.subtle.digest('SHA-256', dau).then(function (h) {
      h = hex(h);
      var c = G.ds.filter(function (x) { return x.h === h; })[0];
      if (!c) throw new Error('sai');
      return crypto.subtle.importKey('raw', enc.encode(mk), 'PBKDF2', false, ['deriveKey']).then(function (k) {
        return crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt: b(c.s), iterations: G.vong }, k, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
      }).then(function (kek) {
        return crypto.subtle.decrypt({ name: 'AES-GCM', iv: b(c.iv), additionalData: enc.encode(h) }, kek, b(c.k));
      });
    }).then(function (khoa) {
      return crypto.subtle.importKey('raw', khoa, 'AES-GCM', false, ['decrypt']);
    }).then(function (k) {
      return crypto.subtle.decrypt({ name: 'AES-GCM', iv: b(G.iv) }, k, b(G.d));
    }, function () { throw new Error('sai'); }).then(function (nen) {
      var s = new Blob([nen]).stream().pipeThrough(new DecompressionStream('gzip'));
      return new Response(s).text();
    }).then(function (json) {
      try { localStorage.setItem('dn-id', $('dn-id').value.trim()); } catch (e) {}
      document.getElementById('du-lieu').textContent = json;
      var m = document.createElement('script');
      m.textContent = document.getElementById('ma-chinh').textContent;
      document.body.appendChild(m);
      $('dang-nhap').remove();
    }).catch(function (e) {
      loi(e && e.message === 'sai' ? 'ID hoặc mật khẩu không đúng.' : 'Không mở được báo cáo: ' + (e && e.message || e));
      $('dn-mk').select();
    });
  });
})();
</script>"""
