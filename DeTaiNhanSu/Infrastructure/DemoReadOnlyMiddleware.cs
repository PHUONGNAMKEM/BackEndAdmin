using System.Security.Claims;

namespace DeTaiNhanSu.Infrastructure
{
    /// <summary>
    /// Tài khoản dùng thử công khai: chỉ được xem, không được thêm / sửa / xoá.
    /// Bật bằng cấu hình Demo:ReadOnlyUsernames, nhiều tài khoản thì cách nhau bằng dấu phẩy
    /// (biến môi trường Demo__ReadOnlyUsernames=demo_hr). Để trống = tắt.
    /// Đặt sau UseAuthentication / UseAuthorization.
    /// </summary>
    public class DemoReadOnlyMiddleware
    {
        // Không ghi dữ liệu nghiệp vụ: đăng nhập, làm mới token, kết nối SignalR
        private static readonly PathString[] AllowedPaths =
            ["/api/Auth/login", "/api/Auth/refresh", "/hubs/auth", "/notificationHub", "/notificationHubTable"];

        // Ai cũng gọi được, và sẽ đặt lại mật khẩu theo email. Tài khoản demo nhìn thấy email của mọi người,
        // nên khi mở demo thì tắt hẳn chức năng này.
        private static readonly PathString ForgotPasswordPath = "/api/Auth/forgot-password";

        // Là GET nhưng gửi thông báo thử tới mọi nhân viên
        private static readonly PathString TestNotificationPath = "/api/Notifications/test-notification";

        private readonly RequestDelegate _next;
        private readonly HashSet<string> _usernames;

        public DemoReadOnlyMiddleware(RequestDelegate next, IConfiguration config)
        {
            _next = next;
            _usernames = (config["Demo:ReadOnlyUsernames"] ?? "")
                .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
                .ToHashSet(StringComparer.OrdinalIgnoreCase);
        }

        public Task InvokeAsync(HttpContext context)
        {
            if (_usernames.Count == 0) return _next(context);

            var request = context.Request;
            var isRead = HttpMethods.IsGet(request.Method) || HttpMethods.IsHead(request.Method) || HttpMethods.IsOptions(request.Method);
            if (!isRead && request.Path.StartsWithSegments(ForgotPasswordPath))
                return RejectAsync(context, "Hệ thống đang mở bản dùng thử nên tạm tắt quên mật khẩu. Hãy liên hệ quản trị viên.");

            var username = context.User.FindFirstValue(ClaimTypes.Name);
            if (username is null || !_usernames.Contains(username)) return _next(context);

            var isAllowed = isRead
                ? !request.Path.StartsWithSegments(TestNotificationPath)
                : AllowedPaths.Any(path => request.Path.StartsWithSegments(path));
            if (isAllowed) return _next(context);

            return RejectAsync(context, "Đây là tài khoản dùng thử, chỉ xem được, không thêm, sửa hay xoá được.");
        }

        private static Task RejectAsync(HttpContext context, string message)
        {
            context.Response.StatusCode = StatusCodes.Status403Forbidden;
            return context.Response.WriteAsJsonAsync(new
            {
                statusCode = StatusCodes.Status403Forbidden,
                message,
                data = (object?)null,
                success = false
            });
        }
    }
}
