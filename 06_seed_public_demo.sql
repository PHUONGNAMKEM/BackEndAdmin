-- =====================================================================
-- DỮ LIỆU MẪU CHO TÀI KHOẢN DÙNG THỬ CÔNG KHAI (demo_hr)
-- Công ty bịa ra, 8 nhân viên bịa ra. Không chép gì từ database thật.
--
-- CHỈ chạy trên database riêng HRM_DEMO, sau 00_create_schema.sql và 02_seed_roles_permissions.sql.
-- Script deploy/vps-ubuntu/setup-demo-db.sh lo việc này. Chạy lại được nhiều lần:
-- mỗi lần chạy xoá dữ liệu mẫu cũ rồi tạo lại, ngày tháng tính theo hôm nay.
-- =====================================================================
SET NOCOUNT ON; SET XACT_ABORT ON; SET ANSI_NULLS ON; SET QUOTED_IDENTIFIER ON; SET DATEFIRST 1;

IF DB_NAME() NOT LIKE N'%[_]DEMO'
BEGIN RAISERROR(N'Chỉ chạy trên database có tên kết thúc bằng _DEMO. Dừng để không xoá dữ liệu thật.', 16, 1); RETURN; END;

DECLARE @today date = CAST(GETDATE() AS date);
DECLARE @thisMonth date = DATEFROMPARTS(YEAR(@today), MONTH(@today), 1);
DECLARE @from date = DATEADD(month, -2, @thisMonth);
DECLARE @systemUser uniqueidentifier = '95149717-529B-499C-82D2-1CC47D0B01C9';
DECLARE @systemEmployee uniqueidentifier = '95149717-0000-0000-0000-000000000001';

BEGIN TRANSACTION;

DELETE FROM UserNotifications; DELETE FROM Notifications; DELETE FROM CourseResults; DELETE FROM TrainingRecords;
DELETE FROM CourseQuestions; DELETE FROM Courses; DELETE FROM SalaryItems; DELETE FROM Salaries; DELETE FROM PayrollRuns;
DELETE FROM RewardPenalties; DELETE FROM RewardPenaltyTypes; DELETE FROM Overtimes; DELETE FROM Requests; DELETE FROM Attendances;
DELETE FROM WorkSchedules; DELETE FROM ShiftTemplates; DELETE FROM InsuranceProfiles; DELETE FROM Contracts; DELETE FROM Policies; DELETE FROM AuditLogs;
UPDATE Departments SET ManagerId = NULL;
DELETE FROM Users WHERE Id <> @systemUser;
DELETE FROM Employees WHERE Id <> @systemEmployee;
UPDATE Employees SET DepartmentId = NULL, PositionId = NULL;
DELETE FROM Departments; DELETE FROM Positions;

-- ---------- Phòng ban, chức vụ ----------
DECLARE @dHR uniqueidentifier = 'd0000000-0000-4000-8000-000000000001', @dDev uniqueidentifier = 'd0000000-0000-4000-8000-000000000002',
        @dDesign uniqueidentifier = 'd0000000-0000-4000-8000-000000000003', @dSales uniqueidentifier = 'd0000000-0000-4000-8000-000000000004';
INSERT INTO Departments (Id, Name, Description) VALUES
(@dHR, N'Phòng Nhân sự', N'Tuyển dụng, chấm công, tính lương.'),
(@dDev, N'Phòng Kỹ thuật', N'Xây dựng và bảo trì sản phẩm.'),
(@dDesign, N'Phòng Thiết kế', N'Thiết kế giao diện và hình ảnh.'),
(@dSales, N'Phòng Kinh doanh', N'Tìm và chăm sóc khách hàng.');

DECLARE @pLead uniqueidentifier = 'c0000000-0000-4000-8000-000000000001', @pDev uniqueidentifier = 'c0000000-0000-4000-8000-000000000002',
        @pJunior uniqueidentifier = 'c0000000-0000-4000-8000-000000000003', @pDesign uniqueidentifier = 'c0000000-0000-4000-8000-000000000004',
        @pSales uniqueidentifier = 'c0000000-0000-4000-8000-000000000005', @pHR uniqueidentifier = 'c0000000-0000-4000-8000-000000000006';
INSERT INTO Positions (Id, Name, Level) VALUES
(@pLead, N'Trưởng phòng', N'Quản lý'), (@pDev, N'Lập trình viên', N'Middle'), (@pJunior, N'Lập trình viên tập sự', N'Junior'),
(@pDesign, N'Nhân viên thiết kế', N'Middle'), (@pSales, N'Nhân viên kinh doanh', N'Middle'), (@pHR, N'Nhân viên nhân sự', N'Middle');

-- ---------- Nhân viên ----------
-- N: số thứ tự, MonthsAgo: vào làm cách đây mấy tháng, Pay: lương cơ bản, Contract / EndInDays: loại hợp đồng và còn mấy ngày hết hạn
DECLARE @e TABLE (N int PRIMARY KEY, Id uniqueidentifier, Name nvarchar(100), Gender int, Dob date, Login nvarchar(50), Dep uniqueidentifier, Pos uniqueidentifier,
                  Role nvarchar(20), MonthsAgo int, Pay decimal(18,2), Contract nvarchar(20), EndInDays int);
INSERT INTO @e (N, Name, Gender, Dob, Login, Dep, Pos, Role, MonthsAgo, Pay, Contract, EndInDays) VALUES
(1, N'Tài khoản dùng thử', 2, '1995-01-01', N'demo_hr', @dHR, @pHR, N'HR', 14, 15000000, N'FT', 420),
(2, N'Nguyễn Văn An', 1, '1988-02-02', N'demo.an', @dDev, @pLead, N'Manager', 20, 32000000, N'FT', 700),
(3, N'Trần Thị Bình', 0, '1994-03-03', N'demo.binh', @dDev, @pDev, N'Employee', 10, 22000000, N'FixedTerm', 20),
(4, N'Lê Minh Cường', 1, '2001-04-04', N'demo.cuong', @dDev, @pJunior, N'Employee', 4, 12000000, N'FixedTerm', 240),
(5, N'Phạm Thu Dung', 0, '1992-05-05', N'demo.dung', @dDesign, @pLead, N'Manager', 9, 26000000, N'FT', 560),
(6, N'Hoàng Gia Huy', 1, '1997-06-06', N'demo.huy', @dDesign, @pDesign, N'Employee', 6, 17000000, N'FixedTerm', 180),
(7, N'Võ Thị Lan', 0, '1990-07-07', N'demo.lan', @dSales, @pLead, N'Manager', 8, 24000000, N'FT', 480),
(8, N'Đặng Quốc Minh', 1, '1999-08-08', N'demo.minh', @dSales, @pSales, N'Employee', 3, 13000000, N'FixedTerm', 270);
UPDATE @e SET Id = CAST('e0000000-0000-4000-8000-00000000000' + CAST(N AS varchar(1)) AS uniqueidentifier);

INSERT INTO Employees (Id, Code, FullName, Gender, Dob, Cccd, Email, Phone, Address, HireDate, DepartmentId, PositionId, Status, AvatarUrl, IsDeleted)
SELECT Id, CONCAT(N'DEMO-0', N), Name, Gender, Dob, CONCAT(N'00000000000', N), CONCAT(REPLACE(Login, N'_', N'.'), N'@example.com'), CONCAT(N'090000000', N),
       CONCAT(N'Số ', N, N', Đường Mẫu, TP. Hồ Chí Minh'), DATEADD(day, N, DATEADD(month, -MonthsAgo, @thisMonth)), Dep, Pos, N'active', NULL, 0
FROM @e;

-- Chỉ demo_hr đăng nhập được. Mật khẩu của tài khoản này công khai trên trang giới thiệu dự án.
INSERT INTO Users (Id, EmployeeId, UserName, PasswordHash, RoleId, Status, LastLoginAt, MustChangePassword, LastPasswordChangedAt, is_first_login)
SELECT CAST('a0000000-0000-4000-8000-00000000000' + CAST(e.N AS varchar(1)) AS uniqueidentifier), e.Id, e.Login,
       CASE WHEN e.N = 1 THEN N'AQAAAAIAAYagAAAAEDLgAj5ooLiQ4zLR2RijblzqDahddyJJ7tB/2f4aiDj4+oqXPqaTYe8LGZgPr6yH3g==' ELSE N'' END,
       r.Id, CASE WHEN e.N = 1 THEN N'active' ELSE N'locked' END, DATEADD(hour, -e.N, SYSUTCDATETIME()), 0, SYSUTCDATETIME(), 0
FROM @e e JOIN Roles r ON r.Name = e.Role;
DECLARE @uHR uniqueidentifier = 'a0000000-0000-4000-8000-000000000001', @uDev uniqueidentifier = 'a0000000-0000-4000-8000-000000000002',
        @uDesign uniqueidentifier = 'a0000000-0000-4000-8000-000000000005', @uSales uniqueidentifier = 'a0000000-0000-4000-8000-000000000007';

UPDATE d SET ManagerId = e.Id FROM Departments d JOIN @e e ON e.Dep = d.Id AND (e.Pos = @pLead OR e.N = 1);

-- ---------- Hợp đồng, bảo hiểm ----------
INSERT INTO Contracts (Id, EmployeeId, ContractNumber, Title, Type, SignedDate, StartDate, EndDate, WorkType, BasicSalary, InsuranceSalary, RepresentativeId, Status)
SELECT NEWID(), e.Id, CONCAT(N'MAU-00', e.N), N'Hợp đồng lao động',
       e.Contract, x.HireDate, x.HireDate, DATEADD(day, e.EndInDays, @today), CASE WHEN e.N = 6 THEN N'hybrid' ELSE N'fulltime' END, e.Pay, e.Pay, @uHR, N'active'
FROM @e e JOIN Employees x ON x.Id = e.Id;

INSERT INTO InsuranceProfiles (Id, EmployeeId, Bhxh, Bhyt, Bhtn) SELECT NEWID(), Id, Pay * 0.08, Pay * 0.015, Pay * 0.01 FROM @e;

-- ---------- Ca làm, lịch làm việc, chấm công ----------
DECLARE @shift uniqueidentifier = 'b0000000-0000-4000-8000-000000000001';
INSERT INTO ShiftTemplates (Id, Name, Code, StartTime, EndTime, BreakDurationMinutes, TotalWorkingHours, Description) VALUES
(@shift, N'Ca hành chính', N'HC', '08:30:00', '17:30:00', 60, 8, N'Thứ Hai đến thứ Sáu, nghỉ trưa 12:00 – 13:00.'),
(NEWID(), N'Ca tối', N'TOI', '18:00:00', '22:00:00', 0, 4, N'Trực khi phát hành sản phẩm.');

DECLARE @day TABLE (D date PRIMARY KEY);
WITH days AS (SELECT @from AS D UNION ALL SELECT DATEADD(day, 1, D) FROM days WHERE D < EOMONTH(@today))
INSERT INTO @day SELECT D FROM days WHERE DATEPART(weekday, D) <= 5 OPTION (MAXRECURSION 200);

INSERT INTO WorkSchedules (Id, EmployeeId, Date, ShiftTemplateId, Note)
SELECT NEWID(), e.Id, d.D, @shift, NULL FROM @e e CROSS JOIN @day d JOIN Employees x ON x.Id = e.Id WHERE d.D >= x.HireDate;

-- R: số 0–99 cố định theo người và ngày, nên mỗi lần tạo lại vẫn ra cùng kết quả
INSERT INTO Attendances (Id, EmployeeId, Date, CheckIn, CheckOut, Status, Note)
SELECT NEWID(), EmployeeId, Date,
       CASE WHEN R < 3 THEN NULL WHEN R < 13 THEN DATEADD(minute, 10 + R, '08:30') ELSE DATEADD(minute, -(R % 25), '08:30') END,
       CASE WHEN R < 3 THEN NULL ELSE DATEADD(minute, R % 30, '17:30') END,
       CASE WHEN R < 1 THEN N'absent' WHEN R < 3 THEN N'leave' WHEN R < 13 THEN N'late' ELSE N'completed' END,
       CASE WHEN R < 1 THEN N'Vắng' WHEN R < 3 THEN N'Nghỉ phép năm' WHEN R < 13 THEN CONCAT(N'Đi muộn ', 10 + R, N' phút - Ca: HC') ELSE N'Đúng giờ - Ca: HC' END
FROM (SELECT s.EmployeeId, s.Date, (CHECKSUM(HASHBYTES('SHA2_256', CONCAT(e.N, '|', CONVERT(char(8), s.Date, 112)))) & 0x7fffffff) % 100 AS R
      FROM WorkSchedules s JOIN @e e ON e.Id = s.EmployeeId WHERE s.Date <= @today) t;

-- ---------- Yêu cầu, làm thêm ----------
INSERT INTO Requests (Id, EmployeeId, Category, Title, Description, FromDate, ToDate, StartTime, EndTime, Status, ApprovedBy, CreatedAt)
SELECT NEWID(), e.Id, v.Category, v.Title, v.Description, DATEADD(day, v.StartIn, @today), DATEADD(day, v.StartIn + v.Days - 1, @today), v.T1, v.T2, v.Status,
       CASE WHEN v.Status = N'pending' THEN NULL ELSE @uHR END, DATEADD(hour, 9, CAST(DATEADD(day, v.SentAgo, @today) AS datetime2))
FROM (VALUES
(3, N'leave', N'Nghỉ phép năm', N'Về quê thăm gia đình.', 5, 2, NULL, NULL, N'pending', -1),
(6, N'leave', N'Nghỉ phép năm', N'Đi khám sức khoẻ.', 3, 1, NULL, NULL, N'pending', 0),
(4, N'ot', N'Đăng ký làm thêm giờ', N'Hoàn thành phiên bản mới.', 1, 1, '18:00', '20:00', N'pending', 0),
(8, N'business_trip', N'Đi gặp khách hàng', N'Giới thiệu sản phẩm tại Đà Nẵng.', -12, 2, NULL, NULL, N'approved', -18),
(2, N'proposal', N'Mua thêm màn hình', N'Phòng Kỹ thuật cần thêm 2 màn hình.', -9, 1, NULL, NULL, N'approved', -15),
(4, N'ot', N'Đăng ký làm thêm giờ', N'Sửa lỗi trước ngày phát hành.', -20, 1, '18:00', '21:00', N'approved', -21),
(7, N'incident', N'Quên chấm công', N'Quên chấm công buổi sáng.', -25, 1, NULL, NULL, N'approved', -24),
(8, N'leave', N'Nghỉ phép năm', N'Trùng lịch gặp khách hàng.', -30, 3, NULL, NULL, N'rejected', -35)
) v (N, Category, Title, Description, StartIn, Days, T1, T2, Status, SentAgo) JOIN @e e ON e.N = v.N;

INSERT INTO Overtimes (Id, EmployeeId, Date, Hours, Rate, Reason)
SELECT NEWID(), e.Id, DATEADD(day, v.D, DATEADD(month, v.M, @thisMonth)), v.Hours, 1.5, v.Reason
FROM (VALUES (4, -2, 14, 3, N'Sửa lỗi trước ngày phát hành'), (3, -2, 14, 2, N'Kiểm tra sản phẩm'), (4, -1, 9, 3, N'Cập nhật máy chủ'),
             (6, -1, 16, 2, N'Hoàn thành bộ ảnh giới thiệu'), (3, -1, 20, 2, N'Hỗ trợ khách hàng')) v (N, M, D, Hours, Reason) JOIN @e e ON e.N = v.N;

-- ---------- Thưởng phạt ----------
DECLARE @t1 uniqueidentifier = 'f0000000-0000-4000-8000-000000000001', @t2 uniqueidentifier = 'f0000000-0000-4000-8000-000000000002', @t3 uniqueidentifier = 'f0000000-0000-4000-8000-000000000003';
INSERT INTO RewardPenaltyTypes (Id, Name, Type, DefaultAmount, Level, Form, Description) VALUES
(@t1, N'Nhân viên của tháng', N'reward', 1000000, N'medium', N'bonus', N'Bình chọn hằng tháng.'),
(@t2, N'Hoàn thành dự án đúng hạn', N'reward', 2000000, N'high', N'bonus', N'Thưởng cho thành viên dự án.'),
(@t3, N'Đi muộn nhiều lần', N'penalty', 200000, N'low', N'fine', N'Đi muộn trên 3 lần trong tháng.');
INSERT INTO RewardPenalties (Id, EmployeeId, TypeId, AmountOverride, CustomReason, DecidedAt, DecidedBy)
SELECT NEWID(), e.Id, v.T, NULL, v.Reason, DATEADD(day, v.D, DATEADD(month, v.M, @thisMonth)), @uHR
FROM (VALUES (3, @t1, N'Xử lý nhanh yêu cầu của khách hàng.', -2, 24), (2, @t2, N'Bàn giao phiên bản 2.0 đúng hạn.', -1, 19), (5, @t1, N'Làm mới giao diện trang chủ.', -1, 24),
             (8, @t3, N'Đi muộn 4 lần trong tháng.', -1, 26), (6, @t1, N'Bộ ảnh giới thiệu được khách hàng khen.', 0, 0)) v (N, T, Reason, M, D) JOIN @e e ON e.N = v.N;

-- ---------- Khoá học ----------
DECLARE @k1 uniqueidentifier = 'c1000000-0000-4000-8000-000000000001', @k2 uniqueidentifier = 'c1000000-0000-4000-8000-000000000002';
INSERT INTO Courses (Id, Name, ClassCode, PassThreshold, CreatedAt) VALUES
(@k1, N'An toàn thông tin cơ bản', N'MAU-ATTT', 60, DATEADD(day, 5, @from)), (@k2, N'Kỹ năng làm việc nhóm', N'MAU-NHOM', 60, CAST(@thisMonth AS datetime2));
INSERT INTO CourseQuestions (Id, CourseId, Content, A, B, C, D, Correct) VALUES
(NEWID(), @k1, N'Nhận được email lạ xin mật khẩu, bạn làm gì?', N'Trả lời email', N'Báo cho bộ phận kỹ thuật', N'Bấm thử đường link', N'Gửi cho đồng nghiệp', N'B'),
(NEWID(), @k1, N'Mật khẩu nào an toàn hơn?', N'12345678', N'Ngày sinh', N'Một cụm từ dài, có chữ và số', N'Tên công ty', N'C'),
(NEWID(), @k1, N'Khi rời bàn làm việc, bạn nên làm gì?', N'Khoá màn hình', N'Để nguyên', N'Tắt đèn', N'Nhờ người khác trông', N'A'),
(NEWID(), @k2, N'Khi không đồng ý với đồng nghiệp, bạn nên làm gì?', N'Im lặng', N'Nói rõ lý do và lắng nghe', N'Tự làm theo ý mình', N'Bỏ việc đó', N'B'),
(NEWID(), @k2, N'Khi bị chậm việc, bạn nên làm gì?', N'Đợi người khác hỏi', N'Bỏ bớt việc', N'Báo sớm cho nhóm', N'Làm cho xong rồi mới nói', N'C');
INSERT INTO TrainingRecords (Id, EmployeeId, CourseId, Score, Status, EvaluatedBy, EvaluationNote)
SELECT NEWID(), e.Id, v.K, v.Score, v.Status, CASE WHEN v.Score IS NULL THEN NULL ELSE @uHR END, v.Note
FROM (VALUES (2, @k1, 100, N'completed', N'Đạt'), (3, @k1, 100, N'completed', N'Đạt'), (4, @k1, 66.67, N'completed', N'Đạt'), (5, @k1, 100, N'completed', N'Đạt'),
             (8, @k1, 33.33, N'failed', N'Cần học lại'), (6, @k2, NULL, N'in_progress', NULL), (7, @k2, NULL, N'in_progress', NULL)) v (N, K, Score, Status, Note) JOIN @e e ON e.N = v.N;
INSERT INTO CourseResults (EmployeeId, CourseId, QuestionId, Chosen, IsCorrect, AnsweredAt)
SELECT a.EmployeeId, a.CourseId, a.QuestionId, CASE WHEN a.Ok = 1 THEN a.Correct WHEN a.Correct = N'D' THEN N'A' ELSE N'D' END, a.Ok, DATEADD(day, 10, CAST(@from AS datetime2))
FROM (SELECT t.EmployeeId, t.CourseId, q.Id AS QuestionId, q.Correct,
             CAST(CASE WHEN ROW_NUMBER() OVER (PARTITION BY t.Id ORDER BY q.Content) <= ROUND(t.Score * 3 / 100, 0) THEN 1 ELSE 0 END AS bit) AS Ok
      FROM TrainingRecords t JOIN CourseQuestions q ON q.CourseId = t.CourseId WHERE t.Score IS NOT NULL) a;

-- ---------- Lương 2 tháng trước ----------
INSERT INTO PayrollRuns (Id, Period, Status) SELECT NEWID(), CONVERT(char(7), DATEADD(month, m, @thisMonth), 126), N'locked' FROM (VALUES (-2), (-1)) v (m);

DECLARE @s TABLE (Id uniqueidentifier, EmployeeId uniqueidentifier, RunId uniqueidentifier, Basic decimal(18,2), Ot decimal(18,2), Bonus decimal(18,2), Fine decimal(18,2), Insurance decimal(18,2), Worked int, Days int, Late int);
INSERT INTO @s
SELECT NEWID(), e.Id, r.Id, ROUND(e.Pay * a.Worked / a.Days, 0), ISNULL(ROUND(o.Hours * 1.5 * e.Pay / a.Days / 8, 0), 0), ISNULL(b.Bonus, 0), ISNULL(b.Fine, 0), ROUND(e.Pay * 0.105, 0), a.Worked, a.Days, a.Late
FROM @e e CROSS JOIN PayrollRuns r
CROSS APPLY (SELECT COUNT(*) AS Days, SUM(CASE WHEN Status = N'absent' THEN 0 ELSE 1 END) AS Worked, SUM(CASE WHEN Status = N'late' THEN 1 ELSE 0 END) AS Late
             FROM Attendances WHERE EmployeeId = e.Id AND CONVERT(char(7), Date, 126) = r.Period) a
OUTER APPLY (SELECT SUM(Hours) AS Hours FROM Overtimes WHERE EmployeeId = e.Id AND CONVERT(char(7), Date, 126) = r.Period) o
OUTER APPLY (SELECT SUM(CASE WHEN t.Type = N'reward' THEN t.DefaultAmount END) AS Bonus, SUM(CASE WHEN t.Type = N'penalty' THEN t.DefaultAmount END) AS Fine
             FROM RewardPenalties p JOIN RewardPenaltyTypes t ON t.Id = p.TypeId WHERE p.EmployeeId = e.Id AND CONVERT(char(7), p.DecidedAt, 126) = r.Period) b
WHERE a.Days > 0;

INSERT INTO Salaries (Id, EmployeeId, PayrollRunId, Gross, Net, Details)
SELECT Id, EmployeeId, RunId, Basic + 730000 + Ot + Bonus, Basic + 730000 + Ot + Bonus - Fine - Insurance, CONCAT(N'Công thực tế: ', Worked, N'/', Days, N' | Lần đi muộn: ', Late) FROM @s;
INSERT INTO SalaryItems (Id, SalaryId, Type, Amount, Note)
SELECT NEWID(), s.Id, i.Type, i.Amount, i.Note FROM @s s CROSS APPLY (VALUES
(N'basic', s.Basic, CONCAT(N'Lương theo ', s.Worked, N' công')), (N'allowance', 730000, N'Tiền ăn trưa'), (N'ot', s.Ot, N'Lương làm thêm giờ'),
(N'bonus', s.Bonus, N'Tiền thưởng'), (N'deduction', -s.Fine, N'Tiền phạt'), (N'insurance', -s.Insurance, N'Bảo hiểm (BHXH, BHYT, BHTN)')) i (Type, Amount, Note)
WHERE i.Amount <> 0;

-- ---------- Thông báo ----------
INSERT INTO Notifications (Id, CreatedAt, ActorId, ActionUrl, Type, Title, Content) VALUES
(NEWID(), DATEADD(hour, 8, CAST(@today AS datetime2)), @uHR, NULL, N'info', N'Chào mừng bạn đến với bản dùng thử', N'Mọi dữ liệu ở đây đều là dữ liệu mẫu. Bạn cứ xem thoải mái.'),
(NEWID(), DATEADD(day, -2, CAST(@today AS datetime2)), @uDev, NULL, N'info', N'Phiên bản mới đã phát hành', N'Phòng Kỹ thuật vừa phát hành phiên bản 2.0.'),
(NEWID(), DATEADD(day, -6, CAST(@today AS datetime2)), @uHR, NULL, N'info', N'Đã có phiếu lương tháng trước', N'Mọi người vào mục Lương để xem phiếu lương của mình.');
INSERT INTO UserNotifications (NotificationId, UserId, ReadAt)
SELECT n.Id, u.Id, CASE WHEN n.CreatedAt < @today THEN n.CreatedAt END FROM Notifications n CROSS JOIN Users u WHERE u.Id = @uHR;

COMMIT;
PRINT N'Đã tạo dữ liệu mẫu cho tài khoản dùng thử.';
