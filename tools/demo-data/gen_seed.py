# -*- coding: utf-8 -*-
"""
Sinh dữ liệu demo "công ty phần mềm ~50 nhân sự, 6 tháng" cho HRM.
Kết quả là SQL tĩnh, chạy lại luôn ra cùng một kết quả (tất định):
  <repo>/04_seed_demo_company.sql   (nạp dữ liệu, 1 transaction, có kiểm tra trùng)
  <repo>/05_remove_demo_company.sql (gỡ sạch dữ liệu demo)
  scratchpad/seed/expected.json     (số liệu kỳ vọng để test)
Dùng: python gen_seed.py <repo_dir>
"""
import sys, os, json, uuid, random, hashlib, hmac, base64, secrets, string, unicodedata
from datetime import date, datetime, time, timedelta
from decimal import Decimal, getcontext, ROUND_HALF_UP

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data import *  # noqa

getcontext().prec = 28
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = sys.argv[1] if len(sys.argv) > 1 else "."

W0, LAST, TODAY, SCHED_END = date(2026, 6, 1), date(2026, 12, 14), date(2026, 12, 15), date(2026, 12, 31)
HOLIDAYS = {date(2026, 9, 1): "Nghỉ lễ Quốc khánh 2/9", date(2026, 9, 2): "Nghỉ lễ Quốc khánh 2/9"}
SHIFT_START, SHIFT_END = time(8, 30), time(17, 30)
CHECKIN_TOL, EARLY_TOL, SEVERE_EARLY = 5, 5, 10
INS_CAP = 46_800_000
PERIODS = ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
NS = uuid.UUID("6f1c1a52-6f2b-4c8e-9a51-1f3d2e4b7c90")

def gid(*p): return str(uuid.uuid5(NS, ":".join(map(str, p))))
def R(*p):
    return random.Random(hashlib.sha256(":".join(map(str, p)).encode()).hexdigest())

# ------------------------------------------------------------------ helpers
def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year; m += 1
    import calendar
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))
def weekdays(a, b):
    d = a
    while d <= b:
        if d.weekday() < 5: yield d
        d += timedelta(days=1)
def month_end(y, m): return add_months(date(y, m, 1), 1) - timedelta(days=1)
def last_workday(y, m):
    d = month_end(y, m)
    while d.weekday() >= 5 or d in HOLIDAYS: d -= timedelta(days=1)
    return d
def strip_vn(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D").lower()
def tm(minutes_after_midnight_seconds):
    s = int(round(minutes_after_midnight_seconds))
    return time(s // 3600, (s % 3600) // 60, s % 60)
def secs(t): return t.hour * 3600 + t.minute * 60 + t.second
def dec2(x): return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
def cs_double_to_decimal(x): return Decimal(format(x, ".15g"))

# ------------------------------------------------------------------ SQL literals
def q(v):
    if v is None: return "NULL"
    if isinstance(v, SqlRaw): return v.s
    if isinstance(v, bool): return "1" if v else "0"
    if isinstance(v, (int, Decimal)): return str(v)
    if isinstance(v, datetime): return "'" + v.strftime("%Y-%m-%dT%H:%M:%S") + "'"
    if isinstance(v, date): return "'" + v.isoformat() + "'"
    if isinstance(v, time): return "'" + v.strftime("%H:%M:%S") + "'"
    return "N'" + str(v).replace("'", "''") + "'"
class SqlRaw:
    def __init__(self, s): self.s = s
def G(g): return SqlRaw("'" + g + "'")

out = []
def w(s=""): out.append(s)
def bulk(table, cols, rows, track=True, chunk=500):
    for i in range(0, len(rows), chunk):
        part = rows[i:i + chunk]
        w(f"INSERT INTO [{table}] ({', '.join('['+c+']' for c in cols)})")
        if track: w(f"OUTPUT N'{table}', inserted.[Id] INTO dbo.__DemoSeed(TableName, Id)")
        w("VALUES")
        w(",\n".join("(" + ", ".join(q(v) for v in r) + ")" for r in part) + ";")
    w()

# ------------------------------------------------------------------ password
pw_file = os.path.join(HERE, "demo_password.txt")
if os.path.exists(pw_file):
    DEMO_PW = open(pw_file, encoding="utf-8").read().strip()
else:
    rnd = secrets.SystemRandom()
    core = "".join(rnd.choice(string.ascii_letters + string.digits) for _ in range(11))
    DEMO_PW = "Ifn@" + core + rnd.choice("#$%&*") + str(rnd.randint(10, 99))
    open(pw_file, "w", encoding="utf-8").write(DEMO_PW + "\n")
def identity_v3_hash(password, username):
    salt = hmac.new(password.encode(), ("salt:" + username).encode(), hashlib.sha256).digest()[:16]
    sub = hashlib.pbkdf2_hmac("sha512", password.encode("utf-8"), salt, 100000, 32)
    blob = bytes([1]) + (2).to_bytes(4, "big") + (100000).to_bytes(4, "big") + (16).to_bytes(4, "big") + salt + sub
    return base64.b64encode(blob).decode()

# ------------------------------------------------------------------ employees
EMP = {e["key"]: e for e in E}
DEPT = {d[0]: dict(key=d[0], name=d[1], desc=d[2], head=d[3]) for d in DEPARTMENTS}
POS = {p[0]: dict(key=p[0], name=p[1], level=p[2]) for p in POSITIONS}
for d in DEPT.values(): d["var"] = "@D_" + d["key"]; d["id"] = gid("dept", d["key"])
for p in POS.values(): p["var"] = "@P_" + p["key"]; p["id"] = gid("pos", p["key"])

used_user, used_code = set(), set()
rng_all = R("codes")
for i, e in enumerate(E):
    parts = strip_vn(e["name"]).split()
    base = parts[-1] + "".join(p[0] for p in parts[:-1])
    n = 1
    while f"{base}{n:02d}" in used_user: n += 1
    e["new_username"] = f"{base}{n:02d}"; used_user.add(e["new_username"])
    while True:
        c = f"NV-{rng_all.randint(100000, 999999)}"
        if c not in used_code: used_code.add(c); break
    e["code"] = c
    e["email"] = f"{e['new_username']}@{EMAIL_DOMAIN}"
    r = R("person", e["key"])
    yy = e["dob"].year
    gdig = (0 if e["gender"] == "M" else 1) + (2 if yy >= 2000 else 0)
    e["cccd"] = f"{PROVINCE[e['home']]}{gdig}{yy % 100:02d}{r.randint(0, 999999):06d}"
    e["phone"] = r.choice(PHONE_PREFIX) + f"{r.randint(0, 9999999):07d}"
    st, ward = r.choice(STREETS)
    num = r.choice([f"{r.randint(5, 380)}", f"{r.randint(10, 250)}/{r.randint(2, 60)}", f"{r.randint(10, 150)}/{r.randint(2, 40)}/{r.randint(1, 15)}"])
    e["address"] = f"{num} {st}, {ward}, TP. Hồ Chí Minh"
    e["id"] = gid("emp", e["key"]); e["uid"] = gid("user", e["key"])
    if "link" in e:
        e["eref"] = SqlRaw("@E_" + e["link"]); e["uref"] = SqlRaw("@U_" + e["link"])
    else:
        e["eref"] = G(e["id"]); e["uref"] = G(e["uid"])
    e["start"] = max(e["hire"], W0)
    e["end"] = min(e.get("quit", SCHED_END), SCHED_END)
    e["att_end"] = min(e.get("quit", LAST), LAST)

CEO, COO, HRH = EMP["E01"], EMP["E03"], EMP["E04"]
def approver(e):
    head = EMP[DEPT[e["dept"]]["head"]]
    if head is e: return COO if e is CEO else CEO
    return head
def active_on(e, d): return e["hire"] <= d and ("quit" not in e or d <= e["quit"])

# ------------------------------------------------------------------ contracts
contracts = []
def mk_contract(e, ctype, start, end, basic, ins, status, title, notes, wt=None):
    contracts.append(dict(emp=e, type=ctype, start=start, end=end, basic=basic, ins=ins, status=status,
                          title=title, notes=notes, wt=wt or e.get("worktype", "fulltime")))
for e in E:
    hire, sal = e["hire"], e["salary"]
    ins = min(sal, INS_CAP)
    if "intern_end" in e:
        mk_contract(e, "Intern", hire, e["intern_end"], sal, Decimal(0), "active", "Hợp đồng thực tập",
                    "Thực tập sinh, hỗ trợ thực tập hằng tháng. Không tham gia BHXH bắt buộc.")
    elif hire >= W0:
        pend = add_months(hire, 2) - timedelta(days=1)
        psal = int(sal * 0.85) // 100_000 * 100_000
        mk_contract(e, "Probation", hire, pend, psal, Decimal(0), "active" if pend >= TODAY else "terminated",
                    "Hợp đồng thử việc 02 tháng", "Lương thử việc 85% lương chính thức.")
        if pend < TODAY:
            s2 = pend + timedelta(days=1)
            mk_contract(e, "FixedTerm", s2, add_months(s2, 24) - timedelta(days=1), sal, ins, "active",
                        "Hợp đồng lao động xác định thời hạn 24 tháng", "Ký sau khi đạt thử việc.")
    else:
        cstart = e.get("contract_start") or add_months(hire, 2)
        if hire.year <= 2022:
            mk_contract(e, "FT", cstart, None, sal, ins, "active", "Hợp đồng lao động không xác định thời hạn", None)
        else:
            fend = add_months(cstart, 36) - timedelta(days=1)
            if fend >= TODAY or ("quit" in e and fend >= e["quit"]):
                mk_contract(e, "FixedTerm", cstart, fend, sal, ins, "active", "Hợp đồng lao động xác định thời hạn 36 tháng", None)
            else:
                mk_contract(e, "FixedTerm", cstart, fend, sal, ins, "terminated", "Hợp đồng lao động xác định thời hạn 36 tháng",
                            "Hết hạn, đã ký tiếp HĐ không xác định thời hạn.")
                mk_contract(e, "FT", fend + timedelta(days=1), None, sal, ins, "active",
                            "Hợp đồng lao động không xác định thời hạn", "Ký tiếp sau khi hết HĐ xác định thời hạn.")
    if "quit" in e:
        c = [c for c in contracts if c["emp"] is e][-1]
        c["end"], c["status"] = e["quit"], "terminated"
        c["notes"] = f"Chấm dứt HĐLĐ theo đơn xin nghỉ việc, ngày làm việc cuối cùng {e['quit']:%d/%m/%Y}."
contracts.sort(key=lambda c: (c["start"], c["emp"]["key"]))
seq = {}
for c in contracts:
    y = c["start"].year; seq[y] = seq.get(y, 0) + 1
    suffix = {"Intern": "HĐTT", "Probation": "HĐTV"}.get(c["type"], "HĐLĐ")
    c["number"] = f"{seq[y]:03d}/{y}/{suffix}-IFN"
    c["id"] = gid("contract", c["number"])
    c["signed"] = c["start"] - timedelta(days=R("sign", c["number"]).randint(1, 6))
    if c["signed"] < c["emp"]["hire"] - timedelta(days=10): c["signed"] = c["start"]
    c["rep"] = (COO if c["emp"] is CEO else CEO)["uref"]
def contract_for_month(e, mend):
    cs = [c for c in contracts if c["emp"] is e and c["start"] <= mend]
    return cs[-1] if cs else None

# ------------------------------------------------------------------ requests (leave / OT / others)
requests, overtimes = [], []
leave_day = {}   # (key, date) -> note
pending_leave_day = {}
ot_day = {}      # (key, date) -> Decimal hours
def fmt_dt(x): return x.strftime("%d/%m/%Y %H:%M")
def approve_text(desc, who, at, reason):
    return (desc or "") + "\n--- " + f"[ĐƯỢC DUYỆT bởi {who['name']} vào {fmt_dt(at)}]: {reason}"
def reject_text(desc, who, at, reason):
    return (desc or "") + "\n--- " + f"[TỪ CHỐI bởi {who['name']} vào {fmt_dt(at)}]: {reason}"
def add_request(e, cat, title, desc, frm, to, st, et, status, created, appr=None, appr_at=None, reason=None):
    rid = gid("req", e["key"], cat, frm, title)
    if status == "approved": desc = approve_text(desc, appr, appr_at, reason or "Không có ghi chú thêm")
    if status == "rejected": desc = reject_text(desc, appr, appr_at, reason)
    requests.append(dict(id=rid, emp=e, cat=cat, title=title, desc=desc, frm=frm, to=to, st=st, et=et,
                         status=status, appr=appr, created=created))

# --- OT clusters
OT_PLAN = [
    ("Release ERP Lotus v2.0", [date(2026, 8, d) for d in (24, 25, 26, 27)], date(2026, 8, 28),
     ["E13", "E14", "E15", "E18", "E19", "E20", "E21", "E23", "E31", "E32", "E33"], ["E45", "E37"],
     {"DEV": "Hoàn thiện API đồng bộ tồn kho và xử lý lỗi UAT trước ngày phát hành.",
      "QA": "Chạy kiểm thử hồi quy toàn bộ module kho, bán hàng trước khi phát hành.",
      "OPS": "Triển khai bản phát hành lên môi trường production và theo dõi hệ thống.",
      "KD": "Trực hỗ trợ khách hàng trong buổi phát hành, tổng hợp phản hồi."}),
    ("Hotfix cổng thanh toán khách hàng", [date(2026, 10, 13), date(2026, 10, 14)], None,
     ["E15", "E18", "E45"], [],
     {"DEV": "Sửa lỗi đối soát giao dịch hoàn tiền một phần với cổng thanh toán.",
      "OPS": "Cập nhật cấu hình và triển khai hotfix ngoài giờ cao điểm."}),
    ("Go-live Mekong Booking", [date(2026, 11, d) for d in (23, 24, 25, 26)], date(2026, 11, 27),
     ["E13", "E16", "E17", "E22", "E24", "E25", "E27", "E31", "E34", "E48"], ["E45", "E43", "E38"],
     {"DEV": "Hoàn thiện tính năng đặt lịch, thanh toán trong ứng dụng và sửa lỗi UAT.",
      "QA": "Kiểm thử end-to-end trên thiết bị thật (iOS/Android) trước go-live.",
      "UX": "Chỉnh sửa giao diện theo phản hồi UAT của khách hàng.",
      "OPS": "Chuẩn bị hạ tầng production, cấu hình giám sát và sao lưu.",
      "KD": "Điều phối go-live, họp nghiệm thu với khách hàng."}),
]
cluster_days = set()
for name, days, fri, members, fri_members, descs in OT_PLAN:
    for k in members + fri_members:
        cluster_days.update((k, d) for d in days + ([fri] if fri else []))

# --- leave
LEAVE_KINDS = [
    ("Nghỉ phép năm", "Xin nghỉ phép năm để giải quyết việc gia đình.", 30),
    ("Nghỉ ốm", "Bị sốt, xin nghỉ để đi khám và nghỉ ngơi. Sẽ bổ sung giấy khám bệnh.", 18),
    ("Nghỉ phép về quê", "Về quê dự đám giỗ ông bà.", 14),
    ("Nghỉ việc riêng", "Đi làm thủ tục giấy tờ tại phường.", 14),
    ("Nghỉ phép du lịch cùng gia đình", "Đi du lịch hè cùng gia đình, đã bàn giao công việc cho đồng nghiệp.", 12),
    ("Nghỉ đưa con đi khám bệnh", "Con bị ốm, xin nghỉ để đưa bé đi khám.", 12),
]
def pick_kind(r, e, d):
    kinds = [k for k in LEAVE_KINDS if not (k[0].startswith("Nghỉ đưa con") and e["dob"].year > 1994)
             and not (k[0].startswith("Nghỉ phép du lịch") and d.month not in (6, 7, 8))]
    tot = sum(k[2] for k in kinds); x = r.uniform(0, tot)
    for k in kinds:
        x -= k[2]
        if x <= 0: return k
    return kinds[-1]

leave_plan = {}
for e in E:
    r = R("leave", e["key"])
    lo = max(e["start"], e["hire"] + timedelta(days=45))
    hi = min(e["att_end"], date(2026, 12, 11))
    if lo > hi: continue
    span = (hi - lo).days
    n = 1 if "intern_end" in e else round(span / 197 * r.choice([2, 3, 3, 4]))
    if e["key"] == "E32": n = max(n - 1, 1)  # nghỉ cưới riêng bên dưới
    taken = set()
    tries = 0
    while n > 0 and tries < 200:
        tries += 1
        d0 = lo + timedelta(days=r.randint(0, max(span, 0)))
        if d0.weekday() >= 5: continue
        L = r.choices([1, 2, 3], [55, 30, 15])[0]
        days = []
        d = d0
        while len(days) < L and d.weekday() < 5 and d <= hi:
            days.append(d); d += timedelta(days=1)
        if any(x in HOLIDAYS or x in taken or (e["key"], x) in cluster_days or
               any(abs((x - t).days) < 10 for t in taken) for x in days):
            continue
        kind = pick_kind(r, e, days[0])
        if kind[0] == "Nghỉ ốm" and len(days) > 2: days = days[:2]
        taken.update(days); n -= 1
        leave_plan.setdefault(e["key"], []).append((days, kind))
leave_plan.setdefault("E32", []).append(([date(2026, 10, 7), date(2026, 10, 8), date(2026, 10, 9)],
                                         ("Nghỉ cưới", "Xin nghỉ 03 ngày theo chế độ kết hôn (Điều 115 BLLĐ 2019).", 0)))
for k, plans in leave_plan.items():
    e = EMP[k]; ap = approver(e)
    for days, (title, desc, _) in sorted(plans, key=lambda p: p[0][0]):
        r = R("leave-req", k, days[0])
        if title == "Nghỉ ốm":
            created = datetime.combine(days[0], time(7, r.randint(0, 45), r.randint(0, 59)))
            appr_at = created + timedelta(minutes=r.randint(40, 150))
        else:
            cd = days[0] - timedelta(days=r.randint(3, 12))
            while cd.weekday() >= 5: cd -= timedelta(days=1)
            created = datetime.combine(cd, time(r.randint(9, 16), r.randint(0, 59), r.randint(0, 59)))
            appr_at = created + timedelta(hours=r.randint(1, 20), minutes=r.randint(0, 59))
        add_request(e, "leave", title, desc, days[0], days[-1], None, None, "approved", created, ap, appr_at,
                    r.choice(["Đồng ý.", "Ok em, nhớ bàn giao việc trước khi nghỉ.", "Không có ghi chú thêm", "Đồng ý, chúc em nghỉ ngơi vui vẻ."])
                    if title != "Nghỉ ốm" else "Em nghỉ ngơi cho khỏe nhé.")
        for d in days:
            leave_day[(k, d)] = f"Nghỉ phép: {title} (Duyệt bởi {ap['name']})"

# rejected leave (trùng tuần release) – nhân viên vẫn đi làm bình thường
e19 = EMP["E19"]
add_request(e19, "leave", "Nghỉ phép năm", "Xin nghỉ 3 ngày về quê Quảng Bình.", date(2026, 8, 26), date(2026, 8, 28), None, None,
            "rejected", datetime(2026, 8, 17, 10, 12, 33), EMP["E12"], datetime(2026, 8, 17, 14, 5, 0),
            "Tuần này release ERP Lotus v2.0, em sắp xếp nghỉ sang tuần sau nhé.")

# pending (tương lai) – app tạo sẵn bản ghi chấm công 'absent' chờ duyệt
PENDING_LEAVES = [
    ("E05", "Nghỉ phép năm", "Về quê Bến Tre dịp Giáng sinh, đã bàn giao bảng lương tháng 12 cho chị Hà.", [date(2026, 12, 24), date(2026, 12, 25)], datetime(2026, 12, 10, 15, 2, 11)),
    ("E21", "Nghỉ phép du lịch cuối năm", "Nghỉ phép năm còn lại, đi du lịch cùng gia đình.", [date(2026, 12, 28), date(2026, 12, 29), date(2026, 12, 30)], datetime(2026, 12, 11, 9, 41, 50)),
    ("E38", "Nghỉ việc riêng", "Đi làm thủ tục sang tên nhà đất.", [date(2026, 12, 18)], datetime(2026, 12, 14, 16, 20, 5)),
]
for k, title, desc, days, created in PENDING_LEAVES:
    add_request(EMP[k], "leave", title, desc, days[0], days[-1], None, None, "pending", created)
    for d in days: pending_leave_day[(k, d)] = f"Vắng mặt do yêu cầu nghỉ phép đang chờ duyệt: {title}"

# OT
def dept_kind(e): return e["dept"] if e["dept"] in ("DEV", "QA", "OPS", "KD", "UX") else "DEV"
for name, days, fri, members, fri_members, descs in OT_PLAN:
    for k in members + fri_members:
        e = EMP[k]; r = R("ot", name, k)
        mine = []
        if k in members:
            nd = min(len(days), r.choice([2, 3, 3, 4]))
            mine = sorted(r.sample(days, nd))
        if fri and k in fri_members: mine.append(fri)
        for d in mine:
            if not active_on(e, d) or (k, d) in leave_day: continue
            h = Decimal(r.choice(["2.00", "2.50", "3.00"]))
            cr = d - timedelta(days=1 if d.weekday() > 0 else 3)
            created = datetime.combine(cr, time(r.randint(10, 16), r.randint(0, 59), r.randint(0, 59)))
            ap = approver(e)
            et = (datetime.combine(d, SHIFT_END) + timedelta(hours=float(h))).time()
            title = f"Đăng ký làm thêm giờ – {name}"
            add_request(e, "ot", title, descs.get(dept_kind(e), descs["DEV"]), d, d, SHIFT_END, et, "approved",
                        created, ap, created + timedelta(hours=r.randint(1, 4)), f"Duyệt {h:.1f}h.")
            ot_day[(k, d)] = h
            overtimes.append(dict(id=gid("ot", k, d), emp=e, date=d, hours=h, reason=f"OT: {title} | Duyệt bởi {ap['name']}"))
# OT khóa sổ kế toán cuối tháng
for k in ("E10", "E11"):
    e = EMP[k]
    for (y, m) in [(2026, 7), (2026, 9), (2026, 10), (2026, 11)]:
        d = last_workday(y, m)
        if (k, d) in leave_day: continue
        r = R("ot-kt", k, d); h = Decimal("2.00")
        title = f"Đăng ký làm thêm giờ – Khóa sổ kế toán tháng {m:02d}/{y}"
        created = datetime.combine(d, time(9, r.randint(0, 59), r.randint(0, 59)))
        ap = approver(e)
        add_request(e, "ot", title, "Đối chiếu công nợ, khóa sổ và lập báo cáo thuế cuối tháng.", d, d, SHIFT_END, time(19, 30),
                    "approved", created, ap, created + timedelta(hours=2), "Duyệt 2.0h.")
        ot_day[(k, d)] = h
        overtimes.append(dict(id=gid("ot", k, d), emp=e, date=d, hours=h, reason=f"OT: {title} | Duyệt bởi {ap['name']}"))
# OT chờ duyệt (tương lai)
for k in ("E13", "E17", "E31"):
    add_request(EMP[k], "ot", "Đăng ký làm thêm giờ – Chuẩn bị demo Mekong Booking giai đoạn 2",
                "Chuẩn bị dữ liệu và kịch bản demo cho khách hàng.", date(2026, 12, 16), date(2026, 12, 16),
                SHIFT_END, time(20, 0), "pending", datetime(2026, 12, 14, 15, R("p", k).randint(0, 59), 12))

# resignation, proposal, incident
for k in ("E51", "E52", "E53"):
    e = EMP[k]; ap = approver(e)
    created = datetime.combine(e["quit"] - timedelta(days=31), time(9, 15, 0))
    while created.weekday() >= 5: created -= timedelta(days=1)
    add_request(e, "resignation", "Đơn xin nghỉ việc", f"Lý do: {e['quit_reason']} Em xin bàn giao đầy đủ công việc trước ngày nghỉ.",
                e["quit"], e["quit"], None, None, "approved", created, ap, created + timedelta(days=1, hours=2),
                "Đồng ý. Phòng HCNS hỗ trợ thủ tục bàn giao và chốt sổ BHXH.")
add_request(EMP["E15"], "proposal", "Đề xuất mua màn hình phụ cho team Backend",
            "Đề xuất trang bị 06 màn hình 27 inch cho team Backend để tăng hiệu suất làm việc. Báo giá đính kèm: 4.290.000đ/chiếc.",
            date(2026, 9, 8), date(2026, 9, 8), None, None, "approved", datetime(2026, 9, 8, 10, 30, 0), EMP["E12"],
            datetime(2026, 9, 9, 9, 5, 0), "Đồng ý, chuyển phòng Kế toán làm thủ tục mua.")
add_request(EMP["E46"], "incident", "Báo sự cố mất kết nối WiFi tầng 5",
            "Từ 9h sáng, nhiều máy tại tầng 5 không kết nối được WiFi iFanIT-Office. Đã khởi động lại access point nhưng chưa khắc phục.",
            date(2026, 11, 20), date(2026, 11, 20), None, None, "approved", datetime(2026, 11, 20, 9, 25, 0), EMP["E43"],
            datetime(2026, 11, 20, 11, 40, 0), "Đã thay access point dự phòng, theo dõi thêm 1 tuần.")
add_request(EMP["E43"], "proposal", "Đề xuất nâng cấp RAM máy chủ build CI",
            "Máy chủ build CI thường xuyên đầy RAM khi build song song. Đề xuất nâng cấp từ 32GB lên 64GB, chi phí dự kiến 3.800.000đ.",
            date(2026, 12, 11), date(2026, 12, 11), None, None, "pending", datetime(2026, 12, 11, 14, 5, 0))

# ------------------------------------------------------------------ attendance
ABSENT = {("E19", date(2026, 8, 18)), ("E33", date(2026, 10, 6)), ("E48", date(2026, 11, 10))}
HABIT = {"early": (12 * 60, 6 * 60, 0.012, 5, 6), "normal": (20 * 60, 6 * 60, 0.025, 12, 10), "late": (27 * 60, 7 * 60, 0.045, 15, 12)}
attend = []  # dict(emp, date, ci, co, status, note)
for e in E:
    mean, sd, ptraffic, lmean, lsd = HABIT[e["habit"]]
    if e["role"] == "Manager": lmean, lsd = 35, 20
    for d in weekdays(e["start"], e["att_end"]):
        k = e["key"]; r = R("att", k, d)
        if d in HOLIDAYS:
            attend.append(dict(emp=e, date=d, ci=None, co=None, status="leave", note=HOLIDAYS[d])); continue
        if (k, d) in leave_day:
            attend.append(dict(emp=e, date=d, ci=None, co=None, status="leave", note=leave_day[(k, d)])); continue
        if (k, d) in ABSENT:
            attend.append(dict(emp=e, date=d, ci=None, co=None, status="absent", note="Vắng (Ca HC - Auto System 10:00)")); continue
        arr = 8 * 3600 + mean + r.gauss(0, sd)
        rainy = d.month in (6, 7, 8, 9, 10)
        if r.random() < ptraffic * (1.6 if rainy else 1.0): arr += r.uniform(9, 38) * 60
        if r.random() < 0.0012: arr = 9 * 3600 + 35 * 60 + r.uniform(0, 40 * 60)
        arr = max(arr, 7 * 3600 + 48 * 60)
        ci = tm(arr)
        if secs(ci) <= secs(SHIFT_START) + CHECKIN_TOL * 60:
            status, note = "present", "Đúng giờ - Ca: HC"
        else:
            status = "late"
            note = f"Đi muộn {(secs(ci) - secs(SHIFT_START)) // 60} phút - Ca: HC"
        h = ot_day.get((k, d))
        expected = secs(SHIFT_END) + (int(h * 3600) if h else 0)
        if h:
            dep = expected + r.uniform(-2, 14) * 60
        elif r.random() < 0.0028:
            dep = secs(SHIFT_END) - r.uniform(25, 90) * 60
        else:
            dep = secs(SHIFT_END) + max(0.0, r.gauss(lmean, lsd)) * 60 + r.uniform(0, 59)
        auto_out = (not h) and r.random() < 0.0015
        if auto_out:
            co = time(23, 59)
            cnote = " | Auto-out System 23:59"
        else:
            co = tm(dep)
            now, exp_ = secs(co), expected
            if now < exp_ - EARLY_TOL * 60:
                em = round((exp_ - now) / 60)
                if h: cnote = f" | Về sớm {em}p so với cam kết OT ({h:.2f}h)"
                else: cnote = f" | Về sớm {em} phút [PHẠT]" if em > SEVERE_EARLY else f" | Về sớm {em} phút"
            elif now > exp_ + EARLY_TOL * 60:
                xm = round((now - exp_) / 60)
                cnote = f" | Hoàn thành OT {h:.2f}h & Làm thêm {xm}p" if h else f" | Về trễ {xm} phút"
            else:
                cnote = f" | Hoàn thành OT {h:.2f}h" if h else " | Đúng giờ"
        if status == "present": status = "completed"
        attend.append(dict(emp=e, date=d, ci=ci, co=co, status=status, note=note + cnote))
for (k, d), note in pending_leave_day.items():
    attend.append(dict(emp=EMP[k], date=d, ci=None, co=None, status="absent", note=note))
for a in attend: a["id"] = gid("att", a["emp"]["key"], a["date"])

# ------------------------------------------------------------------ rewards / penalties
RPT = {t[0]: dict(key=t[0], name=t[1], kind=t[2], amount=t[3], level=t[4], form=t[5], desc=t[6], id=gid("rpt", t[0])) for t in RP_TYPES}
rps = []
def add_rp(e, t, d, reason, by, amount=None):
    rps.append(dict(id=gid("rp", e["key"], t, d, reason[:20]), emp=e, type=RPT[t], date=d, reason=reason, by=by, amount=amount))
XS = [("E16", 6, "Tối ưu truy vấn báo cáo tồn kho, giảm thời gian chạy từ 40 giây xuống 3 giây."),
      ("E31", 7, "Xây dựng bộ kiểm thử tự động hồi quy cho module thanh toán (420 test case)."),
      ("E13", 8, "Dẫn dắt team phát hành ERP Lotus v2.0 đúng tiến độ, không lỗi nghiêm trọng."),
      ("E06", 9, "Tuyển đủ 4 vị trí trong quý III, thời gian tuyển trung bình 21 ngày."),
      ("E45", 10, "Chuyển CI/CD sang runner tự quản, giảm 35% thời gian build."),
      ("E17", 11, "Hoàn thiện ứng dụng Mekong Booking, đạt 4.7★ trên cửa hàng ứng dụng sau tuần đầu.")]
for k, m, why in XS: add_rp(EMP[k], "XS", last_workday(2026, m), why, CEO)
lotus = OT_PLAN[0]; mekong = OT_PLAN[2]
for team, d, proj, lead in [(lotus, date(2026, 8, 31), "ERP Lotus v2.0", "E13"), (mekong, date(2026, 11, 30), "Mekong Booking", "E17")]:
    ks = [k for k in team[3] + team[4] if active_on(EMP[k], d)]
    for k in ks:
        amt = 5_000_000 if k == lead else (4_000_000 if EMP[k]["pos"] == "PM" else None)
        add_rp(EMP[k], "DA", d, f"Hoàn thành dự án {proj} đúng tiến độ, khách hàng đã ký nghiệm thu.", CEO, amt)
for e in E:
    if active_on(e, date(2026, 8, 31)) and "intern_end" not in e:
        add_rp(e, "LE", date(2026, 8, 31), "Thưởng lễ Quốc khánh 2/9/2026.", HRH)
add_rp(EMP["E15"], "GT", date(2026, 10, 30), "Giới thiệu thành công ứng viên Lý Thanh Phong (Lập trình viên Backend), đã qua thử việc.", HRH)
add_rp(EMP["E44"], "SK", date(2026, 9, 30), "Tự động hóa sao lưu cơ sở dữ liệu hằng ngày, đã khôi phục thử thành công.", EMP["E02"])
late_count = {}
for a in attend:
    if a["status"] == "late" and a["date"] <= date(2026, 11, 30):
        kk = (a["emp"]["key"], a["date"].month); late_count[kk] = late_count.get(kk, 0) + 1
cc_times = {}
for (k, m), n in sorted(late_count.items(), key=lambda x: (x[0][1], x[0][0])):
    if n > 3:
        d = last_workday(2026, m)
        add_rp(EMP[k], "CC", d, f"Đi muộn {n} lần trong tháng {m:02d}/2026.", HRH)
        cc_times[k] = cc_times.get(k, 0) + 1
        if cc_times[k] == 2:
            add_rp(EMP[k], "KT", d, "Đi muộn nhiều lần trong 2 tháng, đã được nhắc nhở trước đó.", HRH)
for k, d in sorted(ABSENT):
    nd = d + timedelta(days=1)
    add_rp(EMP[k], "NN", nd, f"Nghỉ không báo trước ngày {d:%d/%m/%Y}.", HRH)

# ------------------------------------------------------------------ training
courses = []
for c in COURSES:
    c = dict(c); c["id"] = gid("course", c["key"])
    c["qs"] = [dict(id=gid("q", c["key"], i), content=q_[0], A=q_[1], B=q_[2], C=q_[3], D=q_[4], correct=q_[5]) for i, q_ in enumerate(c["questions"])]
    courses.append(c)
CRS = {c["key"]: c for c in courses}
trainings, results = [], []
def sitting(e, c, when, in_progress=False):
    tid = gid("tr", e["key"], c["key"])
    if in_progress:
        trainings.append(dict(id=tid, emp=e, course=c, score=None, status="in_progress", by=None, note=None)); return
    r = R("quiz", e["key"], c["key"])
    p = r.uniform(0.74, 0.97)
    ok = 0
    t = when + timedelta(minutes=r.randint(0, 25))
    for qq in c["qs"]:
        t += timedelta(seconds=r.randint(35, 150))
        if r.random() < p: ch = qq["correct"]
        else: ch = r.choice([x for x in "ABCD" if x != qq["correct"]])
        ok += ch == qq["correct"]
        results.append(dict(emp=e, course=c, q=qq, chosen=ch, ok=ch == qq["correct"], at=t))
    score = (Decimal(ok * 100) / Decimal(len(c["qs"]))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    passed = score >= c["threshold"]
    trainings.append(dict(id=tid, emp=e, course=c, score=score, status="completed" if passed else "failed", by=HRH,
                          note="Đạt – hoàn thành khóa học." if passed else "Chưa đạt – đăng ký học lại đợt sau."))
for e in E:
    if e["dept"] in ("DEV", "QA", "KD", "UX") and active_on(e, date(2026, 7, 16)): sitting(e, CRS["AGILE"], datetime(2026, 7, 16, 14, 0))
    if active_on(e, date(2026, 9, 17)): sitting(e, CRS["ISMS"], datetime(2026, 9, 17, 14, 0))
    if e["dept"] == "DEV" and active_on(e, date(2026, 10, 22)): sitting(e, CRS["CC"], datetime(2026, 10, 22, 15, 0))
    if e["hire"] >= W0:
        d = e["hire"] + timedelta(days=(4 - e["hire"].weekday()) % 7)
        sitting(e, CRS["ONB"], datetime.combine(d, time(15, 30)))
    if e["dept"] == "KD" and active_on(e, TODAY): sitting(e, CRS["KH"], None, in_progress=True)

# ------------------------------------------------------------------ payroll (theo đúng PayrollController.CalculateEmployeePayroll)
FULL, HALF = Decimal("1.0"), Decimal("0.5")
RATES = Decimal("0.08") + Decimal("0.015") + Decimal("0.01")
runs, salaries, items = [], [], []
expected = {}
for p in PERIODS:
    y, m = map(int, p.split("-"))
    start, end = date(y, m, 1), month_end(y, m)
    run_id = gid("run", p)
    runs.append(dict(id=run_id, period=p, status="processed" if p == PERIODS[-1] else "locked"))
    so_cong_pc = sum(1 for d in (start + timedelta(days=i) for i in range((end - start).days + 1)) if d.weekday() < 5)
    for e in E:
        if e["hire"] > end or ("quit" in e and e["quit"] < start): continue
        c = contract_for_month(e, end)
        if not c: continue
        basic = Decimal(c["basic"])
        per_day = basic / so_cong_pc
        per_hour = per_day / 8
        cong, late, absn, early, ot_h = Decimal(0), 0, 0, 0, Decimal(0)
        for a in attend:
            if a["emp"] is not e or not (start <= a["date"] <= end): continue
            cn = FULL
            if a["status"] == "absent": absn += 1; cn = Decimal(0)
            elif a["status"] == "leave": cn = FULL
            elif a["status"] == "late":
                late += 1
                if a["ci"] and (secs(a["ci"]) - secs(SHIFT_START)) / 3600 > 1.0: cn = HALF
            if a["co"] and secs(a["co"]) < secs(SHIFT_END):
                if (secs(SHIFT_END) - secs(a["co"])) / 60 > SEVERE_EARLY:
                    early += 1
                    if cn == FULL: cn = HALF
            h = ot_day.get((e["key"], a["date"]))
            if h is not None and a["co"] and secs(a["co"]) > secs(SHIFT_END):
                calc = cs_double_to_decimal((secs(a["co"]) - secs(SHIFT_END)) / 3600)
                ot_h += min(h, calc)
            cong += cn
        bonus = sum((Decimal(x["amount"] if x["amount"] is not None else x["type"]["amount"]) for x in rps
                     if x["emp"] is e and start <= x["date"] <= end and x["type"]["kind"] == "reward"), Decimal(0))
        fine = sum((Decimal(x["amount"] if x["amount"] is not None else x["type"]["amount"]) for x in rps
                    if x["emp"] is e and start <= x["date"] <= end and x["type"]["kind"] == "penalty"), Decimal(0))
        allow = Decimal(e["allowance"])
        ot_pay = ot_h * per_hour * Decimal("1.50")
        ins = Decimal(c["ins"]) if c["ins"] is not None else basic
        ins_amt = RATES * ins
        cong_pay = per_day * cong
        gross = cong_pay + allow + ot_pay + bonus - fine
        net = cong_pay + allow + bonus + ot_pay - fine - ins_amt
        sid = gid("sal", e["key"], p)
        salaries.append(dict(id=sid, emp=e, run=run_id, gross=dec2(gross), net=dec2(net),
                             details=f"Công thực tế: {cong} | Lần đi muộn: {late} | Lần vắng: {absn} | OT Thực tế: {ot_h}"))
        def item(t, amt, note): items.append(dict(id=gid("si", sid, t), sal=sid, type=t, amount=dec2(amt), note=note))
        item("basic", cong_pay, f"Lương theo {cong} công")
        if allow > 0: item("allowance", allow, "Tổng phụ cấp")
        if ot_pay > 0: item("ot", ot_pay, "Lương làm thêm giờ (Hệ số 1.50)")
        if bonus > 0: item("bonus", bonus, "Tổng tiền thưởng")
        if fine > 0: item("deduction", -fine, "Tổng tiền phạt")
        if ins_amt > 0: item("insurance", -ins_amt, "Khấu trừ bảo hiểm (BHXH, BHYT, BHTN)")
        expected.setdefault(p, {})[e["key"]] = dict(gross=str(dec2(gross)), net=str(dec2(net)), cong=str(cong), late=late,
                                                     absent=absn, early=early, ot=str(ot_h), contract=c["number"])

# ------------------------------------------------------------------ SQL
w("-- =====================================================================")
w(f"-- DỮ LIỆU DEMO: {COMPANY} – công ty phần mềm ~50 nhân sự, dữ liệu 01/06/2026 – 14/12/2026")
w("-- Sinh tự động bởi gen_seed.py (tất định). KHÔNG sửa tay – sửa generator rồi sinh lại.")
w("-- Chạy SAU 00_create_schema.sql, 02_seed_roles_permissions.sql. An toàn chạy lại: đã có thì dừng.")
w("-- Gỡ bỏ: 05_remove_demo_company.sql")
w("-- Tài khoản 'hr' và 'admin' (nếu có) được gắn vào hồ sơ Trưởng phòng HCNS / Quản trị hệ thống,")
w("-- giữ nguyên username, mật khẩu, email. Các tài khoản demo khác dùng chung 1 mật khẩu demo (xem báo cáo).")
w("-- =====================================================================")
w("SET NOCOUNT ON; SET XACT_ABORT ON; SET ANSI_NULLS ON; SET QUOTED_IDENTIFIER ON;")
w()
w("IF EXISTS (SELECT 1 FROM GlobalSettings WHERE [Key] = N'DEMO_DATA_VERSION') OR OBJECT_ID(N'dbo.__DemoSeed') IS NOT NULL")
w("BEGIN RAISERROR(N'Dữ liệu demo đã được nạp trước đó. Muốn nạp lại hãy chạy 05_remove_demo_company.sql trước.', 16, 1); RETURN; END;")
w("IF (SELECT COUNT(*) FROM Roles WHERE Name IN (N'Admin', N'HR', N'Manager', N'Employee')) < 4")
w("BEGIN RAISERROR(N'Thiếu role. Hãy chạy 02_seed_roles_permissions.sql trước.', 16, 1); RETURN; END;")
w("IF EXISTS (SELECT 1 FROM GlobalSettings WHERE [Key] = N'WEEKEND_DAYS' AND REPLACE(Value, ' ', '') <> N'Saturday,Sunday')")
w("BEGIN RAISERROR(N'WEEKEND_DAYS khác ''Saturday,Sunday'' – số liệu lương demo sẽ không khớp. Dừng.', 16, 1); RETURN; END;")
own = [e for e in E if "link" not in e]
def inlist(vals): return ", ".join(q(v) for v in vals)
w("DECLARE @conflict nvarchar(max) = N'';")
w(f"SELECT @conflict = @conflict + N' user:' + UserName FROM Users WHERE UserName IN ({inlist([e['new_username'] for e in own])});")
w(f"SELECT @conflict = @conflict + N' code:' + Code FROM Employees WHERE Code IN ({inlist([e['code'] for e in own])});")
w(f"SELECT @conflict = @conflict + N' email:' + Email FROM Employees WHERE Email IN ({inlist([e['email'] for e in own])});")
w(f"SELECT @conflict = @conflict + N' cccd:' + Cccd FROM Employees WHERE Cccd IN ({inlist([e['cccd'] for e in E])});")
w(f"SELECT @conflict = @conflict + N' hd:' + ContractNumber FROM Contracts WHERE ContractNumber IN ({inlist([c['number'] for c in contracts])});")
w(f"SELECT @conflict = @conflict + N' lop:' + ClassCode FROM Courses WHERE ClassCode IN ({inlist([c['code'] for c in courses])});")
w(f"SELECT @conflict = @conflict + N' ky_luong:' + Period FROM PayrollRuns WHERE Period IN ({inlist(PERIODS)});")
w("IF LEN(@conflict) > 0 BEGIN DECLARE @msg nvarchar(2000) = LEFT(N'Trùng dữ liệu đã có, dừng để không ghi đè:' + @conflict, 2000); RAISERROR(@msg, 16, 1); RETURN; END;")
w()
w("BEGIN TRAN;")
w("CREATE TABLE dbo.__DemoSeed (TableName nvarchar(64) NOT NULL, Id uniqueidentifier NOT NULL);")
w("CREATE TABLE dbo.__DemoSeedEmpBackup (Id uniqueidentifier PRIMARY KEY, FullName nvarchar(100), Gender int NULL, Dob date NULL, Cccd nvarchar(450) NULL,")
w("    Phone nvarchar(20) NULL, Address nvarchar(max) NULL, HireDate date, DepartmentId uniqueidentifier NULL, PositionId uniqueidentifier NULL, Status nvarchar(max));")
w("CREATE TABLE dbo.__DemoSeedDeptBackup (Id uniqueidentifier PRIMARY KEY, ManagerId uniqueidentifier NULL);")
w()
w("DECLARE @R_Admin uniqueidentifier = (SELECT Id FROM Roles WHERE Name = N'Admin');")
w("DECLARE @R_HR uniqueidentifier = (SELECT Id FROM Roles WHERE Name = N'HR');")
w("DECLARE @R_Manager uniqueidentifier = (SELECT Id FROM Roles WHERE Name = N'Manager');")
w("DECLARE @R_Employee uniqueidentifier = (SELECT Id FROM Roles WHERE Name = N'Employee');")
w()
w("-- ---------- Phòng ban (dùng lại nếu đã có cùng tên)")
for d in DEPT.values():
    w(f"DECLARE {d['var']} uniqueidentifier = (SELECT TOP 1 Id FROM Departments WHERE Name = {q(d['name'])});")
    w(f"IF {d['var']} IS NULL BEGIN SET {d['var']} = '{d['id']}'; INSERT INTO Departments (Id, Name, Description) VALUES ({d['var']}, {q(d['name'])}, {q(d['desc'])});"
      f" INSERT INTO dbo.__DemoSeed VALUES (N'Departments', {d['var']}); END")
    w(f"ELSE INSERT INTO dbo.__DemoSeedDeptBackup (Id, ManagerId) SELECT Id, ManagerId FROM Departments WHERE Id = {d['var']};")
w("-- ---------- Chức vụ (dùng lại nếu đã có cùng tên)")
for p in POS.values():
    w(f"DECLARE {p['var']} uniqueidentifier = (SELECT TOP 1 Id FROM Positions WHERE Name = {q(p['name'])});")
    w(f"IF {p['var']} IS NULL BEGIN SET {p['var']} = '{p['id']}'; INSERT INTO Positions (Id, Name, Level) VALUES ({p['var']}, {q(p['name'])}, {q(p['level'])});"
      f" INSERT INTO dbo.__DemoSeed VALUES (N'Positions', {p['var']}); END")
w()
ROLEVAR = {"Admin": "@R_Admin", "HR": "@R_HR", "Manager": "@R_Manager", "Employee": "@R_Employee"}
EMP_COLS = ["Id", "Code", "FullName", "Gender", "Dob", "Cccd", "Email", "Phone", "Address", "HireDate", "DepartmentId", "PositionId", "Status", "AvatarUrl", "IsDeleted"]
USER_COLS = ["Id", "EmployeeId", "UserName", "PasswordHash", "RoleId", "Status", "LastLoginAt", "MustChangePassword", "LastPasswordChangedAt", "is_first_login"]
def gender_int(e): return 1 if e["gender"] == "M" else 0
def emp_row(e, idv):
    return [idv, e["code"], e["name"], gender_int(e), e["dob"], e["cccd"], e["email"], e["phone"], e["address"], e["hire"],
            SqlRaw(DEPT[e["dept"]]["var"]), SqlRaw(POS[e["pos"]]["var"]), "inactive" if "quit" in e else "active", None, False]
def last_login(e):
    r = R("login", e["key"])
    d = e["quit"] if "quit" in e else date(2026, 12, 14)
    while d.weekday() >= 5: d -= timedelta(days=1)
    return datetime.combine(d, time(8, r.randint(5, 40), r.randint(0, 59)))
def user_row(e, uidv, eidv, uname):
    return [uidv, eidv, uname, identity_v3_hash(DEMO_PW, uname), SqlRaw(ROLEVAR[e["role"]]), "locked" if "quit" in e else "active",
            last_login(e), False, datetime.combine(e["hire"], time(9, 0)), False]
w("-- ---------- Tài khoản có sẵn 'hr' / 'admin': gắn vào hồ sơ nhân sự thật của công ty demo")
for e in E:
    if "link" not in e: continue
    L = e["link"]
    w(f"DECLARE @E_{L} uniqueidentifier, @U_{L} uniqueidentifier;")
    w(f"SELECT @U_{L} = Id, @E_{L} = EmployeeId FROM Users WHERE UserName = N'{L}';")
    w(f"IF @U_{L} IS NULL")
    w("BEGIN")
    w(f"    SET @E_{L} = '{e['id']}'; SET @U_{L} = '{e['uid']}';")
    w(f"    INSERT INTO Employees ({', '.join(EMP_COLS)}) VALUES ({', '.join(q(v) for v in emp_row(e, SqlRaw('@E_' + L)))});")
    w(f"    INSERT INTO Users ({', '.join(USER_COLS)}) VALUES ({', '.join(q(v) for v in user_row(e, SqlRaw('@U_' + L), SqlRaw('@E_' + L), e['new_username']))});")
    w(f"    INSERT INTO dbo.__DemoSeed VALUES (N'Employees', @E_{L}), (N'Users', @U_{L});")
    w("END")
    w("ELSE")
    w("BEGIN")
    w(f"    INSERT INTO dbo.__DemoSeedEmpBackup SELECT Id, FullName, Gender, Dob, Cccd, Phone, Address, HireDate, DepartmentId, PositionId, Status FROM Employees WHERE Id = @E_{L};")
    w(f"    UPDATE Employees SET FullName = {q(e['name'])}, Gender = {gender_int(e)}, Dob = {q(e['dob'])}, Cccd = {q(e['cccd'])}, Phone = {q(e['phone'])},"
      f" Address = {q(e['address'])}, HireDate = {q(e['hire'])}, DepartmentId = {DEPT[e['dept']]['var']}, PositionId = {POS[e['pos']]['var']}, Status = N'active' WHERE Id = @E_{L};")
    w("END")
w()
w("-- ---------- Nhân viên")
bulk("Employees", EMP_COLS, [emp_row(e, G(e["id"])) for e in own])
w("-- ---------- Tài khoản (mật khẩu demo dùng chung; đã đăng nhập trước đó nên không bắt đổi mật khẩu lần đầu)")
bulk("Users", USER_COLS, [user_row(e, G(e["uid"]), G(e["id"]), e["new_username"]) for e in own])
w("-- ---------- Trưởng phòng")
for d in DEPT.values():
    w(f"UPDATE Departments SET ManagerId = {q(EMP[d['head']]['eref'])} WHERE Id = {d['var']};")
w()
w("-- ---------- Ca làm việc & lịch làm việc")
HC, OPS_SHIFT = gid("shift", "HC"), gid("shift", "TRUC")
bulk("ShiftTemplates", ["Id", "Name", "Code", "StartTime", "EndTime", "BreakDurationMinutes", "TotalWorkingHours", "Description"], [
    [G(HC), "Ca hành chính", "HC", SHIFT_START, SHIFT_END, 60, Decimal("8.00"), "Ca làm việc chuẩn từ thứ Hai đến thứ Sáu, nghỉ trưa 12:00 – 13:00."],
    [G(OPS_SHIFT), "Ca trực vận hành tối", "TRUC-TOI", time(18, 0), time(22, 0), 0, Decimal("4.00"), "Trực giám sát hệ thống trong các đợt phát hành lớn."],
])
ws_rows = []
for e in E:
    for d in weekdays(e["start"], e["end"]):
        ws_rows.append([G(gid("ws", e["key"], d)), e["eref"], d, G(HC), HOLIDAYS.get(d)])
bulk("WorkSchedules", ["Id", "EmployeeId", "Date", "ShiftTemplateId", "Note"], ws_rows)
w("-- ---------- Hợp đồng lao động")
bulk("Contracts", ["Id", "EmployeeId", "ContractNumber", "Title", "Type", "SignedDate", "StartDate", "EndDate", "WorkType", "BasicSalary",
                   "InsuranceSalary", "RepresentativeId", "Status", "AttachmentUrl", "Notes", "LastExpiryNotifyDate"],
     [[G(c["id"]), c["emp"]["eref"], c["number"], c["title"], c["type"], c["signed"], c["start"], c["end"], c["wt"], Decimal(c["basic"]),
       Decimal(c["ins"]), c["rep"], c["status"], None, c["notes"], None] for c in contracts])
w("-- ---------- Hồ sơ bảo hiểm (số tiền người lao động đóng hằng tháng)")
ins_rows = []
for e in E:
    c = [c for c in contracts if c["emp"] is e][-1]
    if Decimal(c["ins"]) > 0:
        b = Decimal(c["ins"])
        ins_rows.append([G(gid("ins", e["key"])), e["eref"], dec2(b * Decimal("0.08")), dec2(b * Decimal("0.015")), dec2(b * Decimal("0.01"))])
bulk("InsuranceProfiles", ["Id", "EmployeeId", "Bhxh", "Bhyt", "Bhtn"], ins_rows)
w("-- ---------- Cấu hình chung (chỉ thêm nếu chưa có)")
SETTINGS = [
    ("WEEKEND_DAYS", "Saturday,Sunday", "Ngày nghỉ cuối tuần"),
    ("FULL_WORK_DAY_VALUE", "1.0", "Giá trị một ngày công đủ"),
    ("HALF_WORK_DAY_VALUE", "0.5", "Giá trị nửa ngày công (đi muộn > LATE_PENALTY_HOURS hoặc về sớm nặng)"),
    ("LATE_PENALTY_HOURS", "1", "Đi muộn quá số giờ này chỉ tính nửa công"),
    ("DEFAULT_OT_RATE", "1.5", "Hệ số lương làm thêm giờ ngày thường"),
    ("EMP_BHXH_RATE", "0.08", "Tỷ lệ BHXH người lao động đóng"),
    ("EMP_BHYT_RATE", "0.015", "Tỷ lệ BHYT người lao động đóng"),
    ("EMP_BHTN_RATE", "0.01", "Tỷ lệ BHTN người lao động đóng"),
    ("WIFI_BSSID_IFANIT_5F", "a4:2b:b0:5f:71:c2", "WiFi văn phòng tầng 5: iFanIT-Office"),
]
for k_, v_, d_ in SETTINGS:
    sid_ = gid("gs", k_)
    w(f"IF NOT EXISTS (SELECT 1 FROM GlobalSettings WHERE [Key] = N'{k_}') BEGIN INSERT INTO GlobalSettings (Id, [Key], Value, Description) VALUES ('{sid_}', N'{k_}', {q(v_)}, {q(d_)});"
      f" INSERT INTO dbo.__DemoSeed VALUES (N'GlobalSettings', '{sid_}'); END")
w()
w("-- ---------- Yêu cầu (nghỉ phép, OT, nghỉ việc, đề xuất, sự cố)")
bulk("Requests", ["Id", "EmployeeId", "Category", "Title", "Description", "FromDate", "ToDate", "StartTime", "EndTime", "AttachmentUrl", "Status", "ApprovedBy", "CreatedAt"],
     [[G(r_["id"]), r_["emp"]["eref"], r_["cat"], r_["title"], r_["desc"], r_["frm"], r_["to"], r_["st"], r_["et"], None, r_["status"],
       r_["appr"]["uref"] if r_["appr"] else None, r_["created"]] for r_ in sorted(requests, key=lambda x: x["created"])])
w("-- ---------- Chấm công")
bulk("Attendances", ["Id", "EmployeeId", "Date", "CheckIn", "CheckOut", "Status", "Note"],
     [[G(a["id"]), a["emp"]["eref"], a["date"], a["ci"], a["co"], a["status"], a["note"]] for a in sorted(attend, key=lambda a: (a["date"], a["emp"]["key"]))])
w("-- ---------- Làm thêm giờ đã duyệt")
bulk("Overtimes", ["Id", "EmployeeId", "Date", "Hours", "Rate", "Reason"],
     [[G(o["id"]), o["emp"]["eref"], o["date"], o["hours"], Decimal("1.50"), o["reason"]] for o in sorted(overtimes, key=lambda o: (o["date"], o["emp"]["key"]))])
w("-- ---------- Khen thưởng / kỷ luật")
bulk("RewardPenaltyTypes", ["Id", "Name", "Type", "DefaultAmount", "Level", "Form", "Description"],
     [[G(t["id"]), t["name"], t["kind"], Decimal(t["amount"]), t["level"], t["form"], t["desc"]] for t in RPT.values()])
bulk("RewardPenalties", ["Id", "EmployeeId", "TypeId", "AmountOverride", "CustomReason", "DecidedAt", "DecidedBy"],
     [[G(x["id"]), x["emp"]["eref"], G(x["type"]["id"]), Decimal(x["amount"]) if x["amount"] is not None else None, x["reason"], x["date"], x["by"]["uref"]]
      for x in sorted(rps, key=lambda x: (x["date"], x["emp"]["key"]))])
w("-- ---------- Đào tạo")
bulk("Courses", ["Id", "Name", "ClassCode", "PassThreshold", "CreatedAt"],
     [[G(c["id"]), c["name"], c["code"], c["threshold"], {"AGILE": datetime(2026, 7, 6, 9, 0), "ISMS": datetime(2026, 9, 3, 9, 0),
                                                         "CC": datetime(2026, 10, 12, 9, 0), "ONB": datetime(2026, 6, 25, 9, 0),
                                                         "KH": datetime(2026, 12, 7, 9, 0)}[c["key"]]] for c in courses])
bulk("CourseQuestions", ["Id", "CourseId", "Content", "A", "B", "C", "D", "Correct"],
     [[G(qq["id"]), G(c["id"]), qq["content"], qq["A"], qq["B"], qq["C"], qq["D"], qq["correct"]] for c in courses for qq in c["qs"]])
bulk("TrainingRecords", ["Id", "EmployeeId", "CourseId", "Score", "Status", "EvaluatedBy", "EvaluationNote"],
     [[G(t["id"]), t["emp"]["eref"], G(t["course"]["id"]), t["score"], t["status"], t["by"]["uref"] if t["by"] else None, t["note"]] for t in trainings])
bulk("CourseResults", ["EmployeeId", "CourseId", "QuestionId", "Chosen", "IsCorrect", "AnsweredAt"],
     [[x["emp"]["eref"], G(x["course"]["id"]), G(x["q"]["id"]), x["chosen"], x["ok"], x["at"]] for x in results], track=False)
w("-- ---------- Bảng lương 06/2026 – 11/2026 (06–10 đã khóa, 11 đã chốt chờ khóa)")
bulk("PayrollRuns", ["Id", "Period", "Status"], [[G(r_["id"]), r_["period"], r_["status"]] for r_ in runs])
bulk("Salaries", ["Id", "EmployeeId", "PayrollRunId", "Gross", "Net", "Details"],
     [[G(s["id"]), s["emp"]["eref"], G(s["run"]), s["gross"], s["net"], s["details"]] for s in salaries])
bulk("SalaryItems", ["Id", "SalaryId", "Type", "Amount", "Note"], [[G(i["id"]), G(i["sal"]), i["type"], i["amount"], i["note"]] for i in items])
w(f"INSERT INTO GlobalSettings (Id, [Key], Value, Description) VALUES ('{gid('gs', 'DEMO')}', N'DEMO_DATA_VERSION', N'ifanit-software-2026-v1', N'Đánh dấu đã nạp dữ liệu demo (gỡ bằng 05_remove_demo_company.sql)');")
w(f"INSERT INTO dbo.__DemoSeed VALUES (N'GlobalSettings', '{gid('gs', 'DEMO')}');")
w("COMMIT;")
w()
w("SELECT d.Name AS PhongBan, COUNT(e.Id) AS SoNhanVien FROM Departments d LEFT JOIN Employees e ON e.DepartmentId = d.Id AND e.Status = N'active' AND e.IsDeleted = 0")
w("WHERE d.Id IN (" + ", ".join(d["var"] for d in DEPT.values()) + ") GROUP BY d.Name ORDER BY COUNT(e.Id) DESC;")
w("PRINT N'Đã nạp dữ liệu demo thành công.';")

sql = "\n".join(out) + "\n"
with open(os.path.join(REPO, "04_seed_demo_company.sql"), "w", encoding="utf-8", newline="\n") as f: f.write(sql)

REMOVE = r"""-- =====================================================================
-- GỠ DỮ LIỆU DEMO (đảo ngược 04_seed_demo_company.sql)
-- Xóa mọi dữ liệu gắn với nhân viên demo (kể cả dữ liệu phát sinh sau khi nạp: chấm công,
-- lương, yêu cầu...), trả hồ sơ 'hr'/'admin' về như cũ. Dữ liệu thật khác không bị đụng tới.
-- =====================================================================
SET NOCOUNT ON; SET XACT_ABORT ON; SET ANSI_NULLS ON; SET QUOTED_IDENTIFIER ON;
IF OBJECT_ID(N'dbo.__DemoSeed') IS NULL
BEGIN RAISERROR(N'Không thấy dữ liệu demo (bảng __DemoSeed) – không có gì để gỡ.', 16, 1); RETURN; END;

BEGIN TRAN;
DECLARE @emps TABLE (Id uniqueidentifier PRIMARY KEY);
INSERT INTO @emps SELECT DISTINCT Id FROM dbo.__DemoSeed WHERE TableName = N'Employees';
DECLARE @users TABLE (Id uniqueidentifier PRIMARY KEY);
INSERT INTO @users SELECT DISTINCT Id FROM dbo.__DemoSeed WHERE TableName = N'Users'
    UNION SELECT u.Id FROM Users u JOIN @emps e ON e.Id = u.EmployeeId;
DECLARE @t TABLE (TableName nvarchar(64), Id uniqueidentifier, PRIMARY KEY (TableName, Id));
INSERT INTO @t SELECT DISTINCT TableName, Id FROM dbo.__DemoSeed;

-- Gỡ tham chiếu tới tài khoản demo trong dữ liệu không phải demo
UPDATE Requests SET ApprovedBy = NULL WHERE ApprovedBy IN (SELECT Id FROM @users);
UPDATE Contracts SET RepresentativeId = NULL WHERE RepresentativeId IN (SELECT Id FROM @users);
UPDATE TrainingRecords SET EvaluatedBy = NULL WHERE EvaluatedBy IN (SELECT Id FROM @users);
UPDATE Policies SET CreatedBy = NULL WHERE CreatedBy IN (SELECT Id FROM @users);
UPDATE Notifications SET ActorId = NULL WHERE ActorId IN (SELECT Id FROM @users);
DELETE FROM UserNotifications WHERE UserId IN (SELECT Id FROM @users);
DELETE FROM AuditLogs WHERE UserId IN (SELECT Id FROM @users);
DELETE FROM FcmTokens WHERE TRY_CAST(UserId AS uniqueidentifier) IN (SELECT Id FROM @users);

-- Lương
DELETE FROM SalaryItems WHERE SalaryId IN (SELECT Id FROM Salaries WHERE EmployeeId IN (SELECT Id FROM @emps)
    OR PayrollRunId IN (SELECT Id FROM @t WHERE TableName = N'PayrollRuns') OR Id IN (SELECT Id FROM @t WHERE TableName = N'Salaries'));
DELETE FROM Salaries WHERE EmployeeId IN (SELECT Id FROM @emps)
    OR PayrollRunId IN (SELECT Id FROM @t WHERE TableName = N'PayrollRuns') OR Id IN (SELECT Id FROM @t WHERE TableName = N'Salaries');
DELETE FROM PayrollRuns WHERE Id IN (SELECT Id FROM @t WHERE TableName = N'PayrollRuns');
-- Đào tạo
DELETE FROM CourseResults WHERE CourseId IN (SELECT Id FROM @t WHERE TableName = N'Courses') OR EmployeeId IN (SELECT Id FROM @emps);
DELETE FROM TrainingRecords WHERE CourseId IN (SELECT Id FROM @t WHERE TableName = N'Courses') OR EmployeeId IN (SELECT Id FROM @emps)
    OR Id IN (SELECT Id FROM @t WHERE TableName = N'TrainingRecords');
DELETE FROM CourseQuestions WHERE CourseId IN (SELECT Id FROM @t WHERE TableName = N'Courses');
DELETE FROM Courses WHERE Id IN (SELECT Id FROM @t WHERE TableName = N'Courses');
-- Khen thưởng / kỷ luật
DELETE FROM RewardPenalties WHERE EmployeeId IN (SELECT Id FROM @emps) OR DecidedBy IN (SELECT Id FROM @users)
    OR TypeId IN (SELECT Id FROM @t WHERE TableName = N'RewardPenaltyTypes') OR Id IN (SELECT Id FROM @t WHERE TableName = N'RewardPenalties');
DELETE FROM RewardPenaltyTypes WHERE Id IN (SELECT Id FROM @t WHERE TableName = N'RewardPenaltyTypes');
-- Chấm công, OT, yêu cầu, lịch, hợp đồng, bảo hiểm
DELETE FROM Overtimes WHERE EmployeeId IN (SELECT Id FROM @emps) OR Id IN (SELECT Id FROM @t WHERE TableName = N'Overtimes');
DELETE FROM Requests WHERE EmployeeId IN (SELECT Id FROM @emps) OR Id IN (SELECT Id FROM @t WHERE TableName = N'Requests');
DELETE FROM Attendances WHERE EmployeeId IN (SELECT Id FROM @emps) OR Id IN (SELECT Id FROM @t WHERE TableName = N'Attendances');
DELETE FROM WorkSchedules WHERE EmployeeId IN (SELECT Id FROM @emps) OR Id IN (SELECT Id FROM @t WHERE TableName = N'WorkSchedules')
    OR ShiftTemplateId IN (SELECT Id FROM @t WHERE TableName = N'ShiftTemplates');
DELETE FROM ShiftTemplates WHERE Id IN (SELECT Id FROM @t WHERE TableName = N'ShiftTemplates');
DELETE FROM InsuranceProfiles WHERE EmployeeId IN (SELECT Id FROM @emps) OR Id IN (SELECT Id FROM @t WHERE TableName = N'InsuranceProfiles');
DELETE FROM Contracts WHERE EmployeeId IN (SELECT Id FROM @emps) OR Id IN (SELECT Id FROM @t WHERE TableName = N'Contracts');
-- Tài khoản và nhân viên demo
DELETE FROM Users WHERE Id IN (SELECT Id FROM @users);
UPDATE Departments SET ManagerId = NULL WHERE ManagerId IN (SELECT Id FROM @emps);
UPDATE e SET FullName = b.FullName, Gender = b.Gender, Dob = b.Dob, Cccd = b.Cccd, Phone = b.Phone, Address = b.Address,
    HireDate = b.HireDate, DepartmentId = b.DepartmentId, PositionId = b.PositionId, Status = b.Status
FROM Employees e JOIN dbo.__DemoSeedEmpBackup b ON b.Id = e.Id;
UPDATE d SET ManagerId = b.ManagerId FROM Departments d JOIN dbo.__DemoSeedDeptBackup b ON b.Id = d.Id;
UPDATE Departments SET ManagerId = NULL WHERE Id IN (SELECT Id FROM @t WHERE TableName = N'Departments');
DELETE FROM Employees WHERE Id IN (SELECT Id FROM @emps);
UPDATE Employees SET DepartmentId = NULL WHERE DepartmentId IN (SELECT Id FROM @t WHERE TableName = N'Departments');
UPDATE Employees SET PositionId = NULL WHERE PositionId IN (SELECT Id FROM @t WHERE TableName = N'Positions');
DELETE FROM Departments WHERE Id IN (SELECT Id FROM @t WHERE TableName = N'Departments');
DELETE FROM Positions WHERE Id IN (SELECT Id FROM @t WHERE TableName = N'Positions');
DELETE FROM GlobalSettings WHERE Id IN (SELECT Id FROM @t WHERE TableName = N'GlobalSettings') OR [Key] = N'DEMO_DATA_VERSION';
DROP TABLE dbo.__DemoSeed; DROP TABLE dbo.__DemoSeedEmpBackup; DROP TABLE dbo.__DemoSeedDeptBackup;
COMMIT;
PRINT N'Đã gỡ dữ liệu demo.';
"""
with open(os.path.join(REPO, "05_remove_demo_company.sql"), "w", encoding="utf-8", newline="\n") as f: f.write(REMOVE)

# ------------------------------------------------------------------ expected + summary
summary = dict(
    employees=len(E), active=len([e for e in E if "quit" not in e]), contracts=len(contracts), attendances=len(attend),
    work_schedules=len(ws_rows), requests=len(requests), overtimes=len(overtimes), reward_penalties=len(rps),
    trainings=len(trainings), course_results=len(results), salaries=len(salaries), salary_items=len(items),
    late=sum(1 for a in attend if a["status"] == "late"), leave=sum(1 for a in attend if a["status"] == "leave"),
    penalties_cc=[(x["emp"]["key"], x["date"].isoformat()) for x in rps if x["type"]["key"] in ("CC", "KT")],
    expiring=[(c["number"], c["emp"]["name"], c["end"].isoformat()) for c in contracts
              if c["status"] == "active" and c["end"] and TODAY <= c["end"] <= TODAY + timedelta(days=30)],
)
accounts = [dict(key=e["key"], name=e["name"], username=e.get("link") or e["new_username"], role=e["role"], dept=DEPT[e["dept"]]["name"],
                 pos=POS[e["pos"]]["name"], status="locked" if "quit" in e else "active", linked="link" in e) for e in E]
json.dump(dict(summary=summary, expected=expected, accounts=accounts,
               payroll_total={p: str(sum(Decimal(v["net"]) for v in expected[p].values())) for p in expected}),
          open(os.path.join(HERE, "expected.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))
print("SQL bytes:", len(sql.encode()))
