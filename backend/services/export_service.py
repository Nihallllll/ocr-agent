"""Export Service - Handles PDF and text export."""
import io
import os
import logging
from datetime import datetime
from typing import List, Optional, Tuple
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)


class ExportService:
    """Service for exporting documents."""
    
    EXPORT_DIR = "exports"
    
    def __init__(self):
        os.makedirs(self.EXPORT_DIR, exist_ok=True)
    
    def html_to_plain_text(self, html_content: str) -> str:
        """Convert HTML content to plain text preserving formatting."""
        if not html_content:
            return ""
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Handle line breaks
        for br in soup.find_all('br'):
            br.replace_with('\n')
        
        # Handle paragraphs
        for p in soup.find_all('p'):
            p.insert_after(soup.new_string('\n\n'))
        
        # Handle headings
        for i in range(1, 7):
            for h in soup.find_all(f'h{i}'):
                h.insert_before(soup.new_string('\n'))
                h.insert_after(soup.new_string('\n\n'))
        
        # Handle lists
        for li in soup.find_all('li'):
            li.insert_before(soup.new_string('• '))
            li.insert_after(soup.new_string('\n'))
        
        text = soup.get_text()
        # Clean up extra whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()
    
    def create_pdf_styles(self):
        """Create custom styles for PDF generation."""
        styles = getSampleStyleSheet()
        
        # Add custom styles
        styles.add(ParagraphStyle(
            name='CustomBody',
            parent=styles['Normal'],
            fontSize=11,
            leading=14,
            spaceBefore=6,
            spaceAfter=6,
        ))
        
        styles.add(ParagraphStyle(
            name='CustomHeading1',
            parent=styles['Heading1'],
            fontSize=18,
            leading=22,
            spaceBefore=12,
            spaceAfter=6,
            textColor=colors.HexColor('#1a1a1a'),
        ))
        
        styles.add(ParagraphStyle(
            name='CustomHeading2',
            parent=styles['Heading2'],
            fontSize=16,
            leading=20,
            spaceBefore=10,
            spaceAfter=6,
            textColor=colors.HexColor('#2a2a2a'),
        ))
        
        styles.add(ParagraphStyle(
            name='CustomHeading3',
            parent=styles['Heading3'],
            fontSize=14,
            leading=18,
            spaceBefore=8,
            spaceAfter=4,
            textColor=colors.HexColor('#3a3a3a'),
        ))
        
        return styles
    
    def html_to_reportlab_elements(self, html_content: str, styles) -> list:
        """Convert HTML content to ReportLab flowable elements."""
        elements = []
        
        if not html_content:
            return elements
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        def process_element(element):
            """Process a single HTML element."""
            if element.name is None:
                # Text node
                text = str(element).strip()
                if text:
                    return [Paragraph(text, styles['CustomBody'])]
                return []
            
            result = []
            tag = element.name.lower()
            
            if tag == 'h1':
                text = element.get_text().strip()
                if text:
                    result.append(Paragraph(text, styles['CustomHeading1']))
            
            elif tag == 'h2':
                text = element.get_text().strip()
                if text:
                    result.append(Paragraph(text, styles['CustomHeading2']))
            
            elif tag == 'h3':
                text = element.get_text().strip()
                if text:
                    result.append(Paragraph(text, styles['CustomHeading3']))
            
            elif tag in ['h4', 'h5', 'h6']:
                text = element.get_text().strip()
                if text:
                    result.append(Paragraph(text, styles['Heading4']))
            
            elif tag == 'p':
                text = self._process_inline_styles(element)
                if text.strip():
                    result.append(Paragraph(text, styles['CustomBody']))
                result.append(Spacer(1, 6))
            
            elif tag == 'br':
                result.append(Spacer(1, 6))
            
            elif tag in ['ul', 'ol']:
                for li in element.find_all('li', recursive=False):
                    bullet = '• ' if tag == 'ul' else f'{list(element.find_all("li", recursive=False)).index(li) + 1}. '
                    text = bullet + li.get_text().strip()
                    result.append(Paragraph(text, styles['CustomBody']))
            
            elif tag == 'blockquote':
                text = element.get_text().strip()
                if text:
                    quote_style = ParagraphStyle(
                        'Quote',
                        parent=styles['CustomBody'],
                        leftIndent=20,
                        textColor=colors.grey,
                    )
                    result.append(Paragraph(text, quote_style))
            
            elif tag == 'div':
                for child in element.children:
                    result.extend(process_element(child))
            
            else:
                # Default: just get text
                text = element.get_text().strip()
                if text:
                    result.append(Paragraph(text, styles['CustomBody']))
            
            return result
        
        # Process body content
        body = soup.find('body') or soup
        for child in body.children:
            elements.extend(process_element(child))
        
        return elements
    
    def _process_inline_styles(self, element) -> str:
        """Process inline styles (bold, italic, etc.) for ReportLab."""
        html = str(element)
        
        # Convert common inline tags to ReportLab markup
        html = re.sub(r'<strong>(.*?)</strong>', r'<b>\1</b>', html, flags=re.DOTALL)
        html = re.sub(r'<em>(.*?)</em>', r'<i>\1</i>', html, flags=re.DOTALL)
        html = re.sub(r'<u>(.*?)</u>', r'<u>\1</u>', html, flags=re.DOTALL)
        html = re.sub(r'<s>(.*?)</s>', r'<strike>\1</strike>', html, flags=re.DOTALL)
        
        # Remove the outer tag
        soup = BeautifulSoup(html, 'html.parser')
        if soup.find():
            inner_html = ''.join(str(c) for c in soup.find().children)
            return inner_html
        return html
    
    def export_to_pdf(
        self,
        pages_content: List[str],
        document_name: str,
        page_size=A4
    ) -> Tuple[str, Optional[str]]:
        """
        Export pages to PDF.
        
        Returns:
            Tuple of (file_path, error_message)
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = re.sub(r'[^\w\-_]', '_', document_name)
            filename = f"{safe_name}_{timestamp}.pdf"
            filepath = os.path.join(self.EXPORT_DIR, filename)
            
            # Create PDF document
            doc = SimpleDocTemplate(
                filepath,
                pagesize=page_size,
                rightMargin=inch,
                leftMargin=inch,
                topMargin=inch,
                bottomMargin=inch
            )
            
            styles = self.create_pdf_styles()
            elements = []
            
            # Add document title
            elements.append(Paragraph(document_name, styles['Title']))
            elements.append(Spacer(1, 20))
            
            # Process each page
            for i, page_content in enumerate(pages_content):
                if i > 0:
                    elements.append(PageBreak())
                
                page_elements = self.html_to_reportlab_elements(page_content, styles)
                elements.extend(page_elements)
            
            # Build PDF
            doc.build(elements)
            
            logger.info(f"PDF exported successfully: {filepath}")
            return filepath, None
        
        except Exception as e:
            logger.error(f"PDF export error: {e}")
            return "", str(e)
    
    def export_to_text(
        self,
        pages_content: List[str],
        document_name: str
    ) -> Tuple[str, Optional[str]]:
        """
        Export pages to plain text.
        
        Returns:
            Tuple of (file_path, error_message)
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = re.sub(r'[^\w\-_]', '_', document_name)
            filename = f"{safe_name}_{timestamp}.txt"
            filepath = os.path.join(self.EXPORT_DIR, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"{document_name}\n")
                f.write("=" * len(document_name) + "\n\n")
                
                for i, page_content in enumerate(pages_content):
                    if i > 0:
                        f.write("\n" + "-" * 50 + "\n\n")
                    
                    plain_text = self.html_to_plain_text(page_content)
                    f.write(plain_text)
                    f.write("\n")
            
            logger.info(f"Text exported successfully: {filepath}")
            return filepath, None
        
        except Exception as e:
            logger.error(f"Text export error: {e}")
            return "", str(e)
    
    def get_export_file(self, filepath: str) -> Optional[bytes]:
        """Read export file content."""
        try:
            with open(filepath, 'rb') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading export file: {e}")
            return None
    
    def delete_export_file(self, filepath: str) -> bool:
        """Delete an export file."""
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                return True
            return False
        except Exception as e:
            logger.error(f"Error deleting export file: {e}")
            return False


# Singleton instance
export_service = ExportService()
