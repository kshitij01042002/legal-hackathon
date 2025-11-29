# Domain Due Diligence - Frontend

Modern React application for the Houthoff Legal Hackathon Domain Due Diligence Tool.

## Features

- 🔍 **Multi-Domain Analysis**: Analyze multiple domains simultaneously
- 🌐 **Variant Detection**: Automatically checks domain variants across multiple TLDs
- ⚠️ **Risk Assessment**: Color-coded risk levels for each domain variant
- 📊 **Detailed WHOIS/RDAP Data**: View comprehensive domain registration information
- 🔗 **Quick Access**: Visit websites and view details with one click
- 📱 **Responsive Design**: Works on desktop, tablet, and mobile devices

## Installation

1. Navigate to the frontend directory:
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

The application will be available at http://localhost:3000

## Usage

1. Enter domain names in the text area (one per line)
2. Or upload a .txt or .csv file with domain names
3. Click "Analyze Domains" to start the analysis
4. View results with variant detection and risk assessment
5. Click "Visit" to open the domain in a new tab
6. Click "Details" to view full WHOIS/RDAP information

## Building for Production

```bash
npm run build
```

The built files will be in the `dist` directory.

## Technology Stack

- React 18
- Vite
- Lucide React (icons)
- Axios (HTTP client)
- CSS3 with modern features
