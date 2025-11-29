import React, { useState, useEffect } from 'react';
import { X, Mail, Send, Loader } from 'lucide-react';
import './EmailDialog.css';

function EmailDialog({ isOpen, onClose, domain, variantEmail }) {
  const [formData, setFormData] = useState({
    recipientEmail: '',
    domainName: '',
    tld: '',
    targetCompanyName: '',
    sellerContactName: '',
    yourFullName: '',
    lawFirm: '',
    yourEmail: 'kshitijpatil1098@gmail.com',
    yourPhone: ''
  });
  
  const [isLoading, setIsLoading] = useState(false);
  const [message, setMessage] = useState({ type: '', text: '' });
  const [emailPreview, setEmailPreview] = useState('');
  const [emailBody, setEmailBody] = useState('');
  const [isEditingTemplate, setIsEditingTemplate] = useState(false);

  useEffect(() => {
    if (isOpen && domain) {
      // Pre-fill form with domain information
      setFormData(prev => ({
        ...prev,
        recipientEmail: variantEmail || '',
        domainName: domain.domain_name || '',
        tld: domain.tld || '',
      }));
      
      // Generate email preview
      generateEmailPreview();
    }
  }, [isOpen, domain, variantEmail]);

  useEffect(() => {
    if (!isEditingTemplate) {
      generateEmailPreview();
    }
  }, [formData, isEditingTemplate]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const generateEmailPreview = () => {
    const greeting = formData.sellerContactName 
      ? `Dear ${formData.sellerContactName},`
      : 'Dear Seller,';
    
    const signatureParts = [];
    if (formData.yourFullName) signatureParts.push(formData.yourFullName);
    if (formData.lawFirm) signatureParts.push(formData.lawFirm);
    if (formData.yourEmail) signatureParts.push(formData.yourEmail);
    if (formData.yourPhone) signatureParts.push(formData.yourPhone);
    
    const signature = signatureParts.length > 0 ? signatureParts.join('\n') : '[Your Details]';
    const targetCompany = formData.targetCompanyName || '[Target Company Name]';
    const domainName = formData.domainName || '[Domain Name]';
    const tld = formData.tld || '[TLD]';

    const preview = `Subject: Request for Domain Ownership Evidence – Due Diligence

${greeting}

As part of our ongoing due diligence review for the proposed acquisition of ${targetCompany}, we are currently validating the ownership and status of the domain names listed in the disclosure materials.

For the following domain, the WHOIS data is either redacted, incomplete, or otherwise unable to confirm ownership:

Domain: ${domainName}
TLD: ${tld}
WHOIS result: Ownership information unavailable / privacy-shielded / not verifiable

To complete the ownership validation, could you please provide written evidence confirming that this domain is registered to ${targetCompany} or relevant subsidiary, and remains under the target's full control?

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

    setEmailPreview(preview);
    setEmailBody(preview);
  };

  const handleEditTemplate = () => {
    setIsEditingTemplate(true);
    setEmailBody(emailPreview);
  };

  const handleResetTemplate = () => {
    setIsEditingTemplate(false);
    generateEmailPreview();
  };

  const handleEmailBodyChange = (e) => {
    setEmailBody(e.target.value);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    // Validation
    if (!formData.recipientEmail) {
      setMessage({ type: 'error', text: 'Please enter a recipient email address' });
      return;
    }
    
    if (!formData.targetCompanyName) {
      setMessage({ type: 'error', text: 'Please enter the target company name' });
      return;
    }
    
    setIsLoading(true);
    setMessage({ type: '', text: '' });
    
    try {
      const response = await fetch('http://localhost:3001/api/email/send-ownership-request', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          recipient_email: formData.recipientEmail,
          domain_name: formData.domainName,
          tld: formData.tld,
          target_company_name: formData.targetCompanyName,
          seller_contact_name: formData.sellerContactName || null,
          your_full_name: formData.yourFullName || null,
          law_firm: formData.lawFirm || null,
          your_email: formData.yourEmail || null,
          your_phone: formData.yourPhone || null,
          custom_email_body: isEditingTemplate ? emailBody : null
        })
      });
      
      const data = await response.json();
      
      if (response.ok && data.success) {
        setMessage({ type: 'success', text: 'Email sent successfully!' });
        setTimeout(() => {
          onClose();
          setMessage({ type: '', text: '' });
        }, 2000);
      } else {
        setMessage({ type: 'error', text: data.message || 'Failed to send email' });
      }
    } catch (error) {
      setMessage({ 
        type: 'error', 
        text: 'Error sending email. Please check your connection and try again.' 
      });
    } finally {
      setIsLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="email-modal-overlay" onClick={onClose}>
      <div className="email-modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="email-modal-header">
          <div className="email-modal-title">
            <Mail size={24} />
            <h3>Request Domain Ownership Proof</h3>
          </div>
          <button onClick={onClose} className="email-modal-close">
            <X size={24} />
          </button>
        </div>
        
        <form onSubmit={handleSubmit} className="email-form">
          <div className="email-form-scroll">
            {/* Recipient Information */}
            <div className="form-section">
              <h4 className="section-title">Recipient Information</h4>
              
              <div className="form-group">
                <label htmlFor="recipientEmail" className="required">
                  Recipient Email
                </label>
                <input
                  type="email"
                  id="recipientEmail"
                  name="recipientEmail"
                  value={formData.recipientEmail}
                  onChange={handleChange}
                  placeholder="Enter email address or leave empty to fill manually"
                  required
                  className="form-input"
                />
                <small className="form-help">
                  {variantEmail ? 'Pre-filled from WHOIS data' : 'Enter the seller contact email'}
                </small>
              </div>
              
              <div className="form-group">
                <label htmlFor="sellerContactName">Seller Contact Name</label>
                <input
                  type="text"
                  id="sellerContactName"
                  name="sellerContactName"
                  value={formData.sellerContactName}
                  onChange={handleChange}
                  placeholder="e.g., John Smith"
                  className="form-input"
                />
              </div>
            </div>

            {/* Domain Information */}
            <div className="form-section">
              <h4 className="section-title">Domain Information</h4>
              
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="domainName">Domain Name</label>
                  <input
                    type="text"
                    id="domainName"
                    name="domainName"
                    value={formData.domainName}
                    onChange={handleChange}
                    placeholder="example.com"
                    readOnly
                    className="form-input"
                  />
                </div>
                
                <div className="form-group">
                  <label htmlFor="tld">TLD</label>
                  <input
                    type="text"
                    id="tld"
                    name="tld"
                    value={formData.tld}
                    onChange={handleChange}
                    placeholder=".com"
                    readOnly
                    className="form-input"
                  />
                </div>
              </div>
              
              <div className="form-group">
                <label htmlFor="targetCompanyName" className="required">
                  Target Company Name
                </label>
                <input
                  type="text"
                  id="targetCompanyName"
                  name="targetCompanyName"
                  value={formData.targetCompanyName}
                  onChange={handleChange}
                  placeholder="e.g., Acme Corporation"
                  required
                  className="form-input"
                />
                <small className="form-help">
                  Name of the company being acquired
                </small>
              </div>
            </div>

            {/* Your Information */}
            <div className="form-section">
              <h4 className="section-title">Your Information</h4>
              
              <div className="form-group">
                <label htmlFor="yourFullName">Your Full Name</label>
                <input
                  type="text"
                  id="yourFullName"
                  name="yourFullName"
                  value={formData.yourFullName}
                  onChange={handleChange}
                  placeholder="e.g., Jane Doe"
                  className="form-input"
                />
              </div>
              
              <div className="form-group">
                <label htmlFor="lawFirm">Law Firm / Legal Department</label>
                <input
                  type="text"
                  id="lawFirm"
                  name="lawFirm"
                  value={formData.lawFirm}
                  onChange={handleChange}
                  placeholder="e.g., Houthoff Legal"
                  className="form-input"
                />
              </div>
              
              <div className="form-group">
                <label htmlFor="yourEmail">Your Email</label>
                <input
                  type="email"
                  id="yourEmail"
                  name="yourEmail"
                  value={formData.yourEmail}
                  onChange={handleChange}
                  placeholder="your.email@lawfirm.com"
                  className="form-input"
                />
              </div>
              
              <div className="form-group">
                <label htmlFor="yourPhone">Your Phone</label>
                <input
                  type="tel"
                  id="yourPhone"
                  name="yourPhone"
                  value={formData.yourPhone}
                  onChange={handleChange}
                  placeholder="+31 20 123 4567"
                  className="form-input"
                />
              </div>
            </div>

            {/* Email Preview/Editor */}
            <div className="form-section">
              <div className="section-header">
                <h4 className="section-title">
                  {isEditingTemplate ? 'Edit Email Template' : 'Email Preview'}
                </h4>
                <div className="template-actions">
                  {!isEditingTemplate ? (
                    <button
                      type="button"
                      onClick={handleEditTemplate}
                      className="btn-text-link"
                    >
                      Edit Template
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={handleResetTemplate}
                      className="btn-text-link"
                    >
                      Reset to Default
                    </button>
                  )}
                </div>
              </div>
              {!isEditingTemplate ? (
                <div className="email-preview">
                  <pre>{emailPreview}</pre>
                </div>
              ) : (
                <div className="email-editor">
                  <textarea
                    value={emailBody}
                    onChange={handleEmailBodyChange}
                    className="email-textarea"
                    rows={20}
                    placeholder="Edit your email template here..."
                  />
                  <small className="form-help">
                    You can customize the email content. The edited version will be sent.
                  </small>
                </div>
              )}
            </div>
          </div>

          {/* Message Display */}
          {message.text && (
            <div className={`form-message ${message.type}`}>
              {message.text}
            </div>
          )}

          {/* Actions */}
          <div className="email-modal-footer">
            <button
              type="button"
              onClick={onClose}
              className="btn btn-secondary"
              disabled={isLoading}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={isLoading}
            >
              {isLoading ? (
                <>
                  <Loader size={18} className="spinner" />
                  Sending...
                </>
              ) : (
                <>
                  <Send size={18} />
                  Send Email
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default EmailDialog;
