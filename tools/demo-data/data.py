# -*- coding: utf-8 -*-
"""Dữ liệu gốc (viết tay) cho công ty demo: Công ty TNHH Công nghệ iFanIT (phần mềm, TP.HCM)."""
from datetime import date

COMPANY = "Công ty TNHH Công nghệ iFanIT"
EMAIL_DOMAIN = "ifanit.io.vn"

# key, tên, mô tả, trưởng phòng (key nhân viên)
DEPARTMENTS = [
    ("BGD",  "Ban Giám Đốc", "Điều hành chung, chiến lược và quan hệ đối tác.", "E01"),
    ("HCNS", "Phòng Hành chính – Nhân sự", "Tuyển dụng, C&B, hành chính văn phòng, văn hóa doanh nghiệp.", "E04"),
    ("KT",   "Phòng Kế toán", "Kế toán tổng hợp, thanh toán, thuế và báo cáo tài chính.", "E09"),
    ("DEV",  "Phòng Phát triển Phần mềm", "Phát triển backend, frontend và mobile cho các dự án khách hàng và sản phẩm nội bộ.", "E12"),
    ("QA",   "Phòng Kiểm thử chất lượng", "Kiểm thử thủ công, kiểm thử tự động, quản lý chất lượng phát hành.", "E30"),
    ("KD",   "Phòng Kinh doanh & Dự án", "Tìm kiếm khách hàng, quản lý dự án và phân tích nghiệp vụ.", "E36"),
    ("OPS",  "Phòng Hạ tầng & Vận hành", "Máy chủ, mạng nội bộ, CI/CD, giám sát hệ thống và hỗ trợ IT.", "E43"),
    ("UX",   "Phòng Thiết kế UI/UX", "Nghiên cứu người dùng, thiết kế giao diện và nhận diện thương hiệu.", "E47"),
]

# key, tên chức vụ, cấp bậc
POSITIONS = [
    ("CEO",   "Tổng Giám đốc", "C-Level"),
    ("CTO",   "Giám đốc Kỹ thuật (CTO)", "C-Level"),
    ("COO",   "Giám đốc Vận hành (COO)", "C-Level"),
    ("TP",    "Trưởng phòng", "Quản lý cấp trung"),
    ("KTT",   "Kế toán trưởng", "Quản lý cấp trung"),
    ("TN",    "Trưởng nhóm", "Team Lead"),
    ("TL",    "Tech Lead", "Senior"),
    ("DEVS",  "Lập trình viên Senior", "Senior"),
    ("DEVM",  "Lập trình viên", "Middle"),
    ("DEVJ",  "Lập trình viên Junior", "Junior"),
    ("QAA",   "Kỹ sư kiểm thử tự động", "Senior"),
    ("QA",    "Kỹ sư kiểm thử (QA)", "Junior – Middle"),
    ("PM",    "Quản lý dự án (PM)", "Senior"),
    ("BA",    "Chuyên viên phân tích nghiệp vụ (BA)", "Middle"),
    ("SALE",  "Nhân viên kinh doanh", "Junior – Middle"),
    ("DEVOPS","Kỹ sư DevOps", "Middle"),
    ("SYS",   "Quản trị hệ thống", "Middle"),
    ("HELP",  "Nhân viên IT Helpdesk", "Junior"),
    ("UIUX",  "Chuyên viên thiết kế UI/UX", "Middle"),
    ("GD",    "Nhân viên thiết kế đồ họa", "Junior"),
    ("CB",    "Chuyên viên C&B", "Middle"),
    ("TD",    "Chuyên viên tuyển dụng", "Middle"),
    ("KTV",   "Kế toán viên", "Middle"),
    ("HC",    "Nhân viên hành chính", "Junior"),
    ("LT",    "Lễ tân", "Junior"),
    ("TTS",   "Thực tập sinh", "Intern"),
]

# Mã tỉnh CCCD (3 số đầu) + nơi sinh sống: phần lớn ở TP.HCM.
PROVINCE = {
    "HCM": "079", "HN": "001", "DN": "048", "BD": "052", "HUE": "046", "NA": "040", "TH": "038",
    "ND": "036", "LA": "080", "TG": "082", "BT": "083", "CT": "092", "DL": "066", "DNai": "075",
    "QNg": "051", "KH": "056", "VL": "086", "AG": "089", "QB": "044", "HT": "042", "BDuong": "074",
}

# key, họ tên, giới tính (M/F), ngày sinh, quê (mã tỉnh), phòng, chức vụ, role, ngày vào làm,
# lương cơ bản (VND), phụ cấp/tháng (VND), extra dict
#   extra: link=<username hiện có>, quit=<ngày nghỉ>, intern_end, worktype, habit
E = []
def emp(key, name, g, dob, home, dept, pos, role, hire, salary, allowance, **extra):
    E.append(dict(key=key, name=name, gender=g, dob=dob, home=home, dept=dept, pos=pos, role=role,
                  hire=hire, salary=salary, allowance=allowance, **extra))

D = date
# ---- Ban Giám Đốc (3)
emp("E01", "Phạm Quốc Bảo",        "M", D(1980, 4, 12), "BD",   "BGD", "CEO", "Manager", D(2018, 3, 1),  85_000_000, 5_730_000, habit="early")
emp("E02", "Nguyễn Hoàng Long",    "M", D(1983, 9, 3),  "HN",   "BGD", "CTO", "Manager", D(2018, 3, 1),  70_000_000, 5_730_000, habit="normal")
emp("E03", "Trần Thị Ngọc Diễm",   "F", D(1985, 1, 22), "HCM",  "BGD", "COO", "Manager", D(2019, 6, 3),  60_000_000, 5_730_000, habit="early")
# ---- Hành chính – Nhân sự (5)
emp("E04", "Lê Thị Thu Hà",        "F", D(1988, 7, 15), "NA",   "HCNS", "TP",  "HR",      D(2019, 8, 1),  30_000_000, 3_730_000, link="hr", habit="early")
emp("E05", "Võ Thị Mỹ Linh",       "F", D(1994, 11, 2), "BT",   "HCNS", "CB",  "HR",      D(2021, 4, 5),  16_000_000,   730_000, habit="normal")
emp("E06", "Đặng Thanh Tâm",       "F", D(1996, 3, 28), "HCM",  "HCNS", "TD",  "HR",      D(2022, 7, 11), 14_000_000, 1_230_000, habit="normal")
emp("E07", "Bùi Văn Thắng",        "M", D(1992, 5, 19), "TH",   "HCNS", "HC",  "Employee", D(2020, 10, 1), 10_500_000,  1_230_000, habit="early")
emp("E08", "Huỳnh Ngọc Trâm",      "F", D(2000, 8, 8),  "LA",   "HCNS", "LT",  "Employee", D(2024, 3, 4),  8_500_000,    730_000, habit="early")
# ---- Kế toán (3)
emp("E09", "Phan Thị Kim Oanh",    "F", D(1984, 12, 5), "QNg",  "KT", "KTT", "Manager",  D(2019, 1, 2),  32_000_000, 3_730_000, habit="early")
emp("E10", "Đỗ Minh Thư",          "F", D(1995, 6, 30), "HCM",  "KT", "KTV", "Employee", D(2021, 9, 6),  16_000_000,   730_000, habit="normal")
emp("E11", "Ngô Thị Hồng Nhung",   "F", D(1998, 2, 14), "TG",   "KT", "KTV", "Employee", D(2023, 5, 15), 12_000_000,   730_000, habit="normal")
# ---- Phát triển Phần mềm (18)
emp("E12", "Trương Đức Anh",       "M", D(1987, 10, 9), "DN",   "DEV", "TP",   "Manager",  D(2018, 5, 2),  48_000_000, 3_730_000, habit="normal")
emp("E13", "Nguyễn Văn Hậu",       "M", D(1990, 4, 1),  "HUE",  "DEV", "TL",   "Employee", D(2019, 3, 11), 42_000_000, 1_730_000, habit="normal", worktype="hybrid")
emp("E14", "Lê Minh Trí",          "M", D(1991, 8, 21), "HCM",  "DEV", "TL",   "Employee", D(2020, 2, 17), 40_000_000, 1_730_000, habit="late")
emp("E15", "Hồ Ngọc Sơn",          "M", D(1992, 12, 12),"DL",   "DEV", "DEVS", "Employee", D(2020, 8, 3),  35_000_000,   730_000, habit="normal", worktype="hybrid")
emp("E16", "Vũ Thị Thanh Hương",   "F", D(1993, 3, 7),  "ND",   "DEV", "DEVS", "Employee", D(2021, 3, 1),  33_000_000,   730_000, habit="early")
emp("E17", "Nguyễn Tấn Phát",      "M", D(1993, 9, 25), "CT",   "DEV", "DEVS", "Employee", D(2021, 6, 14), 34_000_000,   730_000, habit="normal")
emp("E18", "Đinh Công Danh",       "M", D(1996, 1, 17), "BD",   "DEV", "DEVM", "Employee", D(2022, 4, 4),  24_000_000,   730_000, habit="normal")
emp("E19", "Trần Quốc Việt",       "M", D(1997, 7, 4),  "QB",   "DEV", "DEVM", "Employee", D(2022, 11, 7), 22_000_000,   730_000, habit="late")
emp("E20", "Lâm Gia Huy",          "M", D(1997, 10, 30),"HCM",  "DEV", "DEVM", "Employee", D(2023, 2, 13), 21_000_000,   730_000, habit="normal")
emp("E21", "Nguyễn Thị Bích Ngọc", "F", D(1998, 5, 11), "VL",   "DEV", "DEVM", "Employee", D(2023, 6, 5),  20_000_000,   730_000, habit="early")
emp("E22", "Phạm Minh Nhật",       "M", D(1996, 2, 9),  "KH",   "DEV", "DEVM", "Employee", D(2022, 9, 19), 23_000_000,   730_000, habit="normal")
emp("E23", "Hoàng Anh Tuấn",       "M", D(2000, 11, 23),"HT",   "DEV", "DEVJ", "Employee", D(2024, 7, 1),  14_000_000,   730_000, habit="normal")
emp("E24", "Cao Thị Thùy Dung",    "F", D(2001, 6, 16), "HCM",  "DEV", "DEVJ", "Employee", D(2024, 9, 9),  13_000_000,   730_000, habit="early")
emp("E25", "Nguyễn Đức Thịnh",     "M", D(2001, 9, 2),  "NA",   "DEV", "DEVJ", "Employee", D(2025, 3, 3),  12_500_000,   730_000, habit="normal")
emp("E26", "Tạ Quang Vinh",        "M", D(2002, 12, 1), "DNai", "DEV", "DEVJ", "Employee", D(2026, 7, 6),  10_000_000,   730_000, habit="normal")
emp("E27", "Lý Thanh Phong",       "M", D(1995, 4, 18), "AG",   "DEV", "DEVM", "Employee", D(2026, 8, 3),  24_000_000,   730_000, habit="normal", referred_by="E15")
emp("E28", "Phan Thị Yến Nhi",     "F", D(2004, 3, 9),  "HCM",  "DEV", "TTS",  "Employee", D(2026, 7, 1),   4_500_000,   730_000, intern_end=D(2026, 12, 31), habit="early")
emp("E29", "Nguyễn Hữu Lộc",       "M", D(2004, 8, 27), "BT",   "DEV", "TTS",  "Employee", D(2026, 7, 1),   4_500_000,   730_000, intern_end=D(2026, 12, 31), habit="normal")
# ---- Kiểm thử chất lượng (6)
emp("E30", "Mai Thị Thanh Thảo",   "F", D(1990, 2, 26), "HCM",  "QA", "TN",  "Manager",  D(2019, 10, 7), 30_000_000, 2_730_000, habit="early")
emp("E31", "Dương Văn Khải",       "M", D(1993, 6, 6),  "TH",   "QA", "QAA", "Employee", D(2021, 1, 11), 25_000_000,   730_000, habit="normal")
emp("E32", "Trần Ngọc Hân",        "F", D(1997, 9, 14), "CT",   "QA", "QA",  "Employee", D(2022, 8, 15), 16_000_000,   730_000, habit="normal")
emp("E33", "Lương Hoài Nam",       "M", D(1998, 1, 31), "HCM",  "QA", "QA",  "Employee", D(2023, 10, 2), 14_000_000,   730_000, habit="late", contract_start=D(2024, 1, 11))
emp("E34", "Kiều Thị Mai Anh",     "F", D(1999, 4, 22), "HN",   "QA", "QA",  "Employee", D(2024, 11, 4), 12_000_000,   730_000, habit="normal")
emp("E35", "Võ Hoàng Phúc",        "M", D(2004, 10, 5), "TG",   "QA", "TTS", "Employee", D(2026, 9, 7),   4_000_000,   730_000, intern_end=D(2027, 1, 6), habit="normal")
# ---- Kinh doanh & Dự án (7)
emp("E36", "Nguyễn Thành Đạt",     "M", D(1986, 8, 19), "HCM",  "KD", "TP",   "Manager",  D(2019, 2, 18), 42_000_000, 5_730_000, habit="normal")
emp("E37", "Lê Hoàng Yến",         "F", D(1989, 12, 24),"DN",   "KD", "PM",   "Employee", D(2020, 5, 4),  36_000_000, 1_730_000, habit="early")
emp("E38", "Trịnh Văn Quang",      "M", D(1990, 3, 15), "ND",   "KD", "PM",   "Employee", D(2021, 8, 2),  34_000_000, 1_730_000, habit="normal")
emp("E39", "Đoàn Thị Phương Thảo", "F", D(1995, 7, 7),  "HCM",  "KD", "BA",   "Employee", D(2022, 3, 7),  22_000_000,   730_000, habit="normal")
emp("E40", "Huỳnh Tấn Lực",        "M", D(1997, 11, 11),"VL",   "KD", "BA",   "Employee", D(2026, 10, 12), 20_000_000,  730_000, habit="normal")
emp("E41", "Châu Minh Khang",      "M", D(1996, 5, 3),  "HCM",  "KD", "SALE", "Employee", D(2023, 4, 3),  15_000_000, 2_230_000, habit="normal")
emp("E42", "Nguyễn Thị Diệu Linh", "F", D(1998, 9, 9),  "LA",   "KD", "SALE", "Employee", D(2024, 6, 3),  13_000_000, 2_230_000, habit="normal")
# ---- Hạ tầng & Vận hành (4)
emp("E43", "Phùng Văn Hiếu",       "M", D(1988, 6, 28), "HN",   "OPS", "TN",     "Manager", D(2019, 11, 4), 36_000_000, 2_730_000, habit="normal")
emp("E44", "Tống Đức Minh",        "M", D(1993, 10, 17),"HCM",  "OPS", "SYS",    "Admin",   D(2021, 2, 1),  22_000_000, 1_230_000, link="admin", habit="early")
emp("E45", "Hà Quang Trung",       "M", D(1995, 2, 20), "BDuong","OPS", "DEVOPS","Employee", D(2022, 6, 6),  26_000_000, 1_230_000, habit="normal")
emp("E46", "Lê Văn Tài",           "M", D(1999, 7, 23), "AG",   "OPS", "HELP",   "Employee", D(2026, 11, 2), 11_000_000,  730_000, habit="early")
# ---- Thiết kế UI/UX (4)
emp("E47", "Lưu Thị Quỳnh Như",    "F", D(1991, 4, 4),  "HCM",  "UX", "TN",   "Manager",  D(2020, 9, 14), 30_000_000, 2_730_000, habit="normal")
emp("E48", "Nguyễn Hải Đăng",      "M", D(1996, 8, 12), "KH",   "UX", "UIUX", "Employee", D(2022, 10, 3), 19_000_000,   730_000, habit="late")
emp("E49", "Trần Bảo Ngọc",        "F", D(1998, 12, 19),"HCM",  "UX", "UIUX", "Employee", D(2023, 8, 7),  16_000_000,   730_000, habit="normal")
emp("E50", "Lê Khánh Vy",          "F", D(2000, 2, 2),  "BT",   "UX", "GD",   "Employee", D(2025, 5, 12), 12_000_000,   730_000, habit="normal")
# ---- Đã nghỉ việc (3)
emp("E51", "Võ Minh Quân",         "M", D(1995, 3, 3),  "QNg",  "DEV", "DEVM", "Employee", D(2022, 2, 14), 23_000_000,  730_000, quit=D(2026, 7, 31),
    quit_reason="Chuyển sang làm việc tại Singapore theo diện người thân bảo lãnh.", habit="normal")
emp("E52", "Phạm Thị Thu Trang",   "F", D(1996, 10, 10),"HCM",  "KD", "BA",   "Employee", D(2023, 3, 6),  21_000_000,  730_000, quit=D(2026, 9, 30),
    quit_reason="Theo học chương trình thạc sĩ toàn thời gian.", habit="normal")
emp("E53", "Đặng Quốc Huy",        "M", D(1998, 6, 1),  "DL",   "QA", "QA",   "Employee", D(2024, 4, 1),  13_000_000,  730_000, quit=D(2026, 10, 31),
    quit_reason="Về quê Đắk Lắk làm việc để gần gia đình.", habit="normal")

assert len([e for e in E if "quit" not in e]) == 50, len(E)

STREETS = [
    ("Nguyễn Gia Trí", "Phường Thạnh Mỹ Tây"), ("Phan Văn Trị", "Phường Gia Định"), ("Lê Quang Định", "Phường Bình Lợi Trung"),
    ("Hai Bà Trưng", "Phường Tân Định"), ("Nguyễn Kiệm", "Phường Hạnh Thông"), ("Cộng Hòa", "Phường Bảy Hiền"),
    ("Phan Xích Long", "Phường Cầu Kiệu"), ("Hoàng Văn Thụ", "Phường Phú Nhuận"), ("Nguyễn Oanh", "Phường Gò Vấp"),
    ("Lê Văn Việt", "Phường Tăng Nhơn Phú"), ("Võ Văn Ngân", "Phường Thủ Đức"), ("Đỗ Xuân Hợp", "Phường Phước Long"),
    ("Nguyễn Thị Thập", "Phường Tân Mỹ"), ("Huỳnh Tấn Phát", "Phường Tân Thuận"), ("Âu Cơ", "Phường Tân Sơn Nhì"),
    ("Lũy Bán Bích", "Phường Tân Phú"), ("Trường Chinh", "Phường Tân Sơn Nhất"), ("Quang Trung", "Phường An Hội Tây"),
    ("Nguyễn Văn Đậu", "Phường Bình Thạnh"), ("Bạch Đằng", "Phường Gia Định"), ("Lý Thường Kiệt", "Phường Diên Hồng"),
    ("Ba Tháng Hai", "Phường Hòa Hưng"), ("Nguyễn Tri Phương", "Phường Vườn Lài"), ("Trần Hưng Đạo", "Phường Chợ Quán"),
    ("Kinh Dương Vương", "Phường An Lạc"), ("Phạm Văn Đồng", "Phường Hiệp Bình"), ("Song Hành", "Phường An Khánh"),
]
PHONE_PREFIX = ["090", "093", "097", "098", "091", "094", "070", "077", "079", "086", "088", "089", "032", "033", "035", "036", "038", "039", "081", "083", "084", "085"]

# ---- Đào tạo ----
COURSES = [
    dict(key="ISMS", name="An toàn thông tin & bảo mật dữ liệu khách hàng", code="ISMS-2026-Q3", threshold=80, questions=[
        ("Khi nhận email yêu cầu cung cấp mật khẩu kèm đường link lạ, bạn nên làm gì?",
         "Bấm vào link để kiểm tra", "Trả lời email hỏi lại người gửi", "Không bấm link, báo ngay cho bộ phận IT", "Chuyển tiếp cho đồng nghiệp", "C"),
        ("Mật khẩu nào dưới đây đạt chính sách mật khẩu của công ty?",
         "ifanit2026", "12345678", "Tên + ngày sinh", "Cụm từ dài ≥ 12 ký tự gồm chữ hoa, chữ thường, số và ký tự đặc biệt", "D"),
        ("Dữ liệu cá nhân của khách hàng (CCCD, số điện thoại) được phép lưu ở đâu?",
         "Google Drive cá nhân", "Hệ thống lưu trữ nội bộ có phân quyền", "USB cá nhân", "Nhóm chat Zalo dự án", "B"),
        ("Khi rời khỏi chỗ ngồi, việc đầu tiên cần làm với máy tính là gì?",
         "Tắt màn hình", "Khóa máy (Windows + L / Ctrl + Cmd + Q)", "Để nguyên vì văn phòng có camera", "Đăng xuất email", "B"),
        ("Phát hiện laptop công ty bị mất, bạn phải báo cho IT trong thời gian tối đa bao lâu?",
         "Trong vòng 1 giờ", "Trong vòng 24 giờ", "Cuối tuần", "Không cần báo nếu đã đặt mật khẩu", "A"),
        ("Theo Nghị định 13/2023/NĐ-CP, dữ liệu nào sau đây là dữ liệu cá nhân nhạy cảm?",
         "Họ và tên", "Tình trạng sức khỏe", "Địa chỉ email công ty", "Chức danh công việc", "B"),
        ("Mã nguồn dự án của khách hàng được phép đẩy lên đâu?",
         "GitHub cá nhân để làm portfolio", "Kho Git nội bộ của công ty theo đúng dự án", "Pastebin để chia sẻ nhanh", "Bất kỳ đâu nếu repo để private", "B"),
        ("Xác thực hai lớp (2FA) bắt buộc với những tài khoản nào?",
         "Chỉ tài khoản quản trị", "Email công ty, Git, VPN và các hệ thống quản trị", "Không bắt buộc", "Chỉ tài khoản ngân hàng", "B"),
    ]),
    dict(key="ONB", name="Hội nhập nhân viên mới (Onboarding)", code="ONB-2026", threshold=70, questions=[
        ("Giờ làm việc hành chính của công ty là?",
         "08:00 – 17:00", "08:30 – 17:30, nghỉ trưa 60 phút", "09:00 – 18:00", "Linh hoạt hoàn toàn", "B"),
        ("Đi muộn quá bao nhiêu phút thì hệ thống ghi nhận là đi muộn?",
         "Quá 5 phút sau giờ vào ca", "Quá 15 phút", "Quá 30 phút", "Không ghi nhận", "A"),
        ("Muốn nghỉ phép năm, bạn tạo yêu cầu ở đâu?",
         "Nhắn Zalo cho trưởng phòng", "Gửi đơn giấy cho lễ tân", "Tạo yêu cầu Nghỉ phép trên hệ thống HRM", "Báo miệng với đồng nghiệp", "C"),
        ("Mỗi năm nhân viên chính thức có bao nhiêu ngày phép năm (chưa tính thâm niên)?",
         "10 ngày", "12 ngày", "14 ngày", "15 ngày", "B"),
        ("Làm thêm giờ (OT) được tính lương khi nào?",
         "Khi tự ở lại làm", "Khi có yêu cầu OT được duyệt trước và chấm công ra đúng giờ", "Khi làm việc cuối tuần ở nhà", "Khi báo cho đồng nghiệp", "B"),
        ("Kỳ trả lương hằng tháng của công ty là ngày nào?",
         "Ngày 1", "Ngày 5 của tháng sau", "Ngày 15", "Cuối tháng", "B"),
    ]),
    dict(key="AGILE", name="Quy trình Scrum & Agile trong dự án phần mềm", code="AGILE-2026", threshold=70, questions=[
        ("Ai chịu trách nhiệm sắp xếp thứ tự ưu tiên Product Backlog?",
         "Scrum Master", "Product Owner", "Tech Lead", "Toàn bộ team", "B"),
        ("Độ dài Sprint chuẩn tại công ty là?",
         "1 tuần", "2 tuần", "1 tháng", "Tùy hứng", "B"),
        ("Daily Scrum nên kéo dài tối đa bao lâu?",
         "15 phút", "30 phút", "45 phút", "1 giờ", "A"),
        ("'Definition of Done' dùng để làm gì?",
         "Tính lương", "Thống nhất tiêu chí một hạng mục được coi là hoàn thành", "Đánh giá nhân viên", "Lập kế hoạch nghỉ phép", "B"),
        ("Cuộc họp nào dùng để cải tiến cách làm việc của team sau mỗi Sprint?",
         "Sprint Planning", "Sprint Review", "Sprint Retrospective", "Daily Scrum", "C"),
        ("Story point dùng để ước lượng điều gì?",
         "Số giờ làm việc chính xác", "Độ phức tạp/khối lượng tương đối", "Số dòng code", "Số bug", "B"),
    ]),
    dict(key="CC", name="Clean Code & quy trình Code Review", code="CC-2026", threshold=75, questions=[
        ("Một Pull Request nên có kích thước như thế nào để review hiệu quả?",
         "Càng lớn càng tốt", "Nhỏ, tập trung một mục đích (thường < 400 dòng thay đổi)", "Gộp cả sprint", "Không quan trọng", "B"),
        ("Tên biến nào rõ nghĩa nhất?",
         "d", "data2", "soNgayConLai", "tmp", "C"),
        ("Khi review thấy lỗi bảo mật SQL Injection, reviewer nên?",
         "Approve rồi nhắc sau", "Request changes và ghi rõ cách sửa (parameterized query)", "Tự sửa và merge", "Bỏ qua nếu deadline gấp", "B"),
        ("Nguyên tắc DRY nghĩa là gì?",
         "Don't Repeat Yourself", "Do Repeat Yourself", "Debug Right Yesterday", "Deploy Rapidly Yearly", "A"),
        ("Unit test tốt cần đảm bảo điều gì?",
         "Phụ thuộc thứ tự chạy", "Gọi API thật của khách hàng", "Độc lập, lặp lại được, chạy nhanh", "Chỉ chạy trên máy dev", "C"),
        ("Commit message nào phù hợp quy ước của công ty?",
         "fix", "update code", "fix(payment): sửa làm tròn tiền khi hoàn tiền một phần", "abc", "C"),
    ]),
    dict(key="KH", name="Kỹ năng giao tiếp & quản lý kỳ vọng khách hàng", code="KH-2026-Q4", threshold=70, questions=[
        ("Khi khách hàng yêu cầu thêm tính năng ngoài phạm vi hợp đồng, PM nên?",
         "Đồng ý ngay để giữ khách", "Ghi nhận, đánh giá ảnh hưởng và đề xuất Change Request", "Từ chối thẳng", "Bảo dev làm thêm giờ", "B"),
        ("Biên bản họp (MoM) nên được gửi cho khách hàng khi nào?",
         "Trong vòng 24 giờ sau buổi họp", "Cuối tháng", "Khi khách hỏi", "Không cần gửi", "A"),
        ("Khi dự án có nguy cơ trễ hạn, việc nên làm đầu tiên là?",
         "Giấu đến khi không giấu được", "Thông báo sớm kèm nguyên nhân và phương án xử lý", "Đổ lỗi cho khách", "Cắt bớt kiểm thử", "B"),
        ("Kênh nào là kênh chính thức để xác nhận yêu cầu với khách hàng?",
         "Tin nhắn cá nhân", "Email/biên bản có xác nhận", "Gọi điện không ghi âm", "Mạng xã hội", "B"),
        ("Kỹ thuật lắng nghe chủ động bao gồm?",
         "Ngắt lời để tiết kiệm thời gian", "Tóm tắt lại ý khách hàng và đặt câu hỏi làm rõ", "Chỉ ghi chép", "Im lặng hoàn toàn", "B"),
    ]),
]

# ---- Thưởng / phạt ----
RP_TYPES = [
    # key, name, kind, amount, level, form, description
    ("XS",   "Nhân viên xuất sắc của tháng", "reward", 1_000_000, "medium", "bonus", "Bình chọn hằng tháng theo đề xuất của trưởng phòng và kết quả công việc."),
    ("DA",   "Thưởng hoàn thành dự án đúng tiến độ", "reward", 3_000_000, "high", "bonus", "Thưởng cho thành viên dự án khi bàn giao đúng hạn, khách hàng nghiệm thu."),
    ("LE",   "Thưởng lễ Quốc khánh 2/9", "reward", 500_000, "low", "bonus", "Thưởng ngày lễ cho nhân viên đang làm việc."),
    ("GT",   "Thưởng giới thiệu nhân sự", "reward", 3_000_000, "medium", "bonus", "Chi trả khi ứng viên được giới thiệu hoàn thành thử việc."),
    ("SK",   "Thưởng sáng kiến cải tiến", "reward", 2_000_000, "medium", "bonus", "Sáng kiến giúp tiết kiệm chi phí hoặc thời gian vận hành."),
    ("CC",   "Trừ thưởng chuyên cần (đi muộn trên 3 lần/tháng)", "penalty", 300_000, "low", "fine", "Áp dụng theo Quy chế lương thưởng, điều 12."),
    ("NN",   "Nhắc nhở vi phạm nội quy", "penalty", 0, "low", "verbal_warning", "Nhắc nhở bằng lời, ghi nhận vào hồ sơ."),
    ("KT",   "Khiển trách bằng văn bản", "penalty", 0, "medium", "written_warning", "Áp dụng khi tái phạm sau khi đã được nhắc nhở."),
]
