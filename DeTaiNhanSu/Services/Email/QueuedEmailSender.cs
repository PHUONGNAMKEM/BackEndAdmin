using System.Threading.Channels;

namespace DeTaiNhanSu.Services.Email
{
    // Gửi email ở chế độ nền: API chỉ đưa email vào hàng đợi rồi trả kết quả ngay,
    // không phải chờ kết nối Gmail SMTP (thường mất 1-3 giây).
    // Email trong hàng đợi chưa gửi sẽ mất nếu app bị tắt đúng lúc đó.

    public sealed record QueuedEmail(string To, string Subject, string Html);

    public sealed class EmailQueue
    {
        private readonly Channel<QueuedEmail> _channel =
            Channel.CreateBounded<QueuedEmail>(new BoundedChannelOptions(1000)
            {
                FullMode = BoundedChannelFullMode.Wait,
                SingleReader = true,
            });

        public ValueTask EnqueueAsync(QueuedEmail mail, CancellationToken ct) => _channel.Writer.WriteAsync(mail, ct);

        public IAsyncEnumerable<QueuedEmail> ReadAllAsync(CancellationToken ct) => _channel.Reader.ReadAllAsync(ct);
    }

    // Đăng ký làm IEmailSender mặc định cho controller và worker.
    public sealed class QueuedEmailSender : IEmailSender
    {
        private readonly EmailQueue _queue;
        public QueuedEmailSender(EmailQueue queue) => _queue = queue;

        public async Task SendAsync(string email, string subject, string htmlBody, CancellationToken ct)
        {
            if (string.IsNullOrWhiteSpace(email)) throw new ArgumentException("Recipient email is required.", nameof(email));
            // Không truyền ct của request: request kết thúc thì email vẫn phải được gửi.
            await _queue.EnqueueAsync(new QueuedEmail(email, subject, htmlBody), CancellationToken.None);
        }
    }

    public sealed class EmailDispatchWorker : BackgroundService
    {
        private readonly EmailQueue _queue;
        private readonly MailKitEmailSender _smtp;
        private readonly ILogger<EmailDispatchWorker> _logger;

        public EmailDispatchWorker(EmailQueue queue, MailKitEmailSender smtp, ILogger<EmailDispatchWorker> logger)
        {
            _queue = queue;
            _smtp = smtp;
            _logger = logger;
        }

        protected override async Task ExecuteAsync(CancellationToken stoppingToken)
        {
            await foreach (var mail in _queue.ReadAllAsync(stoppingToken))
            {
                // Thử tối đa 3 lần (lỗi mạng tạm thời), cách nhau 5s, 15s.
                for (var attempt = 1; attempt <= 3; attempt++)
                {
                    try
                    {
                        await _smtp.SendAsync(mail.To, mail.Subject, mail.Html, stoppingToken);
                        break;
                    }
                    catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
                    {
                        return;
                    }
                    catch (Exception ex)
                    {
                        if (attempt == 3)
                        {
                            _logger.LogError(ex, "Gửi email thất bại sau 3 lần: {To} / {Subject}", mail.To, mail.Subject);
                            break;
                        }
                        _logger.LogWarning(ex, "Gửi email lỗi (lần {Attempt}), sẽ thử lại: {To}", attempt, mail.To);
                        try { await Task.Delay(TimeSpan.FromSeconds(attempt == 1 ? 5 : 15), stoppingToken); }
                        catch (OperationCanceledException) { return; }
                    }
                }
            }
        }
    }
}
