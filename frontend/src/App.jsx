import React, { useState } from 'react';
import { Shield, AlertTriangle, FileText, Search, Upload, Loader2 } from 'lucide-react';
import DomainInput from './components/DomainInput';
import DomainResults from './components/DomainResults';
import './App.css';

function App() {
  const [domains, setDomains] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [currentDomain, setCurrentDomain] = useState(null);
  const [progress, setProgress] = useState({ current: 0, total: 0 });

  const handleSearch = async (domainList) => {
    setLoading(true);
    setError(null);
    setDomains([]); // Clear previous results
    setProgress({ current: 0, total: domainList.length });
    
    try {
      for (let i = 0; i < domainList.length; i++) {
        const domain = domainList[i];
        setCurrentDomain(domain);
        setProgress({ current: i + 1, total: domainList.length });
        
        try {
          const response = await fetch(`/api/domain/${domain}/analyze`);
          
          if (!response.ok) {
            throw new Error(`Failed to fetch data for ${domain}`);
          }
          
          const data = await response.json();
          
          // Update domains immediately as each result comes in
          setDomains(prevDomains => [...prevDomains, data]);
        } catch (err) {
          console.error(`Error fetching ${domain}:`, err);
          
          // Add error result immediately
          setDomains(prevDomains => [...prevDomains, {
            base_domain: domain,
            error: err.message,
            base_domain_info: {
              domain_name: domain,
              status: 'error',
              error_message: err.message
            },
            variants: [],
            total_variants: 0,
            registered_variants: 0,
            high_risk_count: 0,
            medium_risk_count: 0,
            low_risk_count: 0
          }]);
        }
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setCurrentDomain(null);
    }
  };

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <div className="logo">
            <Shield size={32} />
            <h1>dotcom bubble</h1>
          </div>
          <p className="subtitle">Automatic Domain Ownership Checker</p>
        </div>
      </header>

      <main className="main-content">
        <div className="features-grid">
          <div className="feature-card">
            <Shield className="feature-icon" />
            <h3>Variant Detection</h3>
            <p>Scan across multiple TLDs (.com, .ai, .in, etc.) to identify potential brand risks</p>
          </div>
          
          <div className="feature-card">
            <AlertTriangle className="feature-icon" />
            <h3>Risk Assessment</h3>
            <p>Automated risk scoring for each domain variant based on ownership patterns</p>
          </div>
          
          <div className="feature-card">
            <FileText className="feature-icon" />
            <h3>Compliance Reports</h3>
            <p>Generate detailed CSV reports for legal and compliance teams</p>
          </div>
        </div>

        <DomainInput onSearch={handleSearch} loading={loading} />

        {error && (
          <div className="error-message">
            <AlertTriangle size={20} />
            <span>{error}</span>
          </div>
        )}

        {loading && (
          <div className="loading-container">
            <Loader2 className="spinner" size={48} />
            <p>Analyzing domains and checking variants...</p>
            {currentDomain && (
              <p className="current-domain">
                Processing: <strong>{currentDomain}</strong> ({progress.current} of {progress.total})
              </p>
            )}
          </div>
        )}

        {domains.length > 0 && (
          <DomainResults domains={domains} />
        )}
      </main>

      <footer className="footer">
        <p>© 2025 Houthoff Legal Hackathon - Domain Due Diligence Tool</p>
      </footer>
    </div>
  );
}

export default App;
