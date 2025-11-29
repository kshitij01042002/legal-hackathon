const express = require('express');
const nodemailer = require('nodemailer');
const cors = require('cors');
const bodyParser = require('body-parser');
require('dotenv').config();

const app = express();
const PORT = process.env.EMAIL_SERVICE_PORT || 3001;

// Middleware
app.use(cors());
app.use(bodyParser.json());
app.use(bodyParser.urlencoded({ extended: true }));

// Create nodemailer transporter
const createTransporter = () => {
  return nodemailer.createTransport({
    host: process.env.SMTP_HOST || 'smtp.gmail.com',
    port: parseInt(process.env.SMTP_PORT) || 587,
    secure: false, // true for 465, false for other ports
    auth: {
      user: process.env.SENDER_EMAIL || 'kshitijpatil1098@gmail.com',
      pass: process.env.SENDER_PASSWORD || ''
    },
    tls: {
      rejectUnauthorized: false
    }
  });
};

// Generate email template
const generateOwnershipProofEmail = (data) => {
  const {
    domainName,
    tld,
    targetCompanyName,
    sellerContactName,
    yourFullName,
    lawFirm,
    yourEmail,
    yourPhone
  } = data;

  const greeting = sellerContactName 
    ? `Dear ${sellerContactName},`
    : 'Dear Seller,';

  const signatureParts = [];
  if (yourFullName) signatureParts.push(yourFullName);
  if (lawFirm) signatureParts.push(lawFirm);
  if (yourEmail) signatureParts.push(yourEmail);
  if (yourPhone) signatureParts.push(yourPhone);

  const signature = signatureParts.length > 0 
    ? signatureParts.join('\n') 
    : '[Your Details]';

  const textBody = `${greeting}

As part of our ongoing due diligence review for the proposed acquisition of ${targetCompanyName}, we are currently validating the ownership and status of the domain names listed in the disclosure materials.

For the following domain, the WHOIS data is either redacted, incomplete, or otherwise unable to confirm ownership:

Domain: ${domainName}
TLD: ${tld}
WHOIS result: Ownership information unavailable / privacy-shielded / not verifiable

To complete the ownership validation, could you please provide written evidence confirming that this domain is registered to ${targetCompanyName} or relevant subsidiary, and remains under the target's full control?

Acceptable forms of proof include any of the following:
• Screenshot of the registrar account showing owner details
• Screenshot of DNS settings page
• Domain registration invoice or renewal confirmation
• Certificate of domain ownership (if applicable)
• Email confirmation from the registrar
• Access confirmation or EPP/Auth code (if available)

Please confirm as soon as possible, or provide documentation that supports the target's ownership and control of this domain.

If the domain is not owned by the target entity, or is held by a third party (e.g., employee, founder, agency), kindly indicate:
• the current registrant,
• the reason for this arrangement, and
• whether the domain will be transferred before closing.

Let us know if you require any clarification.

Kind regards,
${signature}`;

  const htmlBody = `
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Domain Ownership Proof Request</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
  <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 8px 8px 0 0;">
    <h2 style="color: white; margin: 0;">Request for Domain Ownership Evidence</h2>
    <p style="color: #f0f0f0; margin: 5px 0 0 0; font-size: 14px;">Due Diligence Review</p>
  </div>
  
  <div style="background: #f9fafb; padding: 20px; border: 1px solid #e5e7eb;">
    <p style="margin-top: 0;">${greeting}</p>
    
    <p>As part of our ongoing due diligence review for the proposed acquisition of <strong>${targetCompanyName}</strong>, we are currently validating the ownership and status of the domain names listed in the disclosure materials.</p>
    
    <p>For the following domain, the WHOIS data is either redacted, incomplete, or otherwise unable to confirm ownership:</p>
    
    <div style="background: white; padding: 15px; border-left: 4px solid #667eea; margin: 20px 0;">
      <p style="margin: 5px 0;"><strong>Domain:</strong> ${domainName}</p>
      <p style="margin: 5px 0;"><strong>TLD:</strong> ${tld}</p>
      <p style="margin: 5px 0;"><strong>WHOIS result:</strong> Ownership information unavailable / privacy-shielded / not verifiable</p>
    </div>
    
    <p>To complete the ownership validation, could you please provide written evidence confirming that this domain is registered to <strong>${targetCompanyName}</strong> or relevant subsidiary, and remains under the target's full control?</p>
    
    <div style="background: white; padding: 15px; border-radius: 6px; margin: 20px 0;">
      <h3 style="color: #667eea; margin-top: 0;">Acceptable forms of proof include any of the following:</h3>
      <ul style="margin: 10px 0; padding-left: 20px;">
        <li>Screenshot of the registrar account showing owner details</li>
        <li>Screenshot of DNS settings page</li>
        <li>Domain registration invoice or renewal confirmation</li>
        <li>Certificate of domain ownership (if applicable)</li>
        <li>Email confirmation from the registrar</li>
        <li>Access confirmation or EPP/Auth code (if available)</li>
      </ul>
    </div>
    
    <p>Please confirm as soon as possible, or provide documentation that supports the target's ownership and control of this domain.</p>
    
    <div style="background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0;">
      <p style="margin: 0;"><strong>If the domain is not owned by the target entity, or is held by a third party</strong> (e.g., employee, founder, agency), kindly indicate:</p>
      <ul style="margin: 10px 0; padding-left: 20px;">
        <li>the current registrant,</li>
        <li>the reason for this arrangement, and</li>
        <li>whether the domain will be transferred before closing.</li>
      </ul>
    </div>
    
    <p>Let us know if you require any clarification.</p>
    
    <div style="margin-top: 30px; padding-top: 20px; border-top: 2px solid #e5e7eb;">
      <p style="margin: 5px 0;"><strong>Kind regards,</strong></p>
      ${signatureParts.map(part => `<p style="margin: 5px 0;">${part}</p>`).join('')}
    </div>
  </div>
  
  <div style="background: #f3f4f6; padding: 15px; text-align: center; font-size: 12px; color: #6b7280; border-radius: 0 0 8px 8px;">
    <p style="margin: 0;">This is an automated email from the Domain Due Diligence System</p>
  </div>
</body>
</html>`;

  return { textBody, htmlBody };
};

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ 
    status: 'healthy', 
    service: 'email-service',
    timestamp: new Date().toISOString()
  });
});

// Send ownership proof request email
app.post('/api/email/send-ownership-request', async (req, res) => {
  try {
    const {
      recipient_email,
      domain_name,
      tld,
      target_company_name,
      seller_contact_name,
      your_full_name,
      law_firm,
      your_email,
      your_phone,
      custom_email_body
    } = req.body;

    // Validation
    if (!recipient_email || !domain_name || !target_company_name) {
      return res.status(400).json({
        success: false,
        message: 'Missing required fields: recipient_email, domain_name, target_company_name'
      });
    }

    let textBody, htmlBody;

    // Use custom email body if provided, otherwise generate default template
    if (custom_email_body) {
      textBody = custom_email_body;
      // Convert plain text to simple HTML
      htmlBody = `
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Domain Ownership Proof Request</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
  <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 8px 8px 0 0;">
    <h2 style="color: white; margin: 0;">Request for Domain Ownership Evidence</h2>
    <p style="color: #f0f0f0; margin: 5px 0 0 0; font-size: 14px;">Due Diligence Review</p>
  </div>
  
  <div style="background: #f9fafb; padding: 20px; border: 1px solid #e5e7eb;">
    <pre style="white-space: pre-wrap; font-family: Arial, sans-serif; margin: 0;">${custom_email_body}</pre>
  </div>
  
  <div style="background: #f3f4f6; padding: 15px; text-align: center; font-size: 12px; color: #6b7280; border-radius: 0 0 8px 8px;">
    <p style="margin: 0;">This is an automated email from the Domain Due Diligence System</p>
  </div>
</body>
</html>`;
    } else {
      // Generate default email content
      const emailContent = generateOwnershipProofEmail({
        domainName: domain_name,
        tld: tld || '',
        targetCompanyName: target_company_name,
        sellerContactName: seller_contact_name,
        yourFullName: your_full_name,
        lawFirm: law_firm,
        yourEmail: your_email,
        yourPhone: your_phone
      });
      textBody = emailContent.textBody;
      htmlBody = emailContent.htmlBody;
    }

    // Create transporter
    const transporter = createTransporter();

    // Email options
    const mailOptions = {
      from: {
        name: process.env.SENDER_NAME || 'Legal Due Diligence Team',
        address: process.env.SENDER_EMAIL || 'kshitijpatil1098@gmail.com'
      },
      to: recipient_email,
      subject: 'Request for Domain Ownership Evidence – Due Diligence',
      text: textBody,
      html: htmlBody
    };

    // Send email
    const info = await transporter.sendMail(mailOptions);

    console.log('Email sent:', info.messageId);
    
    res.json({
      success: true,
      message: `Email sent successfully to ${recipient_email}`,
      messageId: info.messageId
    });

  } catch (error) {
    console.error('Error sending email:', error);
    
    let errorMessage = 'Error sending email';
    
    if (error.code === 'EAUTH') {
      errorMessage = 'SMTP authentication failed. Please check email credentials.';
    } else if (error.code === 'ESOCKET') {
      errorMessage = 'Could not connect to email server. Check your internet connection.';
    } else if (error.code === 'EENVELOPE') {
      errorMessage = 'Invalid email address provided.';
    } else {
      errorMessage = error.message || 'Unknown error occurred';
    }
    
    res.status(500).json({
      success: false,
      message: errorMessage,
      error: error.message
    });
  }
});

// Test email endpoint (for development)
app.post('/api/email/test', async (req, res) => {
  try {
    const transporter = createTransporter();
    
    // Verify connection
    await transporter.verify();
    
    res.json({
      success: true,
      message: 'Email configuration is valid and ready to send emails'
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: 'Email configuration test failed',
      error: error.message
    });
  }
});

// Start server
app.listen(PORT, () => {
  console.log(`✉️  Email Service running on port ${PORT}`);
  console.log(`📧 SMTP Host: ${process.env.SMTP_HOST || 'smtp.gmail.com'}`);
  console.log(`👤 Sender: ${process.env.SENDER_EMAIL || 'kshitijpatil1098@gmail.com'}`);
  console.log(`🔗 Test endpoint: http://localhost:${PORT}/api/email/test`);
});

module.exports = app;
