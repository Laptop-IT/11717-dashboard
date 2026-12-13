"""
Bot Telegram "Hỏi số" cho group đổ số Laptop + IT: thành viên tag bot (hoặc reply tin của bot) hỏi số bán hàng bằng
tiếng Việt, bot trả lời bằng số tổng hợp qua lõi hoi_so_lieu.py (cùng lõi khung chat trên dashboard, chỉ đọc).

Cấu hình NGOÀI repo: <thuMucKetQua>/chat/telegram.json (thuMucKetQua lấy từ cau-hinh.json; chưa có thì tự tạo mẫu):
  maBot          mã bot từ @BotFather (hoặc đặt biến môi trường BOT_11717_TELEGRAM, biến này được ưu tiên)
  nhomDuocPhep   chat_id các group được hỏi (mọi thành viên group đó được hỏi)
  nguoiDuocPhep  user_id được hỏi khi nhắn riêng với bot
  gioiHanMoiGio  số câu tối đa mỗi người mỗi giờ
  dungKhoaApi    false = gói Claude đang đăng nhập; true = khóa API (biến ANTHROPIC_API_KEY do người dùng tự đặt)
  model          model của lõi (mặc định sonnet)
Ngoài danh sách thì im lặng; riêng /id luôn trả chat_id + user_id để tự điền danh sách.
Nhật ký mỗi câu: <thuMucKetQua>/chat/bot-telegram-YYYY-MM.jsonl (thời gian, user_id, độ dài, giây, chi phí). Mã bot không bao giờ được ghi.

Chạy:  pythonw -I scripts/bot_telegram.py   (ẩn: bot-telegram.vbs). Chỉ một bản chạy một lúc.
"""

import collections
import ctypes
import datetime as dt
import html
import json
import logging
import os
import queue
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, "scripts"))
import hoi_so_lieu  # noqa: E402

BIEN_MA = "BOT_11717_TELEGRAM"
MAU_CAU_HINH = {"maBot": "", "nhomDuocPhep": [], "nguoiDuocPhep": [], "gioiHanMoiGio": 20,
                "dungKhoaApi": False, "model": hoi_so_lieu.MODEL}
TOI_DA_LUOT_NHO = 3        # số lượt hỏi–đáp trước gửi kèm khi reply hỏi tiếp
TOI_DA_CUOC = 500          # số cuộc reply giữ trong bộ nhớ
CAU_CU_GIAY = 30 * 60      # câu gửi lúc bot tắt (vd. đêm) quá 30 phút thì bỏ qua
TOI_DA_KY_TU = 4000        # Telegram giới hạn 4096 ký tự/tin

HUONG_DAN_CHUA_CO_MA = """Chưa có mã bot Telegram.
1. Mở Telegram, nhắn @BotFather lệnh /newbot, đặt tên → nhận mã dạng 123456:ABC...
2. Dán mã vào ô "maBot" trong file:
   {duong_dan}
   (hoặc đặt biến môi trường {bien})
3. Chạy lại bot."""

log = logging.getLogger("bot_telegram")


class AnMa(logging.Filter):
    """Lưới an toàn: thay mã bot bằng *** nếu lỡ lọt vào một dòng log."""

    def __init__(self, ma):
        super().__init__()
        self.ma = ma

    def filter(self, ban_ghi):
        if self.ma:
            ban_ghi.msg = str(ban_ghi.getMessage()).replace(self.ma, "***")
            ban_ghi.args = ()
        return True


def sang_html(van_ban):
    """Văn bản của lõi (có **đậm**) → HTML đơn giản Telegram nhận được."""
    s = html.escape(van_ban.strip(), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s, flags=re.S)
    return s if len(s) <= TOI_DA_KY_TU else s[:TOI_DA_KY_TU] + "…"


class Telegram:
    """Gọi Bot API bằng urllib. Lỗi chỉ ghi tên loại lỗi, không ghi URL (URL chứa mã)."""

    def __init__(self, ma):
        self.goc = f"https://api.telegram.org/bot{ma}/"

    def goi(self, phuong_thuc, du_lieu=None, han=30):
        yc = urllib.request.Request(self.goc + phuong_thuc, data=urllib.parse.urlencode(du_lieu or {}).encode())
        try:
            with urllib.request.urlopen(yc, timeout=han) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:  # 400/401/409/429: Telegram vẫn trả JSON có mô tả
            try:
                return json.loads(e.read().decode("utf-8"))
            except ValueError:
                return {"ok": False, "error_code": e.code, "description": f"HTTP {e.code}"}

    def gui(self, chat_id, van_ban, tra_loi_tin=None, lan=3):
        """Gửi HTML; Telegram chê HTML thì gửi văn bản thường. Trả message_id hoặc None."""
        du_lieu = {"chat_id": chat_id, "text": sang_html(van_ban), "parse_mode": "HTML",
                   "disable_web_page_preview": "true"}
        if tra_loi_tin:
            du_lieu.update(reply_to_message_id=tra_loi_tin, allow_sending_without_reply="true")
        for i in range(1, lan + 1):
            try:
                r = self.goi("sendMessage", du_lieu)
            except (OSError, ValueError) as e:
                log.warning(f"sendMessage lỗi mạng (lần {i}): {type(e).__name__}")
                time.sleep(3)
                continue
            if r.get("ok"):
                return r["result"]["message_id"]
            if r.get("error_code") == 400 and "parse_mode" in du_lieu:
                du_lieu.pop("parse_mode")
                du_lieu["text"] = van_ban.strip()[:TOI_DA_KY_TU]
                continue
            log.warning(f"sendMessage bị từ chối (lần {i}): {r.get('description')}")
            time.sleep(min(int((r.get("parameters") or {}).get("retry_after", 3)), 30))
        return None

    def dang_go(self, chat_id):
        try:
            self.goi("sendChatAction", {"chat_id": chat_id, "action": "typing"}, han=10)
        except (OSError, ValueError):
            pass


class Bot:
    """Logic xử lý tin, không phụ thuộc mạng: test thay `tg` và `hoi` bằng bản giả."""

    def __init__(self, cau_hinh, ten_bot, id_bot, tg, hoi, thu_muc_chat):
        self.ch = cau_hinh
        self.ten_bot = ten_bot.lower()
        self.id_bot = id_bot
        self.tg = tg
        self.hoi = hoi
        self.tm = thu_muc_chat
        self.nhom = {int(x) for x in cau_hinh.get("nhomDuocPhep") or []}
        self.nguoi = {int(x) for x in cau_hinh.get("nguoiDuocPhep") or []}
        self.gioi_han = int(cau_hinh.get("gioiHanMoiGio") or MAU_CAU_HINH["gioiHanMoiGio"])
        self.da_hoi = collections.defaultdict(collections.deque)   # user_id → thời điểm các câu trong 1 giờ qua
        self.cuoc = collections.OrderedDict()                      # (chat_id, message_id tin bot) → lượt trước
        self.hang_doi = queue.Queue()

    # ---- nhận tin ----
    def nhan(self, upd, bay_gio=None):
        """Xử lý một update. Câu hỏi hợp lệ được xếp hàng (trả True); còn lại trả lời ngay hoặc im lặng."""
        tin = upd.get("message")
        if not tin or not tin.get("text") or not tin.get("from"):
            return False
        bay_gio = bay_gio or time.time()
        chat, nguoi = tin["chat"], tin["from"]
        chat_id, user_id, nhom = chat["id"], nguoi["id"], chat.get("type") in ("group", "supergroup")
        chu = tin["text"].strip()
        lenh = chu.split()[0].lower() if chu.startswith("/") else ""
        if lenh in ("/id", f"/id@{self.ten_bot}"):
            self.tg.gui(chat_id, f"chat_id: {chat_id}\nuser_id: {user_id}", tin["message_id"])
            return False
        if not (chat_id in self.nhom if nhom else (chat.get("type") == "private" and user_id in self.nguoi)):
            return False
        tra_loi_bot = (tin.get("reply_to_message") or {}).get("from", {}).get("id") == self.id_bot
        if nhom and not (tra_loi_bot or self._co_tag(tin)):
            return False
        if bay_gio - tin.get("date", bay_gio) > CAU_CU_GIAY:
            log.info(f"Bỏ qua câu cũ của user {user_id} (gửi lúc bot tắt)")
            return False
        cau = re.sub(rf"@{re.escape(self.ten_bot)}\b", " ", chu, flags=re.I)
        if lenh:
            cau = cau.split(maxsplit=1)[1] if len(cau.split(maxsplit=1)) > 1 else ""
        cau = " ".join(cau.split())
        if not cau:
            self.tg.gui(chat_id, "Hỏi số bán hàng Laptop + IT, ví dụ: \"doanh thu tháng 11 so với cùng kỳ?\". "
                                 "Reply tin của bot để hỏi tiếp.", tin["message_id"])
            return False
        da = self.da_hoi[user_id]
        while da and bay_gio - da[0] >= 3600:
            da.popleft()
        if len(da) >= self.gioi_han:
            phut = int((3600 - (bay_gio - da[0])) // 60) + 1
            self.tg.gui(chat_id, f"Bạn đã hỏi {self.gioi_han} câu trong 1 giờ qua, thử lại sau khoảng {phut} phút.",
                        tin["message_id"])
            return False
        da.append(bay_gio)
        lich_su = self.cuoc.get((chat_id, tin["reply_to_message"]["message_id"]), []) if tra_loi_bot else []
        self.hang_doi.put({"chat_id": chat_id, "user_id": user_id, "message_id": tin["message_id"],
                           "cau": cau, "lich_su": lich_su})
        return True

    def _co_tag(self, tin):
        for e in tin.get("entities") or []:
            doan = tin["text"][e["offset"]:e["offset"] + e["length"]]
            if e["type"] == "mention" and doan.lower() == f"@{self.ten_bot}":
                return True
            if e["type"] == "text_mention" and (e.get("user") or {}).get("id") == self.id_bot:
                return True
            if e["type"] == "bot_command" and doan.lower().endswith(f"@{self.ten_bot}"):
                return True
        return False

    # ---- trả lời ----
    def tra_loi(self, viec):
        """Gọi lõi, gửi câu trả lời, nhớ lượt cho cuộc reply, ghi nhật ký."""
        dung = threading.Event()
        threading.Thread(target=self._giu_dang_go, args=(viec["chat_id"], dung), daemon=True).start()
        try:
            kq = self.hoi(viec["cau"], viec["lich_su"])
        finally:
            dung.set()
        van_ban = kq["traLoi"] if kq.get("ok") else f"Chưa trả lời được: {kq.get('loi', 'lỗi không rõ')}"
        mid = self.tg.gui(viec["chat_id"], van_ban, viec["message_id"])
        if mid and kq.get("ok"):
            self.cuoc[(viec["chat_id"], mid)] = (viec["lich_su"] + [{"hoi": viec["cau"], "traLoi": kq["traLoi"]}])[-TOI_DA_LUOT_NHO:]
            while len(self.cuoc) > TOI_DA_CUOC:
                self.cuoc.popitem(last=False)
        self._ghi(viec, kq, bool(mid))
        return kq

    def _giu_dang_go(self, chat_id, dung):
        while not dung.is_set():  # trạng thái "đang gõ" của Telegram chỉ kéo dài ~5 giây
            self.tg.dang_go(chat_id)
            dung.wait(4.5)

    def _ghi(self, viec, kq, da_gui):
        ban_ghi = {"luc": dt.datetime.now().isoformat(timespec="seconds"), "chatId": viec["chat_id"],
                   "userId": viec["user_id"], "doDaiHoi": len(viec["cau"]), "doDaiTraLoi": len(kq.get("traLoi") or ""),
                   "hoiTiep": bool(viec["lich_su"]), "ok": bool(kq.get("ok")), "daGui": da_gui,
                   "giay": kq.get("giay"), "chiPhiUsd": kq.get("chiPhiUsd"), "duong": kq.get("duong"),
                   "model": kq.get("model")}
        if not kq.get("ok"):
            ban_ghi["loi"] = str(kq.get("loi"))[:200]
        try:
            with open(os.path.join(self.tm, f"bot-telegram-{dt.date.today():%Y-%m}.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(ban_ghi, ensure_ascii=False) + "\n")
        except OSError:
            log.warning("Không ghi được nhật ký câu hỏi")

    def chay_hang_doi(self):
        while True:
            viec = self.hang_doi.get()
            try:
                self.tra_loi(viec)
            except Exception:  # một câu lỗi không được làm dừng hàng đợi
                log.exception("Lỗi khi trả lời")


# ---- khởi động ----
def doc_cau_hinh():
    """Trả (thư mục chat, đường dẫn telegram.json, cấu hình, mã bot). Chưa có file thì tạo mẫu."""
    with open(os.path.join(GOC, "cau-hinh.json"), encoding="utf-8") as f:
        tm = os.path.join(json.load(f)["thuMucKetQua"], "chat")
    os.makedirs(tm, exist_ok=True)
    duong_dan = os.path.join(tm, "telegram.json")
    if not os.path.exists(duong_dan):
        with open(duong_dan, "w", encoding="utf-8") as f:
            json.dump(MAU_CAU_HINH, f, ensure_ascii=False, indent=2)
    with open(duong_dan, encoding="utf-8") as f:
        ch = {**MAU_CAU_HINH, **json.load(f)}
    ma = (os.environ.get(BIEN_MA) or ch.get("maBot") or "").strip()
    return tm, duong_dan, ch, ma


def mot_ban_chay():
    """Mutex Windows: hai bot cùng đọc getUpdates sẽ giành tin của nhau (Telegram báo 409)."""
    ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\Bot11717Telegram")
    return ctypes.windll.kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS


def cho_mang(tg, phuong_thuc, du_lieu=None, han=30):
    """Gọi tới khi được (mạng chập chờn, máy vừa thức dậy): chờ tăng dần 5 → 60 giây. Mã sai thì thoát."""
    cho = 5
    while True:
        try:
            r = tg.goi(phuong_thuc, du_lieu, han)
        except (OSError, ValueError) as e:
            log.warning(f"{phuong_thuc} lỗi mạng: {type(e).__name__}, thử lại sau {cho} giây")
        else:
            if r.get("ok"):
                return r
            if r.get("error_code") in (401, 404):
                log.error("Telegram không nhận mã bot (sai hoặc đã bị thu hồi). Sửa maBot rồi chạy lại.")
                sys.exit(1)
            if r.get("error_code") == 409:  # chương trình khác (vd. bot Đổ số) đang nhận tin bằng cùng mã: không giành tin
                log.error("Mã bot này đang được chương trình khác nhận tin (Telegram báo 409). Dùng một bot riêng cho Hỏi số.")
                sys.exit(1)
            log.warning(f"{phuong_thuc} bị từ chối: {r.get('description')}, thử lại sau {cho} giây")
        time.sleep(cho)
        cho = min(cho * 2, 60)


def main():
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8")
    tm, duong_dan, ch, ma = doc_cau_hinh()
    logging.basicConfig(filename=os.path.join(tm, "bot-telegram.log"), level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")
    for h in logging.getLogger().handlers:
        h.addFilter(AnMa(ma))
    if not ma:
        thong_bao = HUONG_DAN_CHUA_CO_MA.format(duong_dan=duong_dan, bien=BIEN_MA)
        log.error(thong_bao)
        if sys.stdout:
            print(thong_bao)
        sys.exit(1)
    if not mot_ban_chay():
        sys.exit(0)
    sys.excepthook = lambda t, v, tb: log.critical("Lỗi làm bot dừng", exc_info=(t, v, tb))
    tg = Telegram(ma)
    toi = cho_mang(tg, "getMe")["result"]
    dung_api, model = bool(ch.get("dungKhoaApi")), ch.get("model") or hoi_so_lieu.MODEL
    thu_muc_ket_qua = os.path.dirname(tm)
    bot = Bot(ch, toi["username"], toi["id"], tg,
              lambda cau, ls: hoi_so_lieu.hoi(cau, thu_muc_ket_qua, ls, model=model, dung_api=dung_api), tm)
    if not bot.nhom and not bot.nguoi:
        log.warning("Danh sách nhomDuocPhep / nguoiDuocPhep đang trống: bot chỉ trả lời /id")
    threading.Thread(target=bot.chay_hang_doi, name="tra_loi", daemon=True).start()
    log.info(f"Bot @{toi['username']} chạy ({'khóa API' if dung_api else 'gói Claude'}, model {model}, "
             f"{len(bot.nhom)} group, {len(bot.nguoi)} người)")
    offset = None
    while True:
        # Telegram giữ kết nối 50 giây; chờ đọc 75 giây vì mạng có lúc trễ (cùng mốc bot Gạo đã đo).
        r = cho_mang(tg, "getUpdates", {"timeout": 50, "offset": offset or "", "allowed_updates": '["message"]'}, han=75)
        for upd in r.get("result", []):
            offset = upd["update_id"] + 1
            try:
                bot.nhan(upd)
            except Exception:  # một tin lạ không được làm chết cả bot
                log.exception("Lỗi xử lý tin nhắn")


if __name__ == "__main__":
    main()
