using System.Security.Claims;
using System.Text.Json;
using DeTaiNhanSu.Services.Log;

namespace DeTaiNhanSu.Infrastructure
{
    /// <summary>
    /// Tài khoản dùng thử công khai: chạy trên một database riêng chỉ có dữ liệu mẫu, và chỉ được xem.
    /// Cấu hình:
    ///   Demo:ReadOnlyUsernames  tên tài khoản, nhiều tài khoản thì cách nhau bằng dấu phẩy. Để trống = tắt.
    ///   ConnectionStrings:Demo  database mẫu (deploy/vps-ubuntu/setup-demo-db.sh tạo ra).
    /// Thiếu ConnectionStrings:Demo thì tài khoản dùng thử bị khoá, không bao giờ rơi về database thật.
    /// </summary>
    public class DemoAccount(IConfiguration config)
    {
        private const string LoginFlag = "DemoAccount.Login";
        private static readonly PathString LoginPath = "/api/Auth/login";
        private static readonly PathString ForgotPasswordPath = "/api/Auth/forgot-password";

        private readonly HashSet<string> _usernames = (config["Demo:ReadOnlyUsernames"] ?? "")
            .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .ToHashSet(StringComparer.OrdinalIgnoreCase);

        public string? ConnectionString { get; } = config.GetConnectionString("Demo");

        public bool IsEnabled => _usernames.Count > 0;

        private bool IsDemoName(string? username) => username is not null && _usernames.Contains(username.Trim());

        /// <summary>Request này có phải của tài khoản dùng thử không.</summary>
        public bool IsDemo(HttpContext? context)
        {
            if (!IsEnabled || context is null) return false;

            // Hai chức năng này dành cho người chưa đăng nhập. Trình duyệt có thể vẫn gửi kèm token cũ
            // của tài khoản dùng thử, nên không xét theo token.
            if (context.Request.Path.StartsWithSegments(LoginPath)) return context.Items.ContainsKey(LoginFlag);
            if (context.Request.Path.StartsWithSegments(ForgotPasswordPath)) return false;

            return HasDemoToken(context);
        }

        public bool HasDemoToken(HttpContext context) => IsDemoName(context.User.FindFirstValue(ClaimTypes.Name));

        /// <summary>Lúc đăng nhập chưa có token, nên đọc tên đăng nhập trong nội dung gửi lên.</summary>
        public async Task MarkLoginAsync(HttpContext context)
        {
            var request = context.Request;
            if (!IsEnabled || !HttpMethods.IsPost(request.Method) || !request.Path.StartsWithSegments(LoginPath)) return;

            request.EnableBuffering();
            try
            {
                using var body = await JsonDocument.ParseAsync(request.Body, cancellationToken: context.RequestAborted);
                if (body.RootElement.ValueKind == JsonValueKind.Object
                    && body.RootElement.EnumerateObject().Any(p => p.Name.Equals("username", StringComparison.OrdinalIgnoreCase)
                        && p.Value.ValueKind == JsonValueKind.String && IsDemoName(p.Value.GetString())))
                    context.Items[LoginFlag] = true;
            }
            catch (JsonException)
            {
                // Nội dung sai định dạng: để controller trả lỗi như bình thường
            }
            request.Body.Position = 0;
        }
    }

    /// <summary>Chặn mọi thao tác ghi của tài khoản dùng thử. Đặt sau UseAuthentication / UseAuthorization.</summary>
    public class DemoReadOnlyMiddleware(RequestDelegate next, DemoAccount demo)
    {
        private static readonly PathString[] AllowedWrites = ["/api/Auth/login", "/api/Auth/refresh", "/hubs/auth"];

        // Kênh thông báo tức thời của công ty thật. Trả 401 để web không thử kết nối lại liên tục.
        private static readonly PathString[] LiveNotifications = ["/notificationHub", "/notificationHubTable"];

        // Là GET nhưng gửi thông báo thử tới mọi nhân viên
        private static readonly PathString TestNotificationPath = "/api/Notifications/test-notification";

        public async Task InvokeAsync(HttpContext context)
        {
            await demo.MarkLoginAsync(context);
            var isDemo = demo.IsDemo(context);

            // Token cũ của bên này không có nghĩa gì ở database bên kia
            if (demo.HasDemoToken(context) != isDemo) context.User = new ClaimsPrincipal(new ClaimsIdentity());

            if (!isDemo)
            {
                await next(context);
                return;
            }

            // Không ghi nhật ký (địa chỉ IP) của khách xem thử
            context.RequestServices.GetRequiredService<IAuditScope>().Suppress = true;

            var request = context.Request;
            var isRead = HttpMethods.IsGet(request.Method) || HttpMethods.IsHead(request.Method) || HttpMethods.IsOptions(request.Method);

            if (string.IsNullOrWhiteSpace(demo.ConnectionString))
                await RejectAsync(context, StatusCodes.Status403Forbidden, "Bản dùng thử đang tạm đóng.");
            else if (LiveNotifications.Any(path => request.Path.StartsWithSegments(path)))
                await RejectAsync(context, StatusCodes.Status401Unauthorized, "Bản dùng thử không có thông báo tức thời.");
            else if (isRead ? request.Path.StartsWithSegments(TestNotificationPath) : !AllowedWrites.Any(path => request.Path.StartsWithSegments(path)))
                await RejectAsync(context, StatusCodes.Status403Forbidden, "Đây là tài khoản dùng thử, chỉ xem được, không thêm, sửa hay xoá được.");
            else
                await next(context);
        }

        private static Task RejectAsync(HttpContext context, int statusCode, string message)
        {
            context.Response.StatusCode = statusCode;
            return context.Response.WriteAsJsonAsync(new { statusCode, message, data = (object?)null, success = false });
        }
    }
}
