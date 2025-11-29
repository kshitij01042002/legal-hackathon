import pandas as pd
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from typing import List
import zipfile
import os
from pathlib import Path
from datetime import datetime
from models.domain_models import DomainInfo


class ReportService:
    """Service for generating reports and proofs"""
    
    def generate_excel_report(self, domain_infos: List[DomainInfo], output_path: str):
        """
        Generate Excel report with domain information
        
        Args:
            domain_infos: List of domain information objects
            output_path: Path to save Excel file
        """
        # Convert to DataFrame
        data = []
        for info in domain_infos:
            data.append({
                'Domain Name': info.domain_name,
                'Registrant Organization': info.registrant_organization or 'N/A',
                'Registrant Name': info.registrant_name or 'N/A',
                'Registrant Email': info.registrant_email or 'N/A',
                'Registrar': info.registrar or 'N/A',
                'Registry': info.registry or 'N/A',
                'Creation Date': info.creation_date or 'N/A',
                'Expiration Date': info.expiration_date or 'N/A',
                'Updated Date': info.updated_date or 'N/A',
                'Nameservers': ', '.join(info.nameservers) if info.nameservers else 'N/A',
                'Status': info.status,
                'Data Source': info.data_source,
                'Timestamp': info.timestamp,
                'Error Message': info.error_message or ''
            })
        
        df = pd.DataFrame(data)
        
        # Create Excel writer with formatting
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Domain Information', index=False)
            
            # Get workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['Domain Information']
            
            # Adjust column widths
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).apply(len).max(),
                    len(col)
                )
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length + 2, 50)
            
            # Add summary sheet
            summary_data = {
                'Metric': [
                    'Total Domains',
                    'Successfully Processed',
                    'Errors/No Data',
                    'Report Generated'
                ],
                'Value': [
                    len(domain_infos),
                    sum(1 for d in domain_infos if d.status == 'success'),
                    sum(1 for d in domain_infos if d.status in ['error', 'no_data']),
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
    
    def generate_pdf_proofs(self, domain_infos: List[DomainInfo], output_zip_path: str):
        """
        Generate PDF proofs for each domain and package into ZIP
        
        Args:
            domain_infos: List of domain information objects
            output_zip_path: Path to save ZIP file containing PDFs
        """
        temp_dir = Path(output_zip_path).parent / 'temp_pdfs'
        temp_dir.mkdir(exist_ok=True)
        
        pdf_files = []
        
        try:
            for info in domain_infos:
                pdf_path = temp_dir / f"{info.domain_name.replace('.', '_')}.pdf"
                self._generate_single_pdf_proof(info, str(pdf_path))
                pdf_files.append(pdf_path)
            
            # Create ZIP file
            with zipfile.ZipFile(output_zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for pdf_file in pdf_files:
                    zipf.write(pdf_file, pdf_file.name)
        
        finally:
            # Cleanup temp files
            for pdf_file in pdf_files:
                try:
                    pdf_file.unlink()
                except Exception:
                    pass
            try:
                temp_dir.rmdir()
            except Exception:
                pass
    
    def _generate_single_pdf_proof(self, domain_info: DomainInfo, output_path: str):
        """
        Generate a single PDF proof document for a domain
        
        Args:
            domain_info: Domain information object
            output_path: Path to save PDF
        """
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=20,
            alignment=TA_CENTER
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#333333'),
            spaceAfter=10,
            spaceBefore=15
        )
        
        # Title
        story.append(Paragraph(f"Domain Due Diligence Report", title_style))
        story.append(Paragraph(f"<b>{domain_info.domain_name}</b>", title_style))
        story.append(Spacer(1, 0.3*inch))
        
        # Timestamp
        story.append(Paragraph(f"<b>Report Generated:</b> {domain_info.timestamp}", styles['Normal']))
        story.append(Paragraph(f"<b>Status:</b> {domain_info.status.upper()}", styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
        
        # Registrant Information
        story.append(Paragraph("Registrant Information", heading_style))
        registrant_data = [
            ['Field', 'Value'],
            ['Organization', domain_info.registrant_organization or 'N/A'],
            ['Name', domain_info.registrant_name or 'N/A'],
            ['Email', domain_info.registrant_email or 'N/A'],
        ]
        registrant_table = Table(registrant_data, colWidths=[2*inch, 4*inch])
        registrant_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TOPPADDING', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ]))
        story.append(registrant_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Registry Information
        story.append(Paragraph("Registry & Registrar Information", heading_style))
        registry_data = [
            ['Field', 'Value'],
            ['Registrar', domain_info.registrar or 'N/A'],
            ['Registry', domain_info.registry or 'N/A'],
            ['Data Source', domain_info.data_source],
        ]
        registry_table = Table(registry_data, colWidths=[2*inch, 4*inch])
        registry_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TOPPADDING', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ]))
        story.append(registry_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Important Dates
        story.append(Paragraph("Important Dates", heading_style))
        dates_data = [
            ['Field', 'Value'],
            ['Creation Date', domain_info.creation_date or 'N/A'],
            ['Expiration Date', domain_info.expiration_date or 'N/A'],
            ['Last Updated', domain_info.updated_date or 'N/A'],
        ]
        dates_table = Table(dates_data, colWidths=[2*inch, 4*inch])
        dates_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TOPPADDING', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ]))
        story.append(dates_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Nameservers
        story.append(Paragraph("Nameservers", heading_style))
        if domain_info.nameservers:
            ns_data = [['Nameserver']] + [[ns] for ns in domain_info.nameservers]
        else:
            ns_data = [['Nameserver'], ['N/A']]
        ns_table = Table(ns_data, colWidths=[6*inch])
        ns_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TOPPADDING', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ]))
        story.append(ns_table)
        
        # Error message if any
        if domain_info.error_message:
            story.append(Spacer(1, 0.2*inch))
            story.append(Paragraph("Error Information", heading_style))
            story.append(Paragraph(domain_info.error_message, styles['Normal']))
        
        # Raw WHOIS data (truncated)
        if domain_info.raw_whois:
            story.append(PageBreak())
            story.append(Paragraph("Raw WHOIS Data", heading_style))
            
            # Truncate if too long
            raw_text = domain_info.raw_whois
            if len(raw_text) > 3000:
                raw_text = raw_text[:3000] + "\n\n... (truncated)"
            
            # Split into lines and format
            for line in raw_text.split('\n'):
                if line.strip():
                    story.append(Paragraph(
                        line.replace('<', '&lt;').replace('>', '&gt;'),
                        styles['Code']
                    ))
        
        # Build PDF
        doc.build(story)
