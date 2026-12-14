-- =====================================================================
-- Seed tối thiểu cho một database MỚI (không có bản backup dữ liệu cũ).
-- Chạy SAU 00_create_schema.sql (hoặc trên DB mới đã có schema).
-- Script chạy lại nhiều lần vẫn an toàn (chỉ thêm cái còn thiếu).
-- =====================================================================
SET NOCOUNT ON;
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;

-- 1) Roles mà code đang dùng trong [Authorize(Roles = ...)]
DECLARE @roles TABLE (Name nvarchar(100), Description nvarchar(200));
INSERT @roles VALUES
    (N'Admin',    N'Quản trị hệ thống'),
    (N'HR',       N'Phòng nhân sự'),
    (N'Manager',  N'Quản lý phòng ban'),
    (N'Employee', N'Nhân viên'),
    (N'User',     N'Role mặc định khi đăng ký qua /api/Auth/register');

INSERT INTO Roles (Id, Name, Description)
SELECT NEWID(), r.Name, r.Description
FROM @roles r
WHERE NOT EXISTS (SELECT 1 FROM Roles x WHERE x.Name = r.Name);

-- 2) Permission codes mà code đang dùng trong [HasPermission("...")]
DECLARE @perms TABLE (Code nvarchar(100));
INSERT @perms VALUES
    (N'Contracts.View'),          (N'Contracts.Manage'),
    (N'Departments.View'),        (N'Departments.Manage'),
    (N'Employees.View'),          (N'Employees.Manage'),
    (N'Positions.View'),          (N'Positions.Manage'),
    (N'RewardPenaltyTypes.View'), (N'RewardPenaltyTypes.Manage'),
    (N'Users.View'),              (N'Users.Manage');

INSERT INTO Permissions (Id, Code, Description)
SELECT NEWID(), p.Code, NULL
FROM @perms p
WHERE NOT EXISTS (SELECT 1 FROM Permissions x WHERE x.Code = p.Code);

-- 3) Admin và HR có toàn bộ permission
INSERT INTO RolePermissions (RoleId, PermissionId)
SELECT r.Id, p.Id
FROM Roles r CROSS JOIN Permissions p
WHERE r.Name IN (N'Admin', N'HR')
  AND NOT EXISTS (SELECT 1 FROM RolePermissions rp WHERE rp.RoleId = r.Id AND rp.PermissionId = p.Id);

-- 4) "System user" BẮT BUỘC: AuditSaveChangesInterceptor ghi AuditLogs.UserId = 95149717-...
--    cho mọi thao tác không có người đăng nhập (đăng ký, job nền...). Thiếu dòng này
--    thì /api/Auth/register và các job ghi DB sẽ lỗi FK_AuditLogs_Users_UserId.
--    Employee để IsDeleted = 1 (ẩn khỏi danh sách), User để 'locked' + không có mật khẩu => không đăng nhập được.
DECLARE @sysUserId uniqueidentifier = '95149717-529B-499C-82D2-1CC47D0B01C9';
DECLARE @sysEmpId  uniqueidentifier = '95149717-0000-0000-0000-000000000001';
IF NOT EXISTS (SELECT 1 FROM Employees WHERE Id = @sysEmpId)
    INSERT INTO Employees (Id, Code, FullName, Email, HireDate, Status, IsDeleted)
    VALUES (@sysEmpId, N'SYSTEM', N'Hệ thống', N'system@localhost', CAST(GETDATE() AS date), N'inactive', 1);
IF NOT EXISTS (SELECT 1 FROM Users WHERE Id = @sysUserId)
    INSERT INTO Users (Id, EmployeeId, UserName, PasswordHash, RoleId, Status, MustChangePassword, is_first_login)
    VALUES (@sysUserId, @sysEmpId, N'__system__', N'', (SELECT Id FROM Roles WHERE Name = N'Admin'), N'locked', 0, 0);

-- 5) Phòng ban + chức vụ mặc định cho admin.
--    /api/Auth/login đọc Employee.Department.Name và Employee.Position.Name (không check null)
--    => nhân viên chưa có phòng ban/chức vụ sẽ đăng nhập bị lỗi 500.
IF NOT EXISTS (SELECT 1 FROM Departments WHERE Name = N'Ban Giám Đốc')
    INSERT INTO Departments (Id, Name, Description) VALUES (NEWID(), N'Ban Giám Đốc', N'Tạo bởi script seed');
IF NOT EXISTS (SELECT 1 FROM Positions WHERE Name = N'Quản trị hệ thống')
    INSERT INTO Positions (Id, Name, Level) VALUES (NEWID(), N'Quản trị hệ thống', NULL);

-- 6) Cấu hình chấm công (bảng GlobalSettings). Giá trị = mặc định trong AttendanceController.
--    Thiếu ABSENT_MARK_THRESHOLD_TIME thì API update-mark-absent-time báo "Không tìm thấy cấu hình trong DB";
--    thiếu AUTO_CHECKOUT_TIME thì đổi giờ auto checkout không lưu lại được.
MERGE GlobalSettings AS t
USING (VALUES
    (N'CHECKIN_TOLERANCE_MINUTES',     N'5',               N'Số phút đi trễ cho phép khi check-in'),
    (N'ABSENT_MARK_THRESHOLD_TIME',    N'10:00',           N'Sau giờ này chưa check-in thì đánh vắng (HH:mm)'),
    (N'EARLY_LEAVE_TOLERANCE_MINUTES', N'5',               N'Số phút về sớm cho phép'),
    (N'SEVERE_EARLY_LEAVE_MINUTES',    N'10',              N'Về sớm quá số phút này thì tính vi phạm nặng'),
    (N'AUTO_CHECKOUT_TIME',            N'23:59',           N'Giờ tự động check-out (HH:mm)'),
    (N'WEEKEND_DAYS',                  N'Saturday,Sunday', N'Ngày nghỉ cuối tuần (tên thứ tiếng Anh, cách nhau dấu phẩy)')
) AS s ([Key], [Value], [Description])
ON t.[Key] = s.[Key]
WHEN NOT MATCHED THEN INSERT (Id, [Key], [Value], [Description]) VALUES (NEWID(), s.[Key], s.[Value], s.[Description]);

-- 7) Tạo tài khoản admin đầu tiên:
--    a) Gọi POST /api/Auth/register (Swagger) với body:
--       { "username": "admin", "password": "<mật khẩu>", "fullName": "Quản trị viên", "email": "<email>" }
--    b) Chạy 03_assign_role.sql để gán role (nên tạo 1 Admin + 1 HR).

SELECT Name FROM Roles ORDER BY Name;
SELECT COUNT(*) AS PermissionCount FROM Permissions;
