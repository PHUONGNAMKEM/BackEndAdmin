-- =====================================================================
-- Tạo toàn bộ schema cho một database MỚI, sinh từ model EF hiện tại
-- (lệnh: dotnet ef dbcontext script).
-- Dùng file này THAY cho 'dotnet ef database update': chuỗi migration hiện tại
-- không chạy được trên DB trống (vd: cột Contracts.LastExpiryNotifyDate và bảng
-- CourseQuestions bị tạo 2 lần).
-- Cuối file đánh dấu mọi migration là đã chạy để các migration sau này vẫn dùng được.
-- KHÔNG chạy file này trên DB đã có dữ liệu (DB restore từ backup cũ).
-- =====================================================================

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

CREATE TABLE [Courses] (
    [Id] uniqueidentifier NOT NULL,
    [Name] nvarchar(max) NOT NULL,
    [ClassCode] nvarchar(50) NULL,
    [PassThreshold] int NOT NULL DEFAULT 70,
    [CreatedAt] datetime2 NOT NULL DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT [PK_Courses] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [DeviceStatuses] (
    [Id] int NOT NULL IDENTITY,
    [DeviceId] nvarchar(max) NOT NULL,
    [ConnectionId] nvarchar(max) NOT NULL,
    [IsAppOpen] bit NOT NULL,
    [LastUpdateTime] datetime2 NOT NULL,
    [FcmToken] nvarchar(max) NULL,
    CONSTRAINT [PK_DeviceStatuses] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [FcmTokens] (
    [Id] int NOT NULL IDENTITY,
    [UserId] nvarchar(max) NULL,
    [Token] nvarchar(max) NOT NULL,
    [UpdatedAt] datetime2 NOT NULL,
    CONSTRAINT [PK_FcmTokens] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [GlobalSettings] (
    [Id] uniqueidentifier NOT NULL,
    [Key] nvarchar(100) NOT NULL,
    [Value] nvarchar(max) NOT NULL,
    [Description] nvarchar(max) NULL,
    CONSTRAINT [PK_GlobalSettings] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [PayrollRuns] (
    [Id] uniqueidentifier NOT NULL,
    [Period] nvarchar(7) NOT NULL,
    [Status] nvarchar(max) NOT NULL,
    CONSTRAINT [PK_PayrollRuns] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [Permissions] (
    [Id] uniqueidentifier NOT NULL,
    [Code] nvarchar(100) NOT NULL,
    [Description] nvarchar(max) NULL,
    CONSTRAINT [PK_Permissions] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [Positions] (
    [Id] uniqueidentifier NOT NULL,
    [Name] nvarchar(100) NOT NULL,
    [Level] nvarchar(max) NULL,
    CONSTRAINT [PK_Positions] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [RewardPenaltyTypes] (
    [Id] uniqueidentifier NOT NULL,
    [Name] nvarchar(max) NOT NULL,
    [Type] nvarchar(32) NOT NULL,
    [DefaultAmount] decimal(18,2) NULL,
    [Level] nvarchar(32) NOT NULL,
    [Form] nvarchar(32) NOT NULL,
    [Description] nvarchar(max) NULL,
    CONSTRAINT [PK_RewardPenaltyTypes] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [Roles] (
    [Id] uniqueidentifier NOT NULL,
    [Name] nvarchar(100) NOT NULL,
    [Description] nvarchar(max) NULL,
    CONSTRAINT [PK_Roles] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [ShiftTemplates] (
    [Id] uniqueidentifier NOT NULL,
    [Name] nvarchar(max) NOT NULL,
    [Code] nvarchar(max) NOT NULL,
    [StartTime] time NOT NULL,
    [EndTime] time NOT NULL,
    [BreakDurationMinutes] int NOT NULL,
    [TotalWorkingHours] decimal(18,2) NOT NULL,
    [Description] nvarchar(max) NULL,
    CONSTRAINT [PK_ShiftTemplates] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [CourseQuestions] (
    [Id] uniqueidentifier NOT NULL,
    [CourseId] uniqueidentifier NOT NULL,
    [Content] nvarchar(max) NOT NULL,
    [A] nvarchar(max) NOT NULL,
    [B] nvarchar(max) NOT NULL,
    [C] nvarchar(max) NOT NULL,
    [D] nvarchar(max) NOT NULL,
    [Correct] nvarchar(max) NOT NULL,
    CONSTRAINT [PK_CourseQuestions] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_CourseQuestions_Courses_CourseId] FOREIGN KEY ([CourseId]) REFERENCES [Courses] ([Id]) ON DELETE CASCADE
);
GO


CREATE TABLE [RolePermissions] (
    [RoleId] uniqueidentifier NOT NULL,
    [PermissionId] uniqueidentifier NOT NULL,
    CONSTRAINT [PK_RolePermissions] PRIMARY KEY ([RoleId], [PermissionId]),
    CONSTRAINT [FK_RolePermissions_Permissions_PermissionId] FOREIGN KEY ([PermissionId]) REFERENCES [Permissions] ([Id]) ON DELETE CASCADE,
    CONSTRAINT [FK_RolePermissions_Roles_RoleId] FOREIGN KEY ([RoleId]) REFERENCES [Roles] ([Id]) ON DELETE CASCADE
);
GO


CREATE TABLE [CourseResults] (
    [EmployeeId] uniqueidentifier NOT NULL,
    [CourseId] uniqueidentifier NOT NULL,
    [QuestionId] uniqueidentifier NOT NULL,
    [Chosen] nvarchar(1) NOT NULL,
    [IsCorrect] bit NOT NULL,
    [AnsweredAt] datetime2 NOT NULL DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT [PK_CourseResults] PRIMARY KEY ([EmployeeId], [CourseId], [QuestionId]),
    CONSTRAINT [FK_CourseResults_CourseQuestions_QuestionId] FOREIGN KEY ([QuestionId]) REFERENCES [CourseQuestions] ([Id]) ON DELETE CASCADE,
    CONSTRAINT [FK_CourseResults_Courses_CourseId] FOREIGN KEY ([CourseId]) REFERENCES [Courses] ([Id])
);
GO


CREATE TABLE [Attendances] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [Date] date NOT NULL,
    [CheckIn] time NULL,
    [CheckOut] time NULL,
    [Status] nvarchar(max) NOT NULL,
    [Note] nvarchar(max) NULL,
    CONSTRAINT [PK_Attendances] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [AuditLogs] (
    [Id] uniqueidentifier NOT NULL,
    [UserId] uniqueidentifier NOT NULL,
    [Action] nvarchar(200) NOT NULL,
    [TableName] nvarchar(max) NULL,
    [RecordId] nvarchar(max) NULL,
    [Description] nvarchar(max) NULL,
    [IPAddress] nvarchar(max) NULL,
    [CreatedAt] datetime2 NOT NULL,
    CONSTRAINT [PK_AuditLogs] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [Contracts] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [ContractNumber] nvarchar(100) NOT NULL,
    [Title] nvarchar(max) NULL,
    [Type] nvarchar(max) NOT NULL,
    [SignedDate] date NULL,
    [StartDate] date NOT NULL,
    [EndDate] date NULL,
    [WorkType] nvarchar(max) NOT NULL,
    [BasicSalary] decimal(18,2) NOT NULL,
    [InsuranceSalary] decimal(18,2) NULL,
    [RepresentativeId] uniqueidentifier NULL,
    [Status] nvarchar(max) NOT NULL,
    [AttachmentUrl] nvarchar(max) NULL,
    [Notes] nvarchar(max) NULL,
    [LastExpiryNotifyDate] date NULL,
    CONSTRAINT [PK_Contracts] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [Departments] (
    [Id] uniqueidentifier NOT NULL,
    [Name] nvarchar(100) NOT NULL,
    [Description] nvarchar(max) NULL,
    [ManagerId] uniqueidentifier NULL,
    CONSTRAINT [PK_Departments] PRIMARY KEY ([Id])
);
GO


CREATE TABLE [Employees] (
    [Id] uniqueidentifier NOT NULL,
    [Code] nvarchar(50) NOT NULL,
    [FullName] nvarchar(100) NOT NULL,
    [Gender] int NULL,
    [Dob] date NULL,
    [Cccd] nvarchar(450) NULL,
    [Email] nvarchar(100) NOT NULL,
    [Phone] nvarchar(20) NULL,
    [Address] nvarchar(max) NULL,
    [HireDate] date NOT NULL,
    [DepartmentId] uniqueidentifier NULL,
    [PositionId] uniqueidentifier NULL,
    [Status] nvarchar(max) NOT NULL,
    [AvatarUrl] nvarchar(max) NULL,
    [IsDeleted] bit NOT NULL,
    [DeletedAt] datetime2 NULL,
    CONSTRAINT [PK_Employees] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_Employees_Departments_DepartmentId] FOREIGN KEY ([DepartmentId]) REFERENCES [Departments] ([Id]) ON DELETE NO ACTION,
    CONSTRAINT [FK_Employees_Positions_PositionId] FOREIGN KEY ([PositionId]) REFERENCES [Positions] ([Id]) ON DELETE NO ACTION
);
GO


CREATE TABLE [InsuranceProfiles] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [Bhxh] decimal(18,2) NULL,
    [Bhyt] decimal(18,2) NULL,
    [Bhtn] decimal(18,2) NULL,
    CONSTRAINT [PK_InsuranceProfiles] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_InsuranceProfiles_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE CASCADE
);
GO


CREATE TABLE [Overtimes] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [Date] date NOT NULL,
    [Hours] decimal(5,2) NOT NULL,
    [Rate] decimal(5,2) NOT NULL,
    [Reason] nvarchar(max) NULL,
    CONSTRAINT [PK_Overtimes] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_Overtimes_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE CASCADE
);
GO


CREATE TABLE [Salaries] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [PayrollRunId] uniqueidentifier NOT NULL,
    [Gross] decimal(18,2) NOT NULL,
    [Net] decimal(18,2) NOT NULL,
    [Details] nvarchar(max) NULL,
    CONSTRAINT [PK_Salaries] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_Salaries_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE CASCADE,
    CONSTRAINT [FK_Salaries_PayrollRuns_PayrollRunId] FOREIGN KEY ([PayrollRunId]) REFERENCES [PayrollRuns] ([Id]) ON DELETE CASCADE
);
GO


CREATE TABLE [Users] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [UserName] nvarchar(100) NOT NULL,
    [PasswordHash] nvarchar(max) NOT NULL,
    [RoleId] uniqueidentifier NOT NULL,
    [Status] nvarchar(max) NOT NULL,
    [LastLoginAt] datetime2 NULL,
    [RefreshToken] nvarchar(max) NULL,
    [RefreshTokenExpire] datetime2 NULL,
    [MustChangePassword] bit NOT NULL,
    [TempPasswordExpireAt] datetime2 NULL,
    [LastPasswordChangedAt] datetime2 NULL,
    [is_first_login] bit NOT NULL,
    CONSTRAINT [PK_Users] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_Users_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE CASCADE,
    CONSTRAINT [FK_Users_Roles_RoleId] FOREIGN KEY ([RoleId]) REFERENCES [Roles] ([Id]) ON DELETE CASCADE
);
GO


CREATE TABLE [WorkSchedules] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [Date] date NOT NULL,
    [ShiftTemplateId] uniqueidentifier NOT NULL,
    [Note] nvarchar(max) NULL,
    CONSTRAINT [PK_WorkSchedules] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_WorkSchedules_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE CASCADE,
    CONSTRAINT [FK_WorkSchedules_ShiftTemplates_ShiftTemplateId] FOREIGN KEY ([ShiftTemplateId]) REFERENCES [ShiftTemplates] ([Id]) ON DELETE CASCADE
);
GO


CREATE TABLE [SalaryItems] (
    [Id] uniqueidentifier NOT NULL,
    [SalaryId] uniqueidentifier NOT NULL,
    [Type] nvarchar(max) NOT NULL,
    [Amount] decimal(18,2) NOT NULL,
    [Note] nvarchar(max) NULL,
    CONSTRAINT [PK_SalaryItems] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_SalaryItems_Salaries_SalaryId] FOREIGN KEY ([SalaryId]) REFERENCES [Salaries] ([Id]) ON DELETE CASCADE
);
GO


CREATE TABLE [Notifications] (
    [Id] uniqueidentifier NOT NULL,
    [CreatedAt] datetime2 NOT NULL DEFAULT (DATEADD(hour, 7, SYSUTCDATETIME())),
    [ActorId] uniqueidentifier NULL,
    [ActionUrl] nvarchar(500) NULL,
    [Type] nvarchar(50) NOT NULL,
    [Title] nvarchar(255) NOT NULL,
    [Content] nvarchar(max) NOT NULL,
    CONSTRAINT [PK_Notifications] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_Notifications_Users_ActorId] FOREIGN KEY ([ActorId]) REFERENCES [Users] ([Id]) ON DELETE NO ACTION
);
GO


CREATE TABLE [Policies] (
    [Id] uniqueidentifier NOT NULL,
    [Title] nvarchar(max) NOT NULL,
    [Category] nvarchar(50) NOT NULL,
    [Description] nvarchar(max) NULL,
    [Content] nvarchar(max) NULL,
    [AttachmentUrl] nvarchar(max) NULL,
    [EffectiveDate] date NULL,
    [ExpiredDate] date NULL,
    [CreatedBy] uniqueidentifier NULL,
    [CreatedAt] datetime2 NOT NULL,
    [Version] nvarchar(max) NULL,
    CONSTRAINT [PK_Policies] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_Policies_Users_CreatedBy] FOREIGN KEY ([CreatedBy]) REFERENCES [Users] ([Id]) ON DELETE NO ACTION
);
GO


CREATE TABLE [Requests] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [Category] nvarchar(max) NOT NULL,
    [Title] nvarchar(300) NOT NULL,
    [Description] nvarchar(max) NULL,
    [FromDate] date NULL,
    [ToDate] date NULL,
    [StartTime] time NULL,
    [EndTime] time NULL,
    [AttachmentUrl] nvarchar(max) NULL,
    [Status] nvarchar(max) NOT NULL,
    [ApprovedBy] uniqueidentifier NULL,
    [CreatedAt] datetime2 NOT NULL,
    CONSTRAINT [PK_Requests] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_Requests_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE CASCADE,
    CONSTRAINT [FK_Requests_Users_ApprovedBy] FOREIGN KEY ([ApprovedBy]) REFERENCES [Users] ([Id]) ON DELETE NO ACTION
);
GO


CREATE TABLE [RewardPenalties] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [TypeId] uniqueidentifier NOT NULL,
    [AmountOverride] decimal(18,2) NULL,
    [CustomReason] nvarchar(max) NULL,
    [DecidedAt] date NOT NULL,
    [DecidedBy] uniqueidentifier NOT NULL,
    CONSTRAINT [PK_RewardPenalties] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_RewardPenalties_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE CASCADE,
    CONSTRAINT [FK_RewardPenalties_RewardPenaltyTypes_TypeId] FOREIGN KEY ([TypeId]) REFERENCES [RewardPenaltyTypes] ([Id]) ON DELETE CASCADE,
    CONSTRAINT [FK_RewardPenalties_Users_DecidedBy] FOREIGN KEY ([DecidedBy]) REFERENCES [Users] ([Id]) ON DELETE NO ACTION
);
GO


CREATE TABLE [TrainingRecords] (
    [Id] uniqueidentifier NOT NULL,
    [EmployeeId] uniqueidentifier NOT NULL,
    [CourseId] uniqueidentifier NOT NULL,
    [Score] decimal(18,2) NULL,
    [Status] nvarchar(max) NOT NULL,
    [EvaluatedBy] uniqueidentifier NULL,
    [EvaluationNote] nvarchar(max) NULL,
    CONSTRAINT [PK_TrainingRecords] PRIMARY KEY ([Id]),
    CONSTRAINT [FK_TrainingRecords_Courses_CourseId] FOREIGN KEY ([CourseId]) REFERENCES [Courses] ([Id]) ON DELETE NO ACTION,
    CONSTRAINT [FK_TrainingRecords_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE NO ACTION,
    CONSTRAINT [FK_TrainingRecords_Users_EvaluatedBy] FOREIGN KEY ([EvaluatedBy]) REFERENCES [Users] ([Id]) ON DELETE SET NULL
);
GO


CREATE TABLE [UserNotifications] (
    [NotificationId] uniqueidentifier NOT NULL,
    [UserId] uniqueidentifier NOT NULL,
    [ReadAt] datetime2 NULL,
    CONSTRAINT [PK_UserNotifications] PRIMARY KEY ([NotificationId], [UserId]),
    CONSTRAINT [FK_UserNotifications_Notifications_NotificationId] FOREIGN KEY ([NotificationId]) REFERENCES [Notifications] ([Id]) ON DELETE CASCADE,
    CONSTRAINT [FK_UserNotifications_Users_UserId] FOREIGN KEY ([UserId]) REFERENCES [Users] ([Id]) ON DELETE CASCADE
);
GO


CREATE UNIQUE INDEX [IX_Attendances_EmployeeId_Date] ON [Attendances] ([EmployeeId], [Date]);
GO


CREATE INDEX [IX_AuditLogs_CreatedAt] ON [AuditLogs] ([CreatedAt]);
GO


CREATE INDEX [IX_AuditLogs_UserId] ON [AuditLogs] ([UserId]);
GO


CREATE UNIQUE INDEX [IX_Contracts_ContractNumber] ON [Contracts] ([ContractNumber]);
GO


CREATE INDEX [IX_Contracts_EmployeeId] ON [Contracts] ([EmployeeId]);
GO


CREATE INDEX [IX_Contracts_RepresentativeId] ON [Contracts] ([RepresentativeId]);
GO


CREATE INDEX [IX_CourseQuestions_CourseId] ON [CourseQuestions] ([CourseId]);
GO


CREATE INDEX [IX_CourseResults_CourseId] ON [CourseResults] ([CourseId]);
GO


CREATE INDEX [IX_CourseResults_QuestionId] ON [CourseResults] ([QuestionId]);
GO


CREATE UNIQUE INDEX [IX_Courses_ClassCode] ON [Courses] ([ClassCode]) WHERE [ClassCode] IS NOT NULL AND [ClassCode] <> '';
GO


CREATE INDEX [IX_Departments_ManagerId] ON [Departments] ([ManagerId]);
GO


CREATE UNIQUE INDEX [IX_Employees_Cccd] ON [Employees] ([Cccd]) WHERE [Cccd] IS NOT NULL;
GO


CREATE UNIQUE INDEX [IX_Employees_Code] ON [Employees] ([Code]);
GO


CREATE INDEX [IX_Employees_DepartmentId] ON [Employees] ([DepartmentId]);
GO


CREATE UNIQUE INDEX [IX_Employees_Email] ON [Employees] ([Email]);
GO


CREATE INDEX [IX_Employees_PositionId] ON [Employees] ([PositionId]);
GO


CREATE UNIQUE INDEX [IX_GlobalSettings_Key] ON [GlobalSettings] ([Key]);
GO


CREATE INDEX [IX_InsuranceProfiles_EmployeeId] ON [InsuranceProfiles] ([EmployeeId]);
GO


CREATE INDEX [IX_Notifications_ActorId] ON [Notifications] ([ActorId]);
GO


CREATE INDEX [IX_Overtimes_EmployeeId] ON [Overtimes] ([EmployeeId]);
GO


CREATE UNIQUE INDEX [IX_PayrollRuns_Period] ON [PayrollRuns] ([Period]);
GO


CREATE UNIQUE INDEX [IX_Permissions_Code] ON [Permissions] ([Code]);
GO


CREATE INDEX [IX_Policies_CreatedBy] ON [Policies] ([CreatedBy]);
GO


CREATE INDEX [IX_Requests_ApprovedBy] ON [Requests] ([ApprovedBy]);
GO


CREATE INDEX [IX_Requests_EmployeeId] ON [Requests] ([EmployeeId]);
GO


CREATE INDEX [IX_RewardPenalties_DecidedBy] ON [RewardPenalties] ([DecidedBy]);
GO


CREATE INDEX [IX_RewardPenalties_EmployeeId] ON [RewardPenalties] ([EmployeeId]);
GO


CREATE INDEX [IX_RewardPenalties_TypeId] ON [RewardPenalties] ([TypeId]);
GO


CREATE INDEX [IX_RolePermissions_PermissionId] ON [RolePermissions] ([PermissionId]);
GO


CREATE UNIQUE INDEX [IX_Roles_Name] ON [Roles] ([Name]);
GO


CREATE UNIQUE INDEX [IX_Salaries_EmployeeId_PayrollRunId] ON [Salaries] ([EmployeeId], [PayrollRunId]);
GO


CREATE INDEX [IX_Salaries_PayrollRunId] ON [Salaries] ([PayrollRunId]);
GO


CREATE INDEX [IX_SalaryItems_SalaryId] ON [SalaryItems] ([SalaryId]);
GO


CREATE INDEX [IX_TrainingRecords_CourseId] ON [TrainingRecords] ([CourseId]);
GO


CREATE UNIQUE INDEX [IX_TrainingRecords_EmployeeId_CourseId] ON [TrainingRecords] ([EmployeeId], [CourseId]);
GO


CREATE INDEX [IX_TrainingRecords_EvaluatedBy] ON [TrainingRecords] ([EvaluatedBy]);
GO


CREATE INDEX [IX_UserNotifications_UserId] ON [UserNotifications] ([UserId]);
GO


CREATE UNIQUE INDEX [IX_Users_EmployeeId] ON [Users] ([EmployeeId]);
GO


CREATE INDEX [IX_Users_RoleId] ON [Users] ([RoleId]);
GO


CREATE UNIQUE INDEX [IX_Users_UserName] ON [Users] ([UserName]);
GO


CREATE INDEX [IX_WorkSchedules_Employee_Date] ON [WorkSchedules] ([EmployeeId], [Date]);
GO


CREATE INDEX [IX_WorkSchedules_ShiftTemplateId] ON [WorkSchedules] ([ShiftTemplateId]);
GO


ALTER TABLE [Attendances] ADD CONSTRAINT [FK_Attendances_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE CASCADE;
GO


ALTER TABLE [AuditLogs] ADD CONSTRAINT [FK_AuditLogs_Users_UserId] FOREIGN KEY ([UserId]) REFERENCES [Users] ([Id]) ON DELETE CASCADE;
GO


ALTER TABLE [Contracts] ADD CONSTRAINT [FK_Contracts_Employees_EmployeeId] FOREIGN KEY ([EmployeeId]) REFERENCES [Employees] ([Id]) ON DELETE CASCADE;
GO


ALTER TABLE [Contracts] ADD CONSTRAINT [FK_Contracts_Users_RepresentativeId] FOREIGN KEY ([RepresentativeId]) REFERENCES [Users] ([Id]) ON DELETE NO ACTION;
GO


ALTER TABLE [Departments] ADD CONSTRAINT [FK_Departments_Employees_ManagerId] FOREIGN KEY ([ManagerId]) REFERENCES [Employees] ([Id]) ON DELETE NO ACTION;
GO



GO

IF OBJECT_ID(N'[__EFMigrationsHistory]') IS NULL
BEGIN
    CREATE TABLE [__EFMigrationsHistory] (
        [MigrationId] nvarchar(150) NOT NULL,
        [ProductVersion] nvarchar(32) NOT NULL,
        CONSTRAINT [PK___EFMigrationsHistory] PRIMARY KEY ([MigrationId])
    );
END;
GO

INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
SELECT v.MigrationId, N'9.0.9' FROM (VALUES
    (N'20250929160910_InitialCreate'),
    (N'20250930051611_AddUserRefreshToken'),
    (N'20251009162430_UpdateChangeAndResetPassword'),
    (N'20251013150934_AddIsFirstLoginProperty'),
    (N'20251016015658_AddDocSeqAndUniqueContractNumber'),
    (N'20251016050726_AddEmailBackgroundService'),
    (N'20251016064155_FixDecimalPrecision_And_OtherChanges'),
    (N'20251028042230_Add_StartTime_And_EndTime'),
    (N'20251028042812_Remove_StartTime_And_EndTime'),
    (N'20251028042915_Add_StartTime_And_EndTime_To_Requests'),
    (N'20251028073308_ApplyGlobalSettingsAndTrainingUpdates'),
    (N'20251102102919_Init_TrainingMinimal'),
    (N'20251102105132_NewCourse'),
    (N'20251102105835_NewCourse1'),
    (N'20251102110903_NewCourse2'),
    (N'20251102112459_setup firebase'),
    (N'20251112143452_them thuoc tinh cho notification'),
    (N'20251112152846_them bang usernotification'),
    (N'20251122074236_Fix_Relation_Final'),
    (N'20251125105842_AddShiftTemplate_UpdateWorkSchedule'),
    (N'20251210104019_AddSoftDeleteEmp')
) AS v(MigrationId)
WHERE NOT EXISTS (SELECT 1 FROM [__EFMigrationsHistory] h WHERE h.MigrationId = v.MigrationId);
GO

-- Sequence sinh số hợp đồng (HD-000001...). Migration AddDocSeqAndUniqueContractNumber tạo bằng SQL tay
-- nên không có trong script EF; thiếu nó thì tạo hợp đồng lỗi 500.
IF NOT EXISTS (SELECT 1 FROM sys.sequences WHERE name = 'DocSeq' AND SCHEMA_NAME(schema_id) = 'dbo')
    EXEC('CREATE SEQUENCE dbo.DocSeq AS int START WITH 1 INCREMENT BY 1;');
GO
