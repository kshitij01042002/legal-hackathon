import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
import os
from datetime import datetime


class EmailService:
    """Service for sending emails to domain owners"""
    
    def __init__(self):
        # Email configuration - should be set via environment variables in production
        self.smtp_host = os.getenv('SMTP_HOST', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.sender_email = os.getenv('SENDER_EMAIL', 'kshitijpatil1098@gmail.com')
        self.sender_password = os.getenv('SENDER_PASSWORD', '')
        self.sender_name = os.getenv('SENDER_NAME', 'Legal Due Diligence Team')
        
    def generate_ownership_proof_email(
        self,
        domain_name: str,
        tld: str,
        target_company_name: str,
        seller_contact_name: Optional[str] = None,
        your_full_name: Optional[str] = None,
        law_firm: Optional[str] = None,
        your_email: Optional[str] = None,
        your_phone: Optional[str] = None
    ) -> str:
        """
        Generate the email body for requesting domain ownership proof
        
        Args:
            domain_name: The full domain name (e.g., example.com)
            tld: The top-level domain (e.g., .com, .nl, .eu)
            target_company_name: Name of the target company being acquired
            seller_contact_name: Name of the seller contact (optional)
            your_full_name: Name of the person sending the email
            law_firm: Law firm or legal department name
            your_email: Your contact email
            your_phone: Your contact phone number
            
        Returns:
            Formatted email body
        """
        
        # Build the greeting
        if seller_contact_name:
            greeting = f"Dear {seller_contact_name},"
        else:
            greeting = "Dear Seller,"
        
        # Build the signature
        signature_parts = []
        if your_full_name:
            signature_parts.append(your_full_name)
        if law_firm:
            signature_parts.append(law_firm)
        if your_email:
            signature_parts.append(your_email)
        if your_phone:
            signature_parts.append(your_phone)
        
        signature = "\n".join(signature_parts) if signature_parts else "[Your Details]"
        
        email_body = f"""Subject: Request for Domain Ownership Evidence – Due Diligence

{greeting}

As part of our ongoing due diligence review for the proposed acquisition of {target_company_name}, we are currently validating the ownership and status of the domain names listed in the disclosure materials.

For the following domain, the WHOIS data is either redacted, incomplete, or otherwise unable to confirm ownership:

Domain: {domain_name}
TLD: {tld}
WHOIS result: Ownership information unavailable / privacy-shielded / not verifiable

To complete the ownership validation, could you please provide written evidence confirming that this domain is registered to {target_company_name} or relevant subsidiary, and remains under the target's full control?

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
{signature}
"""
        return email_body
    
    def send_email(
        self,
        recipient_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None
    ) -> dict:
        """
        Send an email using SMTP
        
        Args:
            recipient_email: Email address of the recipient
            subject: Email subject line
            body: Plain text email body
            html_body: Optional HTML version of the email body
            
        Returns:
            Dictionary with success status and message
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = f"{self.sender_name} <{self.sender_email}>"
            msg['To'] = recipient_email
            msg['Subject'] = subject
            msg['Date'] = datetime.now().strftime("%a, %d %b %Y %H:%M:%S %z")
            
            # Attach plain text version
            text_part = MIMEText(body, 'plain')
            msg.attach(text_part)
            
            # Attach HTML version if provided
            if html_body:
                html_part = MIMEText(html_body, 'html')
                msg.attach(html_part)
            
            # Connect to SMTP server and send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()  # Secure the connection
                
                # Only login if password is provided
                if self.sender_password:
                    server.login(self.sender_email, self.sender_password)
                
                server.send_message(msg)
            
            return {
                "success": True,
                "message": f"Email sent successfully to {recipient_email}"
            }
            
        except smtplib.SMTPAuthenticationError:
            return {
                "success": False,
                "message": "SMTP authentication failed. Please check email credentials."
            }
        except smtplib.SMTPException as e:
            return {
                "success": False,
                "message": f"SMTP error: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Error sending email: {str(e)}"
            }
    
    def send_ownership_proof_request(
        self,
        recipient_email: str,
        domain_name: str,
        tld: str,
        target_company_name: str,
        seller_contact_name: Optional[str] = None,
        your_full_name: Optional[str] = None,
        law_firm: Optional[str] = None,
        your_email: Optional[str] = None,
        your_phone: Optional[str] = None
    ) -> dict:
        """
        Send a domain ownership proof request email
        
        Args:
            recipient_email: Email address to send the request to
            domain_name: The full domain name
            tld: The top-level domain
            target_company_name: Name of the target company
            seller_contact_name: Optional seller contact name
            your_full_name: Your name
            law_firm: Your law firm/department
            your_email: Your email
            your_phone: Your phone
            
        Returns:
            Dictionary with success status and message
        """
        subject = "Request for Domain Ownership Evidence – Due Diligence"
        
        body = self.generate_ownership_proof_email(
            domain_name=domain_name,
            tld=tld,
            target_company_name=target_company_name,
            seller_contact_name=seller_contact_name,
            your_full_name=your_full_name,
            law_firm=law_firm,
            your_email=your_email,
            your_phone=your_phone
        )
        
        # Create HTML version
        html_body = body.replace('\n', '<br>').replace('•', '&bull;')
        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    {html_body}
                </div>
            </body>
        </html>
        """
        
        return self.send_email(
            recipient_email=recipient_email,
            subject=subject,
            body=body,
            html_body=html_body
        )
