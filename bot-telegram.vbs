' Chay bot Telegram "Hoi so" an (khong cua so). Chi mot ban chay mot luc; chay lai khi da chay thi tu thoat.
' Nhat ky: <thuMucKetQua>\chat\bot-telegram.log
Set sh = CreateObject("WScript.Shell")
goc = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = goc
sh.Run "pythonw -I """ & goc & "\scripts\bot_telegram.py""", 0, False
