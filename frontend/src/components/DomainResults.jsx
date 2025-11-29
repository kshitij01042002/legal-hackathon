import React, { useState } from 'react';
import { CheckCircle, AlertCircle, ExternalLink, Info, X, Download, Mail } from 'lucide-react';
import './DomainResults.css';
import EmailDialog from './EmailDialog';

function DomainResults({ domains }) {
  const [selectedDomain, setSelectedDomain] = useState(null);
  const [emailDialogOpen, setEmailDialogOpen] = useState(false);
  const [emailDomainData, setEmailDomainData] = useState(null);

  const downloadDomainAsCSV = (domain) => {
    // Prepare CSV content
    const csvRows = [];
    
    // Header
    csvRows.push('Field,Value');
    
    // Base domain information
    csvRows.push(`Base Domain,${domain.base_domain}`);
    
    if (domain.base_domain_info) {
      const info = domain.base_domain_info;
      csvRows.push(`Registrant Organization,${info.registrant_organization || 'N/A'}`);
      csvRows.push(`Registrant Name,${info.registrant_name || 'N/A'}`);
      csvRows.push(`Registrant Email,${info.registrant_email || 'N/A'}`);
      csvRows.push(`Registrar,${info.registrar || 'N/A'}`);
      csvRows.push(`Registry,${info.registry || 'N/A'}`);
      csvRows.push(`Status,${info.status || 'N/A'}`);
      csvRows.push(`Creation Date,${info.creation_date ? new Date(info.creation_date).toLocaleDateString() : 'N/A'}`);
      csvRows.push(`Expiration Date,${info.expiration_date ? new Date(info.expiration_date).toLocaleDateString() : 'N/A'}`);
      csvRows.push(`Updated Date,${info.updated_date ? new Date(info.updated_date).toLocaleDateString() : 'N/A'}`);
      
      if (info.nameservers && info.nameservers.length > 0) {
        csvRows.push(`Nameservers,"${info.nameservers.join(', ')}"`);
      }
      
      if (info.data_sources_used && info.data_sources_used.length > 0) {
        csvRows.push(`Data Sources,"${info.data_sources_used.join(', ')}"`);
      }
      
      if (info.is_redacted) {
        csvRows.push(`Privacy Status,${info.redaction_note || 'Privacy Protected'}`);
      }
    }
    
    // Add blank line
    csvRows.push('');
    csvRows.push('Domain Variants Analysis');
    csvRows.push('Domain,TLD,Risk Level,Registration Status,Owner');
    
    // Variants information
    if (domain.variants && domain.variants.length > 0) {
      domain.variants.forEach(variant => {
        const owner = variant.is_registered && variant.owner ? variant.owner : 'N/A';
        const status = variant.is_registered ? 'Registered' : 'Available';
        csvRows.push(`${variant.domain_name},${variant.tld},${variant.risk_level},${status},"${owner}"`);
      });
    }
    
    // Create CSV content
    const csvContent = csvRows.join('\n');
    
    // Create blob and download
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    
    link.setAttribute('href', url);
    link.setAttribute('download', `${domain.base_domain}_analysis.csv`);
    link.style.visibility = 'hidden';
    
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const getRiskBadgeClass = (risk) => {
    const classes = {
      'high': 'risk-badge risk-high',
      'medium': 'risk-badge risk-medium',
      'low': 'risk-badge risk-low'
    };
    return classes[risk] || 'risk-badge';
  };

  const getStatusBadgeClass = (status) => {
    if (status === 'registered') return 'status-badge status-registered';
    if (status === 'available') return 'status-badge status-available';
    return 'status-badge status-unknown';
  };

  const handleViewDetails = (variant) => {
    setSelectedDomain(variant);
  };

  const closeModal = () => {
    setSelectedDomain(null);
  };

  const handleSendEmail = (variant, baseDomainEmail) => {
    // Prepare domain data for email
    const emailData = {
      domain_name: variant.domain_name,
      tld: variant.tld,
      // Try to get email from variant details, or from base domain
      registrant_email: variant.full_details?.registrant_email || baseDomainEmail || ''
    };
    
    setEmailDomainData(emailData);
    setEmailDialogOpen(true);
  };

  const closeEmailDialog = () => {
    setEmailDialogOpen(false);
    setEmailDomainData(null);
  };

  return (
    <div className="domain-results">
      <h2 className="results-title">Domain Analysis Results</h2>
      
      {domains.map((domain, idx) => (
        <div key={idx} className="domain-card">
          <div className="domain-header">
            <div className="domain-title-section">
              <h3 className="domain-name">
                <a 
                  href={`https://${domain.base_domain}`} 
                  target="_blank" 
                  rel="noopener noreferrer"
                  className="domain-link"
                >
                  {domain.base_domain}
                  <ExternalLink size={18} />
                </a>
              </h3>
              <div className="header-badges">
                <div className="verification-badge">
                  <CheckCircle size={16} />
                  Verified
                </div>
                <button
                  onClick={() => downloadDomainAsCSV(domain)}
                  className="btn-download"
                  title="Download as CSV"
                >
                  <Download size={16} />
                  Download CSV
                </button>
              </div>
            </div>

            {domain.base_domain_info && (
              <div className="domain-metadata">
                <div className="metadata-item">
                  <span className="metadata-label">Registrant:</span>
                  <span className="metadata-value">
                    {domain.base_domain_info.registrant_organization || 
                     domain.base_domain_info.registrant_name || 
                     'Unknown'}
                  </span>
                </div>
                {domain.base_domain_info.registrant_email && (
                  <div className="metadata-item">
                    <span className="metadata-label">Email:</span>
                    <span className="metadata-value">
                      {domain.base_domain_info.registrant_email}
                    </span>
                  </div>
                )}
                <div className="metadata-item">
                  <span className="metadata-label">Registrar:</span>
                  <span className="metadata-value">
                    {domain.base_domain_info.registrar || 'Unknown'}
                  </span>
                </div>
                {domain.base_domain_info.registry && (
                  <div className="metadata-item">
                    <span className="metadata-label">Registry:</span>
                    <span className="metadata-value">
                      {domain.base_domain_info.registry}
                    </span>
                  </div>
                )}
                <div className="metadata-item">
                  <span className="metadata-label">Status:</span>
                  <span className="metadata-value">
                    {domain.base_domain_info.status || 'Unknown'}
                  </span>
                </div>
                <div className="metadata-item">
                  <span className="metadata-label">Created:</span>
                  <span className="metadata-value">
                    {domain.base_domain_info.creation_date 
                      ? new Date(domain.base_domain_info.creation_date).toLocaleDateString()
                      : 'Unknown'}
                  </span>
                </div>
                {domain.base_domain_info.expiration_date && (
                  <div className="metadata-item">
                    <span className="metadata-label">Expires:</span>
                    <span className="metadata-value">
                      {new Date(domain.base_domain_info.expiration_date).toLocaleDateString()}
                    </span>
                  </div>
                )}
                {domain.base_domain_info.updated_date && (
                  <div className="metadata-item">
                    <span className="metadata-label">Updated:</span>
                    <span className="metadata-value">
                      {new Date(domain.base_domain_info.updated_date).toLocaleDateString()}
                    </span>
                  </div>
                )}
                {domain.base_domain_info.nameservers && domain.base_domain_info.nameservers.length > 0 && (
                  <div className="metadata-item metadata-full-width">
                    <span className="metadata-label">Nameservers:</span>
                    <span className="metadata-value nameservers-list">
                      {domain.base_domain_info.nameservers.join(', ')}
                    </span>
                  </div>
                )}
                {domain.base_domain_info.data_sources_used && domain.base_domain_info.data_sources_used.length > 0 && (
                  <div className="metadata-item metadata-full-width">
                    <span className="metadata-label">Data Sources:</span>
                    <span className="metadata-value">
                      {domain.base_domain_info.data_sources_used.map((source, i) => (
                        <span key={i} className="source-badge">{source}</span>
                      ))}
                    </span>
                  </div>
                )}
                {domain.base_domain_info.is_redacted && (
                  <div className="metadata-item redacted-info metadata-full-width">
                    <AlertCircle size={16} />
                    <span className="redacted-note">
                      {domain.base_domain_info.redaction_note || 'Privacy Protected'}
                    </span>
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="variants-section">
            <h4 className="variants-title">Domain Variants Analysis</h4>
            
            <div className="variants-grid">
              {domain.variants && domain.variants.map((variant, vIdx) => (
                <div key={vIdx} className="variant-card">
                  <div className="variant-header">
                    <span className="variant-tld">.{variant.tld}</span>
                    <span className={getRiskBadgeClass(variant.risk_level)}>
                      {variant.risk_level} risk
                    </span>
                  </div>

                  <div className="variant-body">
                    <div className={getStatusBadgeClass(variant.registration_status)}>
                      {variant.is_registered ? (
                        <>
                          <AlertCircle size={14} />
                          Registered
                        </>
                      ) : (
                        <>
                          <CheckCircle size={14} />
                          Available
                        </>
                      )}
                    </div>

                    {variant.is_registered && variant.owner && (
                      <div className="variant-owner">
                        <span className="owner-label">Owner:</span>
                        <span className="owner-value">{variant.owner}</span>
                      </div>
                    )}
                  </div>

                  <div className="variant-actions">
                    <a
                      href={`https://${variant.domain_name}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn-small btn-visit"
                    >
                      <ExternalLink size={14} />
                      Visit
                    </a>
                    
                    <button
                      onClick={() => handleViewDetails(variant)}
                      className="btn-small btn-details"
                    >
                      <Info size={14} />
                      Details
                    </button>
                    
                    <button
                      onClick={() => handleSendEmail(variant, domain.base_domain_info?.registrant_email)}
                      className="btn-small btn-email"
                      title="Request ownership proof"
                    >
                      <Mail size={14} />
                      Email
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ))}

      {selectedDomain && (
        <div className="modal-overlay" onClick={closeModal}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Domain Details: {selectedDomain.domain_name}</h3>
              <button onClick={closeModal} className="modal-close">
                <X size={24} />
              </button>
            </div>
            
            <div className="modal-body">
              {selectedDomain.full_details ? (
                <>
                  <div className="detail-row">
                    <span className="detail-label">Status:</span>
                    <span className="detail-value">{selectedDomain.full_details.status}</span>
                  </div>
                  
                  <div className="detail-row">
                    <span className="detail-label">Registrant Organization:</span>
                    <span className="detail-value">
                      {selectedDomain.full_details.registrant_organization || 'N/A'}
                    </span>
                  </div>
                  
                  <div className="detail-row">
                    <span className="detail-label">Registrant Name:</span>
                    <span className="detail-value">
                      {selectedDomain.full_details.registrant_name || 'N/A'}
                    </span>
                  </div>
                  
                  <div className="detail-row">
                    <span className="detail-label">Registrant Email:</span>
                    <span className="detail-value">
                      {selectedDomain.full_details.registrant_email || 'N/A'}
                    </span>
                  </div>
                  
                  <div className="detail-row">
                    <span className="detail-label">Registrar:</span>
                    <span className="detail-value">
                      {selectedDomain.full_details.registrar || 'N/A'}
                    </span>
                  </div>
                  
                  <div className="detail-row">
                    <span className="detail-label">Registry:</span>
                    <span className="detail-value">
                      {selectedDomain.full_details.registry || 'N/A'}
                    </span>
                  </div>
                  
                  <div className="detail-row">
                    <span className="detail-label">Creation Date:</span>
                    <span className="detail-value">
                      {selectedDomain.full_details.creation_date 
                        ? new Date(selectedDomain.full_details.creation_date).toLocaleString()
                        : 'N/A'}
                    </span>
                  </div>
                  
                  <div className="detail-row">
                    <span className="detail-label">Expiration Date:</span>
                    <span className="detail-value">
                      {selectedDomain.full_details.expiration_date 
                        ? new Date(selectedDomain.full_details.expiration_date).toLocaleString()
                        : 'N/A'}
                    </span>
                  </div>
                  
                  <div className="detail-row">
                    <span className="detail-label">Updated Date:</span>
                    <span className="detail-value">
                      {selectedDomain.full_details.updated_date 
                        ? new Date(selectedDomain.full_details.updated_date).toLocaleString()
                        : 'N/A'}
                    </span>
                  </div>
                  
                  <div className="detail-row">
                    <span className="detail-label">Data Sources:</span>
                    <span className="detail-value">
                      {selectedDomain.full_details.data_source || 'N/A'}
                    </span>
                  </div>
                  
                  {selectedDomain.full_details.data_sources_used && 
                   selectedDomain.full_details.data_sources_used.length > 0 && (
                    <div className="detail-row sources-consulted">
                      <span className="detail-label">Sources Consulted:</span>
                      <div className="detail-value">
                        {selectedDomain.full_details.data_sources_used.map((source, i) => (
                          <span key={i} className="source-badge">{source}</span>
                        ))}
                      </div>
                    </div>
                  )}
                  
                  {selectedDomain.full_details.field_sources && 
                   Object.keys(selectedDomain.full_details.field_sources).length > 0 && (
                    <div className="detail-section">
                      <h4 className="section-title">Field-Level Source Attribution</h4>
                      <div className="field-sources-grid">
                        {Object.entries(selectedDomain.full_details.field_sources).map(([field, source]) => (
                          <div key={field} className="field-source-row">
                            <span className="field-name">
                              {field.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}:
                            </span>
                            <span className="source-tag">{source}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                  
                  {selectedDomain.full_details.is_redacted && (
                    <div className="detail-row redacted-warning">
                      <span className="detail-label">Privacy Status:</span>
                      <span className="detail-value redacted-text">
                        <AlertCircle size={16} />
                        {selectedDomain.full_details.redaction_note || 'Information Redacted for Privacy'}
                      </span>
                    </div>
                  )}
                  
                  {selectedDomain.full_details.nameservers && 
                   selectedDomain.full_details.nameservers.length > 0 && (
                    <div className="detail-row">
                      <span className="detail-label">Nameservers:</span>
                      <div className="detail-value">
                        {selectedDomain.full_details.nameservers.map((ns, i) => (
                          <div key={i}>{ns}</div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <p>No detailed information available for this domain.</p>
              )}
            </div>
            
            <div className="modal-footer">
              <a
                href={`https://${selectedDomain.domain_name}`}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-primary"
              >
                <ExternalLink size={18} />
                Visit Website
              </a>
              <button onClick={closeModal} className="btn btn-secondary">
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Email Dialog */}
      <EmailDialog
        isOpen={emailDialogOpen}
        onClose={closeEmailDialog}
        domain={emailDomainData}
        variantEmail={emailDomainData?.registrant_email}
      />
    </div>
  );
}

export default DomainResults;
