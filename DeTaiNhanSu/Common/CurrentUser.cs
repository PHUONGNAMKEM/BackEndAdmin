using System.Security.Claims;
using DeTaiNhanSu.DbContextProject;
using Microsoft.EntityFrameworkCore;

namespace DeTaiNhanSu.Common
{
    /// <summary>
    /// Tiện ích đọc thông tin người đang đăng nhập (từ JWT) để kiểm tra quyền truy cập dữ liệu.
    /// - "Staff" = HR, Admin, Manager: được xem dữ liệu của mọi nhân viên (như web admin đang dùng).
    /// - Các role khác (Employee...): chỉ được xem / thao tác dữ liệu của chính mình.
    /// </summary>
    public static class CurrentUser
    {
        /// <summary>Danh sách role dùng trong [Authorize(Roles = CurrentUser.StaffRoles)].</summary>
        public const string StaffRoles = "HR, Admin, Manager";

        public static bool IsStaff(this ClaimsPrincipal user)
            => user.IsInRole("HR") || user.IsInRole("Admin") || user.IsInRole("Manager");

        public static Guid? GetUserId(this ClaimsPrincipal user)
            => Guid.TryParse(user.FindFirstValue(ClaimTypes.NameIdentifier), out var id) ? id : null;

        /// <summary>EmployeeId gắn với tài khoản đang đăng nhập (null nếu không có).</summary>
        public static async Task<Guid?> GetEmployeeIdAsync(this ClaimsPrincipal user, AppDbContext db, CancellationToken ct = default)
        {
            var userId = user.GetUserId();
            if (userId is null) return null;

            var employeeId = await db.Users.AsNoTracking()
                .Where(u => u.Id == userId)
                .Select(u => (Guid?)u.EmployeeId)
                .FirstOrDefaultAsync(ct);

            return employeeId == Guid.Empty ? null : employeeId;
        }

        /// <summary>True nếu là Staff, hoặc employeeId chính là nhân viên của tài khoản đang đăng nhập.</summary>
        public static async Task<bool> CanAccessEmployeeAsync(this ClaimsPrincipal user, AppDbContext db, Guid employeeId, CancellationToken ct = default)
        {
            if (user.IsStaff()) return true;
            var own = await user.GetEmployeeIdAsync(db, ct);
            return own.HasValue && own.Value == employeeId;
        }
    }
}
