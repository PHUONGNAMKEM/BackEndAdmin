namespace DeTaiNhanSu.Common
{
    /// <summary>
    /// Thông tin công ty dùng trong email/PDF. Đọc từ cấu hình "Company" lúc khởi động
    /// (biến môi trường: Company__EmailDomain, Company__SupportEmail, Company__WebmailUrl, Company__ContactEmail).
    /// Giá trị mặc định giữ nguyên như trước để không đổi hành vi khi chưa cấu hình.
    /// </summary>
    public static class CompanyInfo
    {
        public static string EmailDomain { get; private set; } = "@huynhthanhson.io.vn";
        public static string SupportEmail { get; private set; } = "support@huynhthanhson.io.vn";
        public static string WebmailUrl { get; private set; } = "https://webmail.huynhthanhson.io.vn";
        public static string ContactEmail { get; private set; } = "contact@huynhthanhson.io.vn";

        public static void Configure(IConfiguration config)
        {
            var s = config.GetSection("Company");
            var domain = s["EmailDomain"];
            if (!string.IsNullOrWhiteSpace(domain))
            {
                domain = domain.Trim();
                EmailDomain = domain.StartsWith('@') ? domain : "@" + domain;
            }
            var bare = EmailDomain.TrimStart('@');
            SupportEmail = Pick(s["SupportEmail"], string.IsNullOrWhiteSpace(domain) ? SupportEmail : "support@" + bare);
            ContactEmail = Pick(s["ContactEmail"], string.IsNullOrWhiteSpace(domain) ? ContactEmail : "contact@" + bare);
            WebmailUrl = Pick(s["WebmailUrl"], string.IsNullOrWhiteSpace(domain) ? WebmailUrl : "https://mail.google.com");
        }

        private static string Pick(string? v, string fallback) => string.IsNullOrWhiteSpace(v) ? fallback : v.Trim();
    }
}
