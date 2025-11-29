import React, { useState } from 'react';
import { Search, Upload } from 'lucide-react';
import './DomainInput.css';

function DomainInput({ onSearch, loading }) {
  const [inputValue, setInputValue] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!inputValue.trim() || loading) return;

    const domains = inputValue
      .split('\n')
      .map(d => d.trim())
      .filter(d => d.length > 0);

    if (domains.length > 0) {
      onSearch(domains);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const text = await file.text();
    const domains = text
      .split('\n')
      .map(d => d.trim())
      .filter(d => d.length > 0);

    setInputValue(domains.join('\n'));
  };

  return (
    <div className="domain-input-container">
      <div className="input-card">
        <h2>Enter Domain Names</h2>
        
        <form onSubmit={handleSubmit}>
          <textarea
            className="domain-textarea"
            placeholder="perplexity.ai&#10;example.com&#10;yourdomain.net"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            rows={6}
          />
          <p className="input-hint">Enter one domain per line (up to 75 domains)</p>

          <div className="button-group">
            <button 
              type="submit" 
              className="btn btn-primary"
              disabled={loading || !inputValue.trim()}
            >
              <Search size={20} />
              Analyze Domains
            </button>

            <label className="btn btn-secondary">
              <Upload size={20} />
              Upload File
              <input
                type="file"
                accept=".txt,.csv"
                onChange={handleFileUpload}
                style={{ display: 'none' }}
              />
            </label>
          </div>
        </form>
      </div>
    </div>
  );
}

export default DomainInput;
