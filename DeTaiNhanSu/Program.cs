using DeTaiNhanSu.DbContextProject;
using DeTaiNhanSu.Dtos;
using DeTaiNhanSu.Hubs;
using DeTaiNhanSu.Infrastructure;
using DeTaiNhanSu.Infrastructure.Auditing;
using DeTaiNhanSu.Models;
using DeTaiNhanSu.Services;
using DeTaiNhanSu.Services.Auth;
using DeTaiNhanSu.Services.ContractMaintenance;
using DeTaiNhanSu.Services.Email;
using DeTaiNhanSu.Services.Hubs; // Add this using statement for SignalR Hub
using DeTaiNhanSu.Services.Log;
using DeTaiNhanSu.Services.Notification; // Add this using statement
using DeTaiNhanSu.Services.Scope;
using FirebaseAdmin;
using Google.Apis.Auth.OAuth2;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Microsoft.IdentityModel.Tokens;
using Microsoft.OpenApi.Models;
using QuestPDF.Infrastructure;
using System.Text;
using System.Text.Json;
// đặt alias nếu muốn, hoặc bỏ alias và dùng trực tiếp AuditActionFilter
using AuditActionFilter = DeTaiNhanSu.Services.Log.AuditActionFilter;

// [MỚI 1] Thêm namespace Hangfire và Services
using Hangfire;
using DeTaiNhanSu.Services;
using DocumentFormat.OpenXml.Wordprocessing;

QuestPDF.Settings.License = LicenseType.Community;

var builder = WebApplication.CreateBuilder(args);

// Http Client cho pdf report
builder.Services.AddHttpClient();

// ==== Audit DI ====
builder.Services.AddHttpContextAccessor();
builder.Services.AddScoped<IAuditScope, AuditScope>();
builder.Services.AddScoped<AuditSaveChangesInterceptor>();
builder.Services.AddScoped<AuditActionFilter>(); // để MVC có thể resolve filter từ DI
builder.Services.AddScoped<IDataScopeService, DataScopeService>();

// ==== Controllers + Global Filters (chỉ ĐÚNG 1 lần) ====
builder.Services.AddControllers(o =>
{
    o.Filters.Add<AuditActionFilter>(); // global audit filter
});

// ==== SignalR ====
builder.Services.AddSignalR();

// ==== DbContext + Interceptor ====
builder.Services.AddSingleton<DemoAccount>();
builder.Services.AddDbContext<AppDbContext>((sp, opt) =>
{
    // Tài khoản dùng thử đọc database mẫu riêng, không bao giờ mở database thật
    var demo = sp.GetRequiredService<DemoAccount>();
    var isDemo = demo.IsDemo(sp.GetRequiredService<IHttpContextAccessor>().HttpContext);
    opt.UseSqlServer(isDemo
        ? demo.ConnectionString ?? throw new InvalidOperationException("Thiếu ConnectionStrings:Demo")
        : builder.Configuration.GetConnectionString("Default"));
    opt.AddInterceptors(sp.GetRequiredService<AuditSaveChangesInterceptor>());
});

// ==============================================================================
// [MỚI 2] CẤU HÌNH HANGFIRE & ATTENDANCE SERVICE (Chèn ngay sau DbContext)
// ==============================================================================
// 1. Cấu hình Hangfire sử dụng SQL Server (chung chuỗi kết nối với App)
builder.Services.AddHangfire(configuration => configuration
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseSqlServerStorage(builder.Configuration.GetConnectionString("Default")));

// 2. Thêm Hangfire Server (Con robot chạy ngầm)
builder.Services.AddHangfireServer();

// 3. Đăng ký Service Logic Chấm công
builder.Services.AddScoped<IAttendanceService, AttendanceService>();

// ==== Email ====
builder.Services.Configure<SmtpOptions>(builder.Configuration.GetSection("Smtp"));
DeTaiNhanSu.Common.CompanyInfo.Configure(builder.Configuration);
// Gửi thật qua SMTP (MailKit). Controller/worker dùng IEmailSender = hàng đợi nền,
// để API không phải chờ Gmail (1-3s). AuthService (mật khẩu) gửi trực tiếp để biết ngay nếu lỗi.
builder.Services.AddSingleton<MailKitEmailSender>();
builder.Services.AddSingleton<EmailQueue>();
builder.Services.AddSingleton<IEmailSender, QueuedEmailSender>();
builder.Services.AddHostedService<EmailDispatchWorker>();

// ==== Notification Services ====
builder.Services.AddScoped<IFirebaseMessagingService, FirebaseMessagingService>();
builder.Services.AddScoped<IDeviceStatusService, DeviceStatusService>();
builder.Services.AddScoped<INotificationService, NotificationService>();

// ==== Auth services ====
builder.Services.AddScoped<IPasswordHasher<User>, PasswordHasher<User>>();
builder.Services.AddScoped<IAuthService, AuthService>();

// ==== Firebase config (tuỳ chọn) ====
// Lấy credentials theo thứ tự: biến cấu hình Firebase:CredentialsJson (cả nội dung JSON, tiện cho Render/Docker)
// -> file Firebase:CredentialsPath -> file mặc định cạnh file .dll.
// Không có thì chỉ tắt push notification FCM cho app mobile, API vẫn chạy bình thường.
if (FirebaseApp.DefaultInstance == null)
{
    var firebaseJson = builder.Configuration["Firebase:CredentialsJson"];
    var firebasePath = builder.Configuration["Firebase:CredentialsPath"];
    if (string.IsNullOrWhiteSpace(firebasePath))
        firebasePath = Path.Combine(AppContext.BaseDirectory, "plexiform-muse-461800-t5-firebase-adminsdk-fbsvc-c4311f1d67.json");

    if (string.IsNullOrWhiteSpace(firebaseJson) && File.Exists(firebasePath))
        firebaseJson = File.ReadAllText(firebasePath);

    if (!string.IsNullOrWhiteSpace(firebaseJson))
    {
        var projectId = JsonDocument.Parse(firebaseJson).RootElement.GetProperty("project_id").GetString();
        Console.WriteLine(" Project ID từ JSON: " + projectId);

        FirebaseApp.Create(new AppOptions
        {
            Credential = GoogleCredential.FromJson(firebaseJson),
            ProjectId = projectId
        });
    }
    else
    {
        Console.WriteLine(" [Firebase] Không tìm thấy credentials -> bỏ qua push notification FCM.");
    }
}
// ==== JWT Auth ====
var jwt = builder.Configuration.GetSection("Jwt");
var signingKey = new SymmetricSecurityKey(Encoding.UTF8.GetBytes(jwt["Key"]!));

//builder.Services
//    .AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
//    .AddJwtBearer(o =>
//    {
//        o.TokenValidationParameters = new TokenValidationParameters
//        {
//            ValidateIssuer = true,
//            ValidIssuer = jwt["Issuer"],
//            ValidateAudience = true,
//            ValidAudience = jwt["Audience"],
//            ValidateIssuerSigningKey = true,
//            IssuerSigningKey = signingKey,
//            ValidateLifetime = true,
//            ClockSkew = TimeSpan.FromMinutes(1)
//        };

//        o.Events = new JwtBearerEvents
//        {
//            OnMessageReceived = context =>
//            {
//                // 1. Lấy token từ Query String (tên mặc định là access_token)
//                var accessToken = context.Request.Query["access_token"];

//                // 2. Lấy path request
//                var path = context.HttpContext.Request.Path;

//                // 3. Nếu có token và request gửi đến Hub SignalR
//                if (!string.IsNullOrEmpty(accessToken) &&
//                    (path.StartsWithSegments("/hubs"))) // Đảm bảo khớp với map hub: app.MapHub<...>("hubs/auth")
//                {
//                    // Gán token vào context để Middleware xác thực xử lý tiếp
//                    context.Token = accessToken;
//                }
//                return Task.CompletedTask;
//            }
//        };

//        // Chuẩn hóa 401/403 theo schema
//        o.Events = new JwtBearerEvents
//        {
//            OnChallenge = async context =>
//            {
//                context.HandleResponse();
//                var isExpired = context.AuthenticateFailure is SecurityTokenExpiredException;
//                var message = isExpired
//                    ? "Token đã hết hạn."
//                    : "Bạn chưa đăng nhập hoặc token không hợp lệ.";

//                context.Response.StatusCode = StatusCodes.Status401Unauthorized;
//                context.Response.ContentType = "application/json; charset=utf-8";

//                var payload = JsonSerializer.Serialize(new
//                {
//                    statusCode = StatusCodes.Status401Unauthorized,
//                    message,
//                    data = Array.Empty<object>(),
//                    success = false
//                });

//                await context.Response.WriteAsync(payload);
//            },
//            OnForbidden = async context =>
//            {
//                context.Response.StatusCode = StatusCodes.Status403Forbidden;
//                context.Response.ContentType = "application/json; charset=utf-8";

//                var payload = JsonSerializer.Serialize(new
//                {
//                    statusCode = StatusCodes.Status403Forbidden,
//                    message = "Bạn không có quyền truy cập tài nguyên này.",
//                    data = Array.Empty<object>(),
//                    success = false
//                });

//                await context.Response.WriteAsync(payload);
//            }
//        };

//        o.Events = new JwtBearerEvents
//        {
//            OnMessageReceived = context =>
//            {
//                // Lấy JWT từ query string cho WebSocket
//                var accessToken = context.Request.Query["access_token"];

//                // Chỉ lấy token khi request đi vào Hub
//                var path = context.HttpContext.Request.Path;
//                if (!string.IsNullOrEmpty(accessToken) &&
//                    ((path.StartsWithSegments("/notificationHub")) || (path.StartsWithSegments("/notificationHubTable"))))
//                {
//                    context.Token = accessToken;
//                }

//                return Task.CompletedTask;
//            }
//        };

//    });

builder.Services
  .AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
  .AddJwtBearer(o =>
  {
      o.TokenValidationParameters = new TokenValidationParameters
      {
          ValidateIssuer = true,
          ValidIssuer = jwt["Issuer"],
          ValidateAudience = true,
          ValidAudience = jwt["Audience"],
          ValidateIssuerSigningKey = true,
          IssuerSigningKey = signingKey,
          ValidateLifetime = true,
          ClockSkew = TimeSpan.FromMinutes(1)
      };

      o.Events = new JwtBearerEvents
      {
          OnMessageReceived = context =>
          {
              // token từ query string cho SignalR (WS/SSE)
              var accessToken = context.Request.Query["access_token"];
              var path = context.HttpContext.Request.Path;

              if (!string.IsNullOrEmpty(accessToken) &&
                  (
                      path.StartsWithSegments("/hubs/auth") ||
                      path.StartsWithSegments("/notificationHub") ||
                      path.StartsWithSegments("/notificationHubTable")
                  ))
              {
                  context.Token = accessToken;
              }

              return Task.CompletedTask;
          },

          OnChallenge = async context =>
          {
              context.HandleResponse();

              var isExpired = context.AuthenticateFailure is SecurityTokenExpiredException;
              var message = isExpired
                  ? "Token đã hết hạn."
                  : "Bạn chưa đăng nhập hoặc token không hợp lệ.";

              context.Response.StatusCode = StatusCodes.Status401Unauthorized;
              context.Response.ContentType = "application/json; charset=utf-8";

              var payload = JsonSerializer.Serialize(new
              {
                  statusCode = StatusCodes.Status401Unauthorized,
                  message,
                  data = Array.Empty<object>(),
                  success = false
              });

              await context.Response.WriteAsync(payload);
          },

          OnForbidden = async context =>
          {
              context.Response.StatusCode = StatusCodes.Status403Forbidden;
              context.Response.ContentType = "application/json; charset=utf-8";

              var payload = JsonSerializer.Serialize(new
              {
                  statusCode = StatusCodes.Status403Forbidden,
                  message = "Bạn không có quyền truy cập tài nguyên này.",
                  data = Array.Empty<object>(),
                  success = false
              });

              await context.Response.WriteAsync(payload);
          }
      };
  });


// ==== Authorization (roles + permissions) ====
builder.Services.AddAuthorization();
builder.Services.AddSingleton<IAuthorizationPolicyProvider, PermissionPolicyProvider>();
builder.Services.AddSingleton<IAuthorizationHandler, PermissionHandler>();

// ==== Swagger ====
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(c =>
{
    c.SwaggerDoc("v1", new OpenApiInfo { Title = "HRM API", Version = "v1" });

    var jwtSecurityScheme = new OpenApiSecurityScheme
    {
        Scheme = "Bearer",
        BearerFormat = "JWT",
        Name = "Authorization",
        In = ParameterLocation.Header,
        Type = SecuritySchemeType.Http,
        Description = "Nhập JWT token (không cần 'Bearer ' phía trước)",
        Reference = new OpenApiReference
        {
            Id = JwtBearerDefaults.AuthenticationScheme,
            Type = ReferenceType.SecurityScheme
        }
    };

    c.AddSecurityDefinition(jwtSecurityScheme.Reference.Id, jwtSecurityScheme);
    c.AddSecurityRequirement(new OpenApiSecurityRequirement
    {
        { jwtSecurityScheme, Array.Empty<string>() }
    });
});

// thêm service signalir
builder.Services.AddSignalR();

// ==== CORS ====
// Thêm domain frontend mới (vd: Vercel) qua cấu hình Cors:AllowedOrigins
// hoặc biến môi trường Cors__AllowedOrigins__0, Cors__AllowedOrigins__1, ...
var extraCorsOrigins = builder.Configuration.GetSection("Cors:AllowedOrigins").Get<string[]>() ?? [];
builder.Services.AddCors(options =>
{
    options.AddPolicy("DevCors", policy =>
    {
        policy
            .WithOrigins(new[]
            {
                "http://localhost:3000",  // URL của React App
                "http://localhost:5500",
                "http://127.0.0.1:5500",
                "https://hrm.frontend.ifanit.io.vn:3000",
                "https://hrm.frontend.ifanit.io.vn"
            }.Concat(extraCorsOrigins.Select(o => o.Trim().TrimEnd('/'))).Distinct().ToArray())
            .AllowAnyMethod()
            .AllowAnyHeader()
            .AllowCredentials();
    });
});

// ==== Background services / options ====
builder.Services.Configure<ContractMaintenanceOptions>(
    builder.Configuration.GetSection("ContractMaintenance"));
builder.Services.AddHostedService<ContractMaintenanceWorker>();

var app = builder.Build();

// ==== Pipeline ====
if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
    app.MapOpenApi(); // nếu bạn đang dùng OpenAPI v8 (tùy gói)
}

// Chạy sau reverse proxy (FastPanel/nginx, Cloudflare Tunnel) chỉ nhận HTTP nội bộ: ép scheme = https
// để link avatar/PDF tạo từ Request.Scheme là https (tránh trình duyệt chặn mixed content).
// Bật bằng cấu hình App:ForceHttpsScheme=true (biến môi trường App__ForceHttpsScheme=true).
if (app.Configuration.GetValue<bool>("App:ForceHttpsScheme"))
{
    app.Use((context, next) =>
    {
        context.Request.Scheme = "https";
        return next(context);
    });
}

app.UseRouting();

app.UseHttpsRedirection();
app.UseCors("DevCors");

app.UseAuthentication();
app.UseAuthorization();
app.UseMiddleware<DemoReadOnlyMiddleware>();

// [MỚI 3] KÍCH HOẠT DASHBOARD (Để bạn theo dõi Job)
app.UseHangfireDashboard("/hangfire");

app.UseSwagger();
app.UseSwaggerUI();
app.MapOpenApi();

app.UseStaticFiles();

app.MapGet("/", () => Results.Redirect("/swagger"));

app.MapControllers();

app.MapHub<NotificationNewHub>("/notificationHubTable");
app.MapHub<PublicNotificationHub>("/notificationHub");
app.MapHub<AuthHub>("/hubs/auth");
app.Run();
