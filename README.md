# Domain Due Diligence Tool - Houthoff Legal Hackathon

A comprehensive automated solution for domain name ownership verification in M&A transactions. This tool helps legal teams quickly identify domain ownership patterns, detect potential brand risks, and generate compliance reports.

## 🎯 Problem Statement

In M&A transactions, ensuring that all critical domain names are owned by the target company is fundamental for IP due diligence. Companies often register clusters of domain variants across multiple TLDs (.com, .net, .org, .ai, etc.) for brand protection. Manually verifying hundreds of domains is tedious and error-prone.

This tool automates the entire process, providing:
- ✅ Automated WHOIS/RDAP lookups
- ✅ Variant detection across multiple TLDs
- ✅ Risk assessment based on ownership patterns
- ✅ Detailed compliance reports
- ✅ Fast, accurate, and scalable

## 🚀 Features

### Variant Detection
- Automatically scans across 11+ TLDs (.com, .net, .org, .io, .ai, .co, .in, .dev, .me, .info, .biz)
- Identifies registered variants that could pose brand risks
- Detects available domains for defensive registration

### Risk Assessment
- **High Risk**: Variant registered by different owner
- **Medium Risk**: Variant with unknown/privacy-protected owner
- **Low Risk**: Variant owned by same organization or available

### Compliance Reports
- Excel reports with all domain information
- PDF proof packages for legal documentation
- Exportable data for compliance teams

### User-Friendly Interface
- Modern React-based web UI
- Enter multiple domains at once
- Upload CSV/TXT files
- View detailed WHOIS/RDAP information
- Direct links to visit websites

## 🏗️ Architecture

### Backend (Python + FastAPI)
- **FastAPI**: High-performance REST API
- **WHOIS + RDAP**: Dual-layer domain lookup with fallback
- **Async Processing**: Fast concurrent domain checks
- **Multiple Data Sources**: Verisign, Public Interest Registry, GoDaddy RDAP servers

### Frontend (React + Vite)
- **Modern React**: Component-based architecture
- **Responsive Design**: Works on all devices
- **Real-time Updates**: Live progress tracking
- **Beautiful UI**: Gradient backgrounds and smooth animations

## 📦 Installation

### Prerequisites
- Python 3.9+
- Node.js 18+
- npm or yarn

### Backend Setup

1. Create and activate virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On macOS/Linux
# OR
venv\\Scripts\\activate  # On Windows
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Start the backend server:
```bash
python main.py
```

The API will be available at http://localhost:8000

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at http://localhost:3000

## 🎮 Usage

### Web Interface

1. Open http://localhost:3000 in your browser
2. Enter domain names (one per line) or upload a file
3. Click "Analyze Domains"
4. View results with variant detection and risk assessment
5. Click "Visit" to open domains or "Details" for full WHOIS/RDAP data

### API Endpoints

#### Analyze Single Domain with Variants
```bash
GET /api/domain/{domain_name}/analyze
```

Example:
```bash
curl http://localhost:8000/api/domain/google.com/analyze
```

Response includes:
- Base domain information
- All variant domains across TLDs
- Risk assessment for each variant
- Full WHOIS/RDAP details

#### Lookup Single Domain
```bash
GET /api/domain/{domain_name}
```

#### Batch Upload
```bash
POST /api/domains/batch
Content-Type: multipart/form-data

file: <your-file.csv>
```

#### Check Job Status
```bash
GET /api/job/{job_id}
```

#### Download Results
```bash
GET /api/job/{job_id}/download
```

## 📊 API Response Example

```json
{
  "base_domain": "google.com",
  "base_domain_info": {
    "domain_name": "google.com",
    "registrant_organization": "Google LLC",
    "registrar": "MarkMonitor Inc.",
    "creation_date": "1997-09-15T04:00:00",
    "status": "success"
  },
  "variants": [
    {
      "domain_name": "google.net",
      "tld": "net",
      "is_registered": true,
      "registration_status": "registered",
      "risk_level": "medium",
      "owner": "Unknown"
    },
    {
      "domain_name": "google.io",
      "tld": "io",
      "is_registered": false,
      "registration_status": "available",
      "risk_level": "low"
    }
  ],
  "total_variants": 10,
  "registered_variants": 6,
  "high_risk_count": 2,
  "medium_risk_count": 3,
  "low_risk_count": 5
}
```

## 🧪 Testing

Test files are included:

```bash
# Test WHOIS functionality
python test_rdap.py

# Test RDAP fallback
python test_rdap_fallback.py

# Test direct RDAP
python test_rdap_direct.py
```

## 🛠️ Technology Stack

### Backend
- **FastAPI**: Modern Python web framework
- **python-whois**: WHOIS protocol client
- **httpx**: Async HTTP client for RDAP
- **dnspython**: DNS resolver
- **pandas**: Data processing
- **openpyxl**: Excel report generation
- **reportlab**: PDF generation

### Frontend
- **React 18**: UI framework
- **Vite**: Fast build tool
- **Lucide React**: Beautiful icons
- **CSS3**: Modern styling with gradients and animations

## 📁 Project Structure

```
.
├── main.py                 # FastAPI application
├── requirements.txt        # Python dependencies
├── models/
│   └── domain_models.py   # Pydantic models
├── services/
│   ├── domain_service.py  # Domain lookup logic
│   └── report_service.py  # Report generation
├── frontend/
│   ├── src/
│   │   ├── App.jsx        # Main React component
│   │   ├── components/
│   │   │   ├── DomainInput.jsx
│   │   │   └── DomainResults.jsx
│   │   └── index.css
│   ├── package.json
│   └── vite.config.js
├── results/               # Generated Excel reports
├── proofs/                # PDF proof packages
└── uploads/               # Uploaded files
```

## 🔒 Data Sources

The tool uses multiple authoritative sources:
- **Verisign RDAP**: .com, .net domains
- **PIR RDAP**: .org domains
- **GoDaddy RDAP**: .in domains
- **Identity Digital RDAP**: .io, .ai, .co, .me, .info, .biz
- **Google Registry RDAP**: .dev, .app
- **WHOIS Protocol**: Fallback for all TLDs

## 📝 License

This project was created for the Houthoff Legal Hackathon 2025.

## 👥 Contributors

Built with ❤️ for legal due diligence automation.

## 🤝 Support

For questions or issues, please refer to the documentation or contact the development team.

---

**Note**: This tool is designed for legal due diligence purposes. Always verify critical information through multiple sources.
