from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import pandas as pd
import io
import os
import uuid
from datetime import datetime
import json
from pathlib import Path

from services.domain_service import DomainService
from services.report_service import ReportService
from services.email_service import EmailService
from models.domain_models import DomainInfo, BatchJobStatus, BatchJobResponse, DomainAnalysis, EmailRequest, EmailResponse

app = FastAPI(
    title="Domain Due Diligence API",
    description="Automated domain name verification for M&A transactions",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
domain_service = DomainService()
report_service = ReportService()
email_service = EmailService()

# Storage directories
UPLOAD_DIR = Path("uploads")
RESULTS_DIR = Path("results")
PROOFS_DIR = Path("proofs")

for directory in [UPLOAD_DIR, RESULTS_DIR, PROOFS_DIR]:
    directory.mkdir(exist_ok=True)

# In-memory job storage (in production, use a database)
jobs_storage = {}


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Domain Due Diligence API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "single_domain": "/api/domain/{domain_name}",
            "batch_upload": "/api/domains/batch",
            "job_status": "/api/job/{job_id}",
            "download_results": "/api/job/{job_id}/download",
            "download_proofs": "/api/job/{job_id}/proofs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/domain/{domain_name}", response_model=DomainInfo)
async def lookup_single_domain(domain_name: str):
    """
    Lookup information for a single domain name
    
    Args:
        domain_name: The domain to lookup (e.g., example.com)
    
    Returns:
        DomainInfo object with all available information
    """
    try:
        domain_info = await domain_service.lookup_domain(domain_name)
        return domain_info
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error looking up domain: {str(e)}")


@app.get("/api/domain/{domain_name}/analyze", response_model=DomainAnalysis)
async def analyze_domain_variants(domain_name: str):
    """
    Analyze a domain and check variants across multiple TLDs
    
    Args:
        domain_name: The domain to analyze (e.g., google.com)
    
    Returns:
        DomainAnalysis object with base domain info and all variants
    """
    try:
        analysis = await domain_service.analyze_domain_variants(domain_name)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing domain: {str(e)}")


@app.post("/api/domains/batch", response_model=BatchJobResponse)
async def batch_domain_lookup(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Upload a file containing domain names for batch processing
    
    Args:
        file: Excel (.xlsx, .xls) or CSV file with domain names
    
    Returns:
        Job ID for tracking the batch process
    """
    # Validate file type
    if not file.filename.endswith(('.xlsx', '.xls', '.csv', '.txt')):
        raise HTTPException(
            status_code=400,
            detail="File must be Excel (.xlsx, .xls), CSV (.csv), or text (.txt) format"
        )
    
    # Generate job ID
    job_id = str(uuid.uuid4())
    
    # Read file
    try:
        content = await file.read()
        
        # Parse domains from file
        if file.filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(io.BytesIO(content))
        elif file.filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(content))
        else:  # .txt
            content_str = content.decode('utf-8')
            domains = [line.strip() for line in content_str.split('\n') if line.strip()]
            df = pd.DataFrame({'domain': domains})
        
        # Extract domain names from first column
        if df.empty:
            raise HTTPException(status_code=400, detail="File is empty")
        
        domains = df.iloc[:, 0].dropna().astype(str).tolist()
        domains = [d.strip() for d in domains if d.strip()]
        
        if not domains:
            raise HTTPException(status_code=400, detail="No valid domains found in file")
        
        # Initialize job status
        jobs_storage[job_id] = {
            "job_id": job_id,
            "status": "processing",
            "total_domains": len(domains),
            "processed_domains": 0,
            "started_at": datetime.now().isoformat(),
            "completed_at": None,
            "results_file": None,
            "proofs_file": None,
            "domains": domains
        }
        
        # Process in background
        background_tasks.add_task(process_batch_job, job_id, domains)
        
        return BatchJobResponse(
            job_id=job_id,
            status="processing",
            total_domains=len(domains),
            message=f"Batch job started with {len(domains)} domains"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@app.get("/api/job/{job_id}", response_model=BatchJobStatus)
async def get_job_status(job_id: str):
    """
    Get the status of a batch processing job
    
    Args:
        job_id: The job identifier
    
    Returns:
        Current job status and progress
    """
    if job_id not in jobs_storage:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs_storage[job_id]
    
    return BatchJobStatus(
        job_id=job["job_id"],
        status=job["status"],
        total_domains=job["total_domains"],
        processed_domains=job["processed_domains"],
        started_at=job["started_at"],
        completed_at=job.get("completed_at"),
        results_available=job["status"] == "completed" and job.get("results_file") is not None,
        proofs_available=job["status"] == "completed" and job.get("proofs_file") is not None
    )


@app.get("/api/job/{job_id}/download")
async def download_results(job_id: str):
    """
    Download the results Excel file for a completed job
    
    Args:
        job_id: The job identifier
    
    Returns:
        Excel file with domain information
    """
    if job_id not in jobs_storage:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs_storage[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Job is not completed yet")
    
    results_file = job.get("results_file")
    if not results_file or not os.path.exists(results_file):
        raise HTTPException(status_code=404, detail="Results file not found")
    
    return FileResponse(
        results_file,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=f"domain_due_diligence_{job_id}.xlsx"
    )


@app.get("/api/job/{job_id}/proofs")
async def download_proofs(job_id: str):
    """
    Download the proofs PDF file for a completed job
    
    Args:
        job_id: The job identifier
    
    Returns:
        ZIP file containing PDF proofs for each domain
    """
    if job_id not in jobs_storage:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs_storage[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Job is not completed yet")
    
    proofs_file = job.get("proofs_file")
    if not proofs_file or not os.path.exists(proofs_file):
        raise HTTPException(status_code=404, detail="Proofs file not found")
    
    return FileResponse(
        proofs_file,
        media_type="application/zip",
        filename=f"domain_proofs_{job_id}.zip"
    )


@app.delete("/api/job/{job_id}")
async def delete_job(job_id: str):
    """
    Delete a job and its associated files
    
    Args:
        job_id: The job identifier
    """
    if job_id not in jobs_storage:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs_storage[job_id]
    
    # Delete files
    if job.get("results_file") and os.path.exists(job["results_file"]):
        os.remove(job["results_file"])
    if job.get("proofs_file") and os.path.exists(job["proofs_file"]):
        os.remove(job["proofs_file"])
    
    # Remove from storage
    del jobs_storage[job_id]
    
    return {"message": "Job deleted successfully"}


@app.post("/api/email/send-ownership-request", response_model=EmailResponse)
async def send_ownership_proof_request(email_request: EmailRequest):
    """
    Send an email to the domain owner requesting ownership proof
    
    Args:
        email_request: Email request details including recipient and domain information
    
    Returns:
        EmailResponse with success status and message
    """
    try:
        result = email_service.send_ownership_proof_request(
            recipient_email=email_request.recipient_email,
            domain_name=email_request.domain_name,
            tld=email_request.tld,
            target_company_name=email_request.target_company_name,
            seller_contact_name=email_request.seller_contact_name,
            your_full_name=email_request.your_full_name,
            law_firm=email_request.law_firm,
            your_email=email_request.your_email,
            your_phone=email_request.your_phone
        )
        
        if result["success"]:
            return EmailResponse(success=True, message=result["message"])
        else:
            raise HTTPException(status_code=500, detail=result["message"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error sending email: {str(e)}")


async def process_batch_job(job_id: str, domains: List[str]):
    """
    Background task to process batch domain lookups
    """
    try:
        job = jobs_storage[job_id]
        results = []
        
        for idx, domain in enumerate(domains):
            try:
                domain_info = await domain_service.lookup_domain(domain)
                results.append(domain_info)
            except Exception as e:
                # Create error entry
                results.append(DomainInfo(
                    domain_name=domain,
                    status="error",
                    error_message=str(e),
                    timestamp=datetime.now().isoformat()
                ))
            
            # Update progress
            job["processed_domains"] = idx + 1
        
        # Generate Excel report
        results_file = RESULTS_DIR / f"{job_id}_results.xlsx"
        report_service.generate_excel_report(results, str(results_file))
        job["results_file"] = str(results_file)
        
        # Generate PDF proofs
        proofs_file = PROOFS_DIR / f"{job_id}_proofs.zip"
        report_service.generate_pdf_proofs(results, str(proofs_file))
        job["proofs_file"] = str(proofs_file)
        
        # Mark as completed
        job["status"] = "completed"
        job["completed_at"] = datetime.now().isoformat()
        
    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)
        job["completed_at"] = datetime.now().isoformat()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
