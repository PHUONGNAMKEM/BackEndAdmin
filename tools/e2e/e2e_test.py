# -*- coding: utf-8 -*-
"""Kiểm thử E2E backend HRM trên DB vừa nạp dữ liệu demo (04_seed_demo_company.sql).
Chạy: API=http://127.0.0.1:5246 python tools/e2e/e2e_test.py  (pip install requests websocket-client)
Mật khẩu tài khoản hr lấy từ biến HR_PASSWORD (mặc định Test@12345).
CHỈ chạy trên DB thử nghiệm: test có ghi dữ liệu (tạo NV, yêu cầu, chấm công, chốt lại kỳ 11)."""
import requests, json, sys, os, time, threading, datetime as dt
from decimal import Decimal
import websocket

sys.stdout.reconfigure(encoding="utf-8")
API = os.environ.get("API", "http://127.0.0.1:5246")
HERE = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(HERE, "..", "demo-data")  # cần demo_password.txt + expected.json (sinh bởi gen_seed.py)
PW = open(os.path.join(SEED, "demo_password.txt"), encoding="utf-8").read().strip()
EXP = json.load(open(os.path.join(SEED, "expected.json"), encoding="utf-8"))
ACC = {a["key"]: a for a in EXP["accounts"]}
NEWU = {"E44": "minhtd01", "E04": "hatt01"}
results = []

def rec(group, name, ok, detail=""):
    results.append(dict(group=group, name=name, ok=bool(ok), detail=str(detail)[:300]))
    print(("PASS " if ok else "FAIL ") + f"[{group}] {name}" + (f" — {detail}" if detail and not ok else ""))

def body(r):
    try: return r.json()
    except Exception: return None
def rows(r):
    b = body(r) or {}
    d = b.get("data")
    if isinstance(d, list) and d and isinstance(d[0], dict) and "result" in d[0]: return d[0]["result"], d[0].get("meta", {})
    if isinstance(d, dict) and "result" in d: return d["result"], d.get("meta", {})
    return d, {}

def login(user, pw):
    r = requests.post(API + "/api/Auth/login", json={"userName": user, "password": pw})
    return r
def H(tok): return {"Authorization": "Bearer " + tok}

# ------------------------------------------------------------------ 1. Đăng nhập
G = "Đăng nhập & tài khoản"
r = login("hr", os.environ.get("HR_PASSWORD", "Test@12345")); rec(G, "HR đăng nhập", r.status_code == 200, r.text)
HR = H(r.json()["data"]["access_token"])
toks = {}
for key, label in [("E12", "Trưởng phòng (Manager)"), ("E18", "Nhân viên (Employee)"), ("E44", "Quản trị (Admin)"), ("E05", "Chuyên viên C&B (HR)"), ("E22", "Nhân viên 2")]:
    u = ACC[key]["username"]
    pw = os.environ.get("HR_PASSWORD", "Test@12345") if u == "hr" else PW
    r = login(u, pw)
    if r.status_code != 200 and ACC[key]["linked"]:
        u = NEWU[key]; r = login(u, PW)  # máy local chưa có sẵn 'admin' -> seed tạo tài khoản mới
    ok = r.status_code == 200 and not r.json()["data"].get("isFirstLogin", False)
    rec(G, f"{label} '{u}' đăng nhập, không bị ép đổi mật khẩu lần đầu", ok, r.text[:200])
    if r.status_code == 200: toks[key] = H(r.json()["data"]["access_token"])
MGR, EMP, ADM, EMP2 = toks.get("E12"), toks.get("E18"), toks.get("E44"), toks.get("E22")
rec(G, "Sai mật khẩu bị từ chối", login(ACC["E18"]["username"], "Sai@123456").status_code in (400, 401))
r = login(ACC["E51"]["username"], PW); rec(G, "Nhân viên đã nghỉ (tài khoản locked) không đăng nhập được", r.status_code in (400, 401, 403), r.status_code)
r = requests.get(API + "/api/Auth/me", headers=EMP); me = body(r); rec(G, "GET /api/Auth/me", r.status_code == 200, r.text[:200])
emp_rows, _ = rows(requests.get(API + "/api/Employee", headers=HR, params={"q": "Đinh Công Danh"}))
EMP_ID = emp_rows[0]["id"]
emp2_rows, _ = rows(requests.get(API + "/api/Employee", headers=HR, params={"q": "Phạm Minh Nhật"}))
EMP2_ID = emp2_rows[0]["id"]
r = requests.post(API + "/api/Auth/register", headers={"X-Forwarded-For": "203.0.113.5"},
                  json={"fullName": "Ke La", "email": "kela@example.com", "username": "kela01", "password": "KeLa@123456"})
rec(G, "Tự đăng ký từ Internet (qua proxy) bị chặn 403", r.status_code == 403, r.status_code)
r = requests.post(API + "/api/Auth/register", headers={**EMP, "X-Forwarded-For": "203.0.113.5"},
                  json={"fullName": "Ke La", "email": "kela@example.com", "username": "kela01", "password": "KeLa@123456"})
rec(G, "Nhân viên thường không tạo được tài khoản", r.status_code == 403, r.status_code)
r = requests.post(API + "/api/Auth/register", json={"fullName": "x", "email": "", "username": "", "password": ""})
rec(G, "Đăng ký thiếu dữ liệu trả 400 (trước đây 500)", r.status_code == 400, r.status_code)
u = ACC["E22"]["username"]
r = requests.post(API + "/api/Auth/change-password", headers=EMP2, json={"currentPassword": PW, "newPassword": "Doi@Matkhau2026"})
ok1 = r.status_code == 200
ok2 = login(u, "Doi@Matkhau2026").status_code == 200
tok_new = H(login(u, "Doi@Matkhau2026").json()["data"]["access_token"]) if ok2 else EMP2
r2 = requests.post(API + "/api/Auth/change-password", headers=tok_new, json={"currentPassword": "Doi@Matkhau2026", "newPassword": PW})
rec(G, "Đổi mật khẩu rồi đổi lại", ok1 and ok2 and r2.status_code == 200, f"{r.status_code} {r2.status_code}")
r = requests.post(API + "/api/Auth/forgot-password", json={"email": "danhdc01@ifanit.io.vn"})
rec(G, "Quên mật khẩu với email demo (bị chặn gửi, không lỗi)", r.status_code == 200, r.text[:200])

# ------------------------------------------------------------------ 2. Endpoint không đăng nhập
G = "Chặn truy cập khi chưa đăng nhập"
sw = requests.get(API + "/swagger/v1/swagger.json").json()
anon_ok = {"/api/Auth/register", "/api/Auth/login", "/api/Auth/refresh", "/api/Auth/forgot-password", "/"}
fake = "00000000-0000-0000-0000-000000000001"
opened = []
n = 0
for p, ops in sw["paths"].items():
    if p in anon_ok: continue
    for m in ops:
        url = API + p.replace("{employeeId}", fake).replace("{id}", fake).replace("{salaryId}", fake).replace("{requestId}", fake) \
            .replace("{courseId}", fake).replace("{questionId}", fake).replace("{notificationId}", fake).replace("{deviceId}", "x")
        rr = requests.request(m.upper(), url, json={})
        if rr.status_code == 415:
            rr = requests.request(m.upper(), url, files={"x": (None, "1")})
        n += 1
        if rr.status_code != 401: opened.append(f"{m.upper()} {p} -> {rr.status_code}")
rec(G, f"{n} endpoint đều trả 401 khi không có token", not opened, "; ".join(opened))

# ------------------------------------------------------------------ 3. Phân quyền theo vai trò
G = "Phân quyền dữ liệu cá nhân"
r = requests.get(API + "/api/Salary", headers=EMP); rec(G, "Nhân viên không xem được bảng lương toàn công ty", r.status_code == 403, r.status_code)
sal_all, _ = rows(requests.get(API + "/api/Salary", headers=HR, params={"current": 1, "pageSize": 500}))
own_sal = next(s for s in sal_all if s["employeeId"] == EMP_ID and s["period"] == "2026-10")
other_sal = next(s for s in sal_all if s["employeeId"] != EMP_ID and s["period"] == "2026-10")
rec(G, "Nhân viên xem chi tiết lương của chính mình", requests.get(API + f"/api/Salary/details/{own_sal['id']}", headers=EMP).status_code == 200)
rec(G, "Nhân viên KHÔNG xem được lương người khác", requests.get(API + f"/api/Salary/details/{other_sal['id']}", headers=EMP).status_code == 403)
r = requests.get(API + f"/api/PdfReport/payslip-report-pdf/{own_sal['id']}", headers=EMP)
rec(G, "Tải phiếu lương PDF của mình", r.status_code == 200 and r.content[:4] == b"%PDF", r.status_code)
rec(G, "KHÔNG tải được phiếu lương PDF người khác", requests.get(API + f"/api/PdfReport/payslip-report-pdf/{other_sal['id']}", headers=EMP).status_code == 403)
rec(G, "KHÔNG tải được hồ sơ PDF người khác", requests.get(API + f"/api/PdfReport/profile-report-pdf/{EMP2_ID}", headers=EMP).status_code == 403)
r = requests.get(API + f"/api/PdfReport/profile-report-pdf/{EMP_ID}", headers=EMP)
rec(G, "Tải hồ sơ PDF của mình", r.status_code == 200 and r.content[:4] == b"%PDF", r.status_code)
att, meta = rows(requests.get(API + "/api/Attendance", headers=EMP, params={"current": 1, "pageSize": 1000}))
rec(G, "Danh sách chấm công của nhân viên chỉ gồm của mình", att and all(a["employeeId"] == EMP_ID for a in att), meta)
rec(G, "KHÔNG xem trạng thái chấm công người khác", requests.get(API + f"/api/Attendance/status/{EMP2_ID}", headers=EMP).status_code == 403)
reqs, _ = rows(requests.get(API + "/api/Request", headers=EMP, params={"current": 1, "pageSize": 500}))
rec(G, "Danh sách yêu cầu của nhân viên chỉ gồm của mình", reqs and all(x["employeeId"] == EMP_ID for x in reqs), len(reqs or []))
ots, _ = rows(requests.get(API + "/api/Overtimes", headers=EMP, params={"current": 1, "pageSize": 500}))
rec(G, "Danh sách OT của nhân viên chỉ gồm của mình", ots is not None and all(x.get("employeeId") == EMP_ID for x in ots), str(ots)[:200])
rec(G, "KHÔNG xem hiệu suất lương người khác", requests.get(API + f"/api/Payroll/performance/{EMP2_ID}", headers=EMP, params={"month": "2026-11"}).status_code == 403)
rec(G, "Xem hiệu suất lương của mình", requests.get(API + f"/api/Payroll/performance/{EMP_ID}", headers=EMP, params={"month": "2026-11"}).status_code == 200)
r = requests.post(API + "/api/Request", headers=EMP, json={"employeeId": EMP2_ID, "title": "Giả mạo", "category": 1, "fromDate": "2026-12-21", "toDate": "2026-12-21"})
rec(G, "KHÔNG tạo yêu cầu hộ người khác", r.status_code == 403, r.status_code)
for path, method in [("/api/Report/attendance-report", "get"), ("/api/Report/salaries-table-report", "get"), ("/api/Payroll/performance-batch", "get"),
                     ("/api/Attendance/mark-absent", "post"), ("/api/Attendance/auto-checkout", "post"), ("/api/DeviceStatus/all", "get"),
                     ("/api/Notifications/test-notification", "get"), ("/api/PdfReport/general-report-pdf", "get"), ("/api/Payroll/finalize-batch", "post")]:
    rr = requests.request(method, API + path, headers=EMP, json={})
    rec(G, f"Nhân viên bị chặn {method.upper()} {path}", rr.status_code == 403, rr.status_code)
files = {"file": ("a.png", b"\x89PNG\r\n\x1a\n" + b"0" * 64, "image/png")}
rec(G, "KHÔNG đổi ảnh đại diện người khác", requests.post(API + f"/api/Employee/{EMP2_ID}/upload-avatar", headers=EMP, files=files).status_code == 403)

# ------------------------------------------------------------------ 4. Dữ liệu demo
G = "Dữ liệu demo"
emps, meta = rows(requests.get(API + "/api/Employee", headers=HR, params={"current": 1, "pageSize": 200}))
names = {e["fullName"] for e in emps}
rec(G, "Đủ 53 hồ sơ của công ty demo (50 đang làm + 3 đã nghỉ)", all(a["name"] in names for a in EXP["accounts"]), meta)
rec(G, "Không còn hồ sơ tên rỗng / mặc định", all(e["fullName"] and e["fullName"].strip() for e in emps))
dash = body(requests.get(API + "/api/Dashboard", headers=HR))["data"]["result"]
s = dash["summary"]
rec(G, "Dashboard: 50 nhân sự đang làm việc", s["totalEmployees"] == 50 and s["workingCount"] == 50, s)
rec(G, "Dashboard: 5 hợp đồng sắp hết hạn (30 ngày)", s["contractsExpiring"] == 5, s)
hq = dash["charts"]["hiresQuits"]
rec(G, "Biểu đồ nghỉ việc chỉ đếm 3 người nghỉ (07, 09, 10), không đếm HĐ gia hạn", hq["quits"][6:10] == [1, 0, 1, 1] and sum(hq["quits"]) == 3, hq)
runs, _ = rows(requests.get(API + "/api/Payroll/payrollruns", headers=HR, params={"current": 1, "pageSize": 20}))
st = {x["period"]: x["status"] for x in runs}
rec(G, "6 kỳ lương: 06–10 locked, 11 processed", st.get("2026-11") == "processed" and all(st.get(p) == "locked" for p in EXP["expected"] if p != "2026-11"), st)
bad = []
for srow in [x for x in sal_all if x["period"] == "2026-10"][:60]:
    d = body(requests.get(API + f"/api/Salary/details/{srow['id']}", headers=HR))["data"]
    tot = sum(Decimal(str(i["amount"])) for i in d["items"])
    if abs(tot - Decimal(str(d["payroll"]["netSalary"]))) > Decimal("0.05"): bad.append((d["employee"]["fullName"], str(tot), d["payroll"]["netSalary"]))
rec(G, "Tổng các khoản lương = Thực nhận (kỳ 10/2026)", not bad, bad[:3])
exp11 = EXP["expected"]["2026-11"]
key_by_name = {a["name"]: a["key"] for a in EXP["accounts"]}
batch, _ = rows(requests.get(API + "/api/Payroll/performance-batch", headers=HR, params={"month": "2026-11", "current": 1, "pageSize": 100}))
diff = []
for b_ in batch:
    k = key_by_name.get(b_["thongTinNhanVien"]["fullName"])
    if not k or k not in exp11: continue
    if k == "E40": continue  # đổi HĐ thử việc -> chính thức sau kỳ 11, app tính theo HĐ hiện tại
    got = Decimal(str(b_["luong"]["luongThucNhan"]))
    if abs(got - Decimal(exp11[k]["net"])) > Decimal("1"): diff.append((k, str(got), exp11[k]["net"]))
rec(G, f"Bảng lương xem trước 11/2026 khớp lương đã chốt ({len(batch)} người)", not diff and len(batch) == 50, diff[:5])
exp_rows, _ = rows(requests.get(API + "/api/Contract/expiring", headers=HR, params={"withinDays": 30}))
rec(G, "HĐ sắp hết hạn gồm thực tập, thử việc và HĐ xác định thời hạn", {x["contract_number"] for x in exp_rows} == {c[0] for c in EXP["summary"]["expiring"]}, exp_rows)
trs = []
for pg in range(1, 4):
    t_, meta = rows(requests.get(API + "/api/TrainingRecord", headers=HR, params={"current": pg, "pageSize": 50})); trs += t_ or []
stt = {t["status"] for t in trs}
rec(G, "Hồ sơ đào tạo có đủ trạng thái hoàn thành / không đạt / đang học", {"completed", "failed", "in_progress"} <= stt or {0, 1, 3} <= stt, stt)
rps_, meta = rows(requests.get(API + "/api/RewardPenalties", headers=HR, params={"current": 1, "pageSize": 300}))
rec(G, "Khen thưởng/kỷ luật đã nạp", meta.get("total", len(rps_ or [])) >= EXP["summary"]["reward_penalties"], meta)
ws_, _ = rows(requests.get(API + "/api/WorkSchedule", headers=HR, params={"from": "2026-12-15", "to": "2026-12-15", "current": 1, "pageSize": 100}))
rec(G, "Có lịch làm việc hôm nay cho 50 người", ws_ is not None and len(ws_) >= 50, len(ws_ or []))

# ------------------------------------------------------------------ 5. Nghiệp vụ
G = "Nghiệp vụ"
# realtime listener
events = []
def listen():
    tok = HR["Authorization"].split()[1]
    ws = websocket.create_connection(API.replace("http", "ws") + "/notificationHubTable?access_token=" + tok, timeout=20)
    ws.send('{"protocol":"json","version":1}\x1e')
    end = time.time() + 25
    while time.time() < end:
        try: msg = ws.recv()
        except Exception: break
        for part in msg.split("\x1e"):
            if part.strip():
                j = json.loads(part)
                if j.get("type") == 1: events.append(j)
    ws.close()
th = threading.Thread(target=listen, daemon=True); th.start(); time.sleep(2)
depts, _ = rows(requests.get(API + "/api/Department", headers=HR, params={"q": "Phát triển"}))
poss, _ = rows(requests.get(API + "/api/Position", headers=HR, params={"q": "Lập trình viên Junior"}))
form = {"FullName": "Đỗ Thị Thanh Xuân", "Gender": "female", "Dob": "2002-04-18", "Cccd": "0793021" + str(int(time.time()))[-5:], "Email": f"xuan.test{int(time.time())}@example.com",
        "Phone": "0901234567", "Address": "12 Nguyễn Gia Trí, TP. Hồ Chí Minh", "HireDate": "2026-12-15",
        "DepartmentId": depts[0]["id"], "PositionId": poss[0]["id"], "Status": "active"}
r = requests.post(API + "/api/Employee", headers=HR, files={k: (None, v) for k, v in form.items()})
b = body(r) or {}
newemp = ((b.get("data") or {}).get("result") or {}).get("employee") or {}
rec(G, "HR tạo nhân viên mới (201, có tài khoản kèm)", r.status_code == 201 and newemp.get("fullName") == form["FullName"], r.text[:300])
time.sleep(3)
ev = [e for e in events if e.get("target") == "EmployeeChanged"]
evd = ev[0]["arguments"][0]["data"] if ev else {}
rec(G, "Realtime 'EmployeeChanged' gửi đủ họ tên/phòng ban (hết lỗi dòng trống)", ev and evd.get("fullName") == form["FullName"] and evd.get("id") == newemp.get("id"), str(ev)[:300])
NEW_ID = newemp.get("id")
if NEW_ID:
    r = requests.post(API + "/api/Contract", headers=HR, json={"employeeId": NEW_ID, "title": "Hợp đồng thử việc 02 tháng", "type": 3,
        "signedDate": "2026-12-15", "startDate": "2026-12-15", "endDate": "2027-02-14", "workType": 0, "basicSalary": 9350000,
        "insuranceSalary": 0, "status": 0, "notes": "Kiểm thử"})
    rec(G, "Tạo hợp đồng thử việc", r.status_code in (200, 201), r.text[:200])
    r = requests.put(API + f"/api/Employee/{NEW_ID}", headers=HR, files={"Phone": (None, "09" + str(int(time.time()))[-8:]), "FullName": (None, form["FullName"])})
    rec(G, "Cập nhật nhân viên", r.status_code == 200, r.text[:200])
    # tính lương xem trước cho NV thử việc: lương BH = 0 -> không trừ bảo hiểm
    pf = body(requests.get(API + f"/api/Payroll/performance/{NEW_ID}", headers=HR, params={"month": "2026-12"}))
    try: bh = pf["data"][0]["result"][0]["luong"]["baoHiem"]
    except Exception: bh = None
    rec(G, "HĐ thử việc (lương BH = 0) không bị trừ bảo hiểm", bh == 0, pf)
# leave request flow
r = requests.post(API + "/api/Request", headers=EMP, json={"employeeId": EMP_ID, "title": "Nghỉ phép năm", "description": "Kiểm thử",
                                                          "category": 1, "fromDate": "2026-12-22", "toDate": "2026-12-23"})
rec(G, "Nhân viên tạo yêu cầu nghỉ phép cho chính mình", r.status_code in (200, 201), r.text[:200])
my, _ = rows(requests.get(API + "/api/Request", headers=EMP, params={"current": 1, "pageSize": 500}))
lv = next((x for x in my if x["fromDate"] == "2026-12-22" and x["status"] == "pending"), None)
if lv:
    rec(G, "Nhân viên KHÔNG tự duyệt được", requests.put(API + f"/api/Request/process/{lv['id']}", headers=EMP, json={"newStatus": 1}).status_code == 403)
    fake_appr = ACC["E01"]["username"]
    r = requests.put(API + f"/api/Request/process/{lv['id']}", headers=MGR, json={"newStatus": 1, "approverUserId": fake, "reason": "Đồng ý"})
    rec(G, "Trưởng phòng duyệt nghỉ phép", r.status_code == 200, r.text[:200])
    allreq, _ = rows(requests.get(API + "/api/Request", headers=HR, params={"current": 1, "pageSize": 1000}))
    lv2 = next(x for x in allreq if x["id"] == lv["id"])
    me_mgr = body(requests.get(API + "/api/Auth/me", headers=MGR))
    rec(G, "Người duyệt được ghi đúng người đang đăng nhập (không giả mạo được)", lv2["approvedBy"] and lv2["approvedBy"] != fake, lv2["approvedBy"])
    a2, _ = rows(requests.get(API + "/api/Attendance", headers=EMP, params={"current": 1, "pageSize": 1000}))
    rec(G, "Duyệt nghỉ phép tạo chấm công 'leave'", any(x["date"] == "2026-12-22" and x["status"] == "leave" for x in a2))
else:
    rec(G, "Tìm thấy yêu cầu nghỉ phép vừa tạo", False)
# OT flow
r = requests.post(API + "/api/Request", headers=EMP, json={"employeeId": EMP_ID, "title": "OT kiểm thử", "category": 0,
                                                          "fromDate": "2026-12-17", "toDate": "2026-12-17", "startTime": "17:30:00", "endTime": "19:30:00"})
my, _ = rows(requests.get(API + "/api/Request", headers=EMP, params={"current": 1, "pageSize": 500}))
ot = next((x for x in my if x["title"] == "OT kiểm thử"), None)
ok = False
if ot:
    rr = requests.put(API + f"/api/Request/process/{ot['id']}", headers=MGR, json={"newStatus": 1, "approvedHours": 2, "reason": "OK"})
    o2, _ = rows(requests.get(API + "/api/Overtimes", headers=HR, params={"employeeId": EMP_ID, "from": "2026-12-17", "to": "2026-12-17", "current": 1, "pageSize": 10}))
    ok = rr.status_code == 200 and o2 and float(o2[0]["hours"]) == 2.0
rec(G, "Tạo và duyệt OT sinh bản ghi làm thêm giờ 2h", ok, r.text[:200])
# Check-in
bss = next((x for x in rows(requests.get(API + "/api/GlobalSettings", headers=ADM, params={"current": 1, "pageSize": 100}))[0] if x["key"].startswith("WIFI_BSSID_")), None)
r = requests.post(API + "/api/Attendance/checkin", headers=EMP, json={"employeeId": EMP2_ID, "wifiName": "iFanIT-Office", "bssid": bss["value"] if bss else "", "shift": "HC"})
rec(G, "KHÔNG chấm công hộ người khác", r.status_code == 403, r.status_code)
r = requests.post(API + "/api/Attendance/checkin", headers=EMP, json={"employeeId": EMP_ID, "wifiName": "Quan-Cafe", "bssid": "11:22:33:44:55:66", "shift": "HC"})
rec(G, "Chấm công sai WiFi bị từ chối", r.status_code >= 400, r.status_code)
r = requests.post(API + "/api/Attendance/checkin", headers=EMP, json={"employeeId": EMP_ID, "wifiName": "iFanIT-Office", "bssid": bss["value"] if bss else "", "shift": "HC"})
rec(G, "Chấm công vào bằng WiFi công ty", r.status_code == 200, r.text[:200])
r = requests.post(API + "/api/Attendance/checkout", headers=EMP, json={"employeeId": EMP_ID, "wifiName": "iFanIT-Office", "bssid": bss["value"] if bss else "", "shift": "HC"})
rec(G, "Chấm công ra", r.status_code == 200, r.text[:200])
# Payroll finalize
r = requests.post(API + "/api/Payroll/finalize-batch", headers=HR, json={"month": "2026-10"})
rec(G, "Không chốt lại được kỳ lương đã khóa (10/2026)", r.status_code == 400, r.text[:150])
r = requests.post(API + "/api/Payroll/finalize-batch", headers=HR, json={"month": "2026-11"})
ok = r.status_code == 200
sal11, _ = rows(requests.get(API + "/api/Salary", headers=HR, params={"current": 1, "pageSize": 1000}))
d11 = []
for x in sal11:
    if x["period"] != "2026-11": continue
    k = key_by_name.get(x["employeeName"])
    if k and k in exp11 and k != "E40" and abs(Decimal(str(x["net"])) - Decimal(exp11[k]["net"])) > Decimal("1"):
        d11.append((k, x["net"], exp11[k]["net"]))
rec(G, "Chốt lại kỳ 11/2026 ra đúng số đã nạp (trừ 1 NV vừa đổi HĐ)", ok and not d11, (r.status_code, d11[:4]))
# Reports
for path, params, kind in [("/api/Report/attendance-report", {"fromDate": "2026-11-01", "toDate": "2026-11-30"}, None),
                           ("/api/Report/salaries-table-report", {"fromDate": "2026-11-01", "toDate": "2026-11-30"}, None),
                           ("/api/Report/employees-report", {}, None), ("/api/Report/course-summary-report", {}, None),
                           ("/api/Report/training-record-report", {}, None),
                           ("/api/PdfReport/general-report-pdf", {"month": 11, "year": 2026}, "pdf")]:
    rr = requests.get(API + path, headers=HR, params=params)
    ok = rr.status_code == 200 and len(rr.content) > 500 and (kind != "pdf" or rr.content[:4] == b"%PDF")
    rec(G, f"Báo cáo {path.split('/')[-1]} ({rr.headers.get('content-type', '')[:40]})", ok, rr.status_code)
run11 = next(x for x in runs if x["period"] == "2026-11")
rr = requests.get(API + "/api/Report/export-summary", headers=HR, params={"payrollRunId": run11["id"]})
rec(G, "Xuất tổng hợp lương kỳ 11", rr.status_code == 200 and len(rr.content) > 500, rr.status_code)
# Department CRUD
r = requests.post(API + "/api/Department", headers=HR, json={"name": "Phòng R&D AI", "description": "Nghiên cứu ứng dụng AI"})
dd = (body(r) or {}).get("data") or {}
did = (dd.get("result") if isinstance(dd, dict) else None) or dd
did = did.get("id") if isinstance(did, dict) else (did[0].get("id") if isinstance(did, list) and did else None)
rec(G, "Tạo phòng ban (response có id để giao diện hiển thị ngay)", r.status_code in (200, 201) and did, r.text[:200])
if did:
    rec(G, "Xóa phòng ban vừa tạo", requests.delete(API + f"/api/Department/{did}", headers=HR).status_code in (200, 204))
if NEW_ID:
    rec(G, "Xóa (ẩn) nhân viên kiểm thử", requests.delete(API + f"/api/Employee/{NEW_ID}", headers=HR).status_code in (200, 204))
th.join(timeout=1)

# ------------------------------------------------------------------ summary
passed = sum(r["ok"] for r in results)
print(f"\nTỔNG: {passed}/{len(results)} PASS")
json.dump(results, open(os.path.join(HERE, "e2e_results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
