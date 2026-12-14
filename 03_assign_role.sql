-- =====================================================================
-- Gán role cho một tài khoản vừa đăng ký (POST /api/Auth/register)
-- và gán phòng ban / chức vụ mặc định (bắt buộc để đăng nhập được).
-- Chạy sau 02_seed_roles_permissions.sql.
--
-- Lưu ý phân quyền của code: Admin chủ yếu quản lý tài khoản/role;
-- Phòng ban, Chức vụ, Hợp đồng... chỉ cho role HR / Manager.
-- => Nên tạo ít nhất 2 tài khoản: 1 Admin và 1 HR (chạy script này 2 lần).
-- =====================================================================
SET NOCOUNT ON;
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;

DECLARE @username nvarchar(100) = N'admin';
DECLARE @role     nvarchar(100) = N'Admin';   -- Admin | HR | Manager | Employee

IF NOT EXISTS (SELECT 1 FROM Roles WHERE Name = @role)
BEGIN
    RAISERROR(N'Role không tồn tại. Hãy chạy 02_seed_roles_permissions.sql trước.', 16, 1);
    RETURN;
END;

IF NOT EXISTS (SELECT 1 FROM Users WHERE UserName = @username)
BEGIN
    RAISERROR(N'Chưa có user này. Hãy gọi POST /api/Auth/register trước.', 16, 1);
    RETURN;
END;

UPDATE Users
SET RoleId = (SELECT Id FROM Roles WHERE Name = @role)
WHERE UserName = @username;

UPDATE e
SET DepartmentId = COALESCE(e.DepartmentId, (SELECT TOP 1 Id FROM Departments WHERE Name = N'Ban Giám Đốc')),
    PositionId   = COALESCE(e.PositionId,   (SELECT TOP 1 Id FROM Positions   WHERE Name = N'Quản trị hệ thống'))
FROM Employees e
JOIN Users u ON u.EmployeeId = e.Id
WHERE u.UserName = @username;

SELECT u.UserName, r.Name AS RoleName, d.Name AS Department, p.Name AS Position
FROM Users u
JOIN Roles r ON r.Id = u.RoleId
JOIN Employees e ON e.Id = u.EmployeeId
LEFT JOIN Departments d ON d.Id = e.DepartmentId
LEFT JOIN Positions p ON p.Id = e.PositionId
WHERE u.UserName = @username;
