# Email Service with Nodemailer

A Node.js microservice for sending domain ownership proof request emails using Nodemailer.

## Setup

### 1. Install Dependencies

```bash
cd email-service
npm install
```

### 2. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` with your email credentials:

```env
EMAIL_SERVICE_PORT=3001
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=kshitijpatil1098@gmail.com
SENDER_PASSWORD=your_app_password_here
SENDER_NAME=Legal Due Diligence Team
```

### 3. Gmail App Password Setup

If using Gmail:

1. Go to https://myaccount.google.com/security
2. Enable 2-Step Verification
3. Go to https://myaccount.google.com/apppasswords
4. Select "Mail" and your device
5. Copy the generated 16-character password
6. Use this password in your `.env` file

## Running the Service

### Development Mode (with auto-reload)

```bash
npm run dev
```

### Production Mode

```bash
npm start
```

The service will run on `http://localhost:3001`

## API Endpoints

### POST /api/email/send-ownership-request

Send a domain ownership proof request email.

**Request:**
```json
{
  "recipient_email": "seller@example.com",
  "domain_name": "example.com",
  "tld": ".com",
  "target_company_name": "Acme Corporation",
  "seller_contact_name": "John Smith",
  "your_full_name": "Jane Doe",
  "law_firm": "Houthoff Legal",
  "your_email": "jane.doe@houthoff.com",
  "your_phone": "+31 20 123 4567"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Email sent successfully to seller@example.com",
  "messageId": "<message-id@gmail.com>"
}
```

### POST /api/email/test

Test email configuration.

**Response:**
```json
{
  "success": true,
  "message": "Email configuration is valid and ready to send emails"
}
```

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "service": "email-service",
  "timestamp": "2025-11-29T12:00:00.000Z"
}
```

## Testing

Test the email configuration:

```bash
curl -X POST http://localhost:3001/api/email/test
```

Send a test email:

```bash
curl -X POST http://localhost:3001/api/email/send-ownership-request \
  -H "Content-Type: application/json" \
  -d '{
    "recipient_email": "test@example.com",
    "domain_name": "example.com",
    "tld": ".com",
    "target_company_name": "Test Company"
  }'
```

## Integration with Main Application

The frontend will call this service directly at `http://localhost:3001/api/email/send-ownership-request`.

No changes needed to the Python backend unless you want to proxy the requests.

## Troubleshooting

### Authentication Error
- Ensure you're using an App Password, not your regular Gmail password
- Check that 2-Step Verification is enabled
- Regenerate the App Password if needed

### Connection Error
- Verify SMTP_HOST and SMTP_PORT are correct
- Check firewall settings
- Ensure port 587 is not blocked

### Email Not Received
- Check spam folder
- Verify recipient email address
- Check email service logs for errors

## Features

- ✉️ Professional HTML email templates
- 🔒 Secure SMTP with TLS
- 📧 Gmail App Password support
- 🎨 Styled email with gradient headers
- 📱 Mobile-responsive design
- ⚡ Fast and lightweight
- 🔍 Detailed error messages
- 🧪 Test endpoint for configuration validation
