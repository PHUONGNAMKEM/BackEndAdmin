-- =====================================================================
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
