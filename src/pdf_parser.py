"""
PDF Parser for LinkedIn Profile PDFs
Extracts name, LinkedIn URL, and profile content from downloaded LinkedIn profile PDFs
"""

import re
import logging
from typing import Dict, Optional
import pdfplumber

logger = logging.getLogger(__name__)


class LinkedInPDFParser:
    """Parse LinkedIn profile PDF files to extract profile information"""
    
    def __init__(self):
        self.linkedin_url_pattern = re.compile(
            r'(?:https?://)?(?:www\.)?linkedin\.com/in/[\w-]+/?',
            re.IGNORECASE
        )
        self.email_pattern = re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        )
    
    def parse_pdf(self, pdf_file) -> Dict[str, Optional[str]]:
        """
        Parse a LinkedIn profile PDF file
        
        Args:
            pdf_file: File-like object or file path to PDF
            
        Returns:
            Dict with 'name', 'url', 'profile_text', and 'raw_text'
        """
        try:
            # Extract text from PDF
            full_text = self._extract_text_from_pdf(pdf_file)
            
            # Extract components
            name = self._extract_name(full_text)
            url = self._extract_linkedin_url(full_text)
            profile_text = self._clean_profile_text(full_text)
            
            logger.info(f"Parsed PDF - Name: {name}, URL: {url}, Text length: {len(profile_text)}")
            
            return {
                'name': name,
                'url': url,
                'profile_text': profile_text,
                'raw_text': full_text,
                'success': True
            }
            
        except Exception as e:
            logger.error(f"Error parsing PDF: {e}")
            return {
                'name': None,
                'url': None,
                'profile_text': None,
                'raw_text': None,
                'success': False,
                'error': str(e)
            }
    
    def _extract_text_from_pdf(self, pdf_file) -> str:
        """Extract all text from PDF file"""
        text_parts = []
        
        # Handle both file path and file-like object
        if isinstance(pdf_file, str):
            pdf_path = pdf_file
            pdf = pdfplumber.open(pdf_path)
        else:
            # File-like object (from Streamlit uploader)
            # Reset file pointer to beginning in case it was read before
            if hasattr(pdf_file, 'seek'):
                pdf_file.seek(0)
            pdf = pdfplumber.open(pdf_file)
        
        try:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        finally:
            pdf.close()
            # Reset file pointer again for potential reuse
            if hasattr(pdf_file, 'seek') and not isinstance(pdf_file, str):
                pdf_file.seek(0)
        
        return '\n\n'.join(text_parts)
    
    def _extract_name(self, text: str) -> Optional[str]:
        """Extract person's name from PDF text"""
        lines = text.split('\n')
        
        # LinkedIn PDFs typically have name in first few lines
        # Look for lines that look like names (2-4 words, title case)
        for i, line in enumerate(lines[:10]):
            line = line.strip()
            if not line:
                continue
            
            # Skip common headers/footers
            if any(skip in line.lower() for skip in ['linkedin', 'profile', 'download', 'page']):
                continue
            
            # Check if line looks like a name (2-4 words, mostly letters)
            words = line.split()
            if 2 <= len(words) <= 4:
                # Check if mostly alphabetic
                if all(word.replace('-', '').replace("'", '').isalpha() for word in words):
                    # Check if title case or all caps (common for names)
                    if line.istitle() or line.isupper():
                        return line
        
        # Fallback: try to find name after "LinkedIn" or "Profile"
        for i, line in enumerate(lines[:15]):
            if 'linkedin' in line.lower() or 'profile' in line.lower():
                # Next non-empty line might be the name
                for j in range(i + 1, min(i + 5, len(lines))):
                    candidate = lines[j].strip()
                    if candidate and len(candidate.split()) <= 4:
                        if candidate.replace('-', '').replace("'", '').replace(' ', '').isalpha():
                            return candidate
        
        return None
    
    def _extract_linkedin_url(self, text: str) -> Optional[str]:
        """Extract LinkedIn profile URL from PDF text"""
        # Search for LinkedIn URLs
        matches = self.linkedin_url_pattern.findall(text)
        if matches:
            # Return first match, ensure it has https://
            url = matches[0]
            if not url.startswith('http'):
                url = 'https://' + url
            return url.rstrip('/')
        
        # Sometimes URLs are split across lines
        text_no_newlines = text.replace('\n', ' ').replace('\r', ' ')
        matches = self.linkedin_url_pattern.findall(text_no_newlines)
        if matches:
            url = matches[0]
            if not url.startswith('http'):
                url = 'https://' + url
            return url.rstrip('/')
        
        return None
    
    def _clean_profile_text(self, text: str) -> str:
        """Clean and format profile text for analysis"""
        # Remove excessive whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        
        # Remove common PDF artifacts
        text = re.sub(r'Page \d+ of \d+', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Downloaded on .*', '', text, flags=re.IGNORECASE)
        
        # Remove email addresses (privacy)
        text = self.email_pattern.sub('[email]', text)
        
        # Trim
        text = text.strip()
        
        return text


def test_pdf_parser(pdf_path: str):
    """Test function for PDF parser"""
    parser = LinkedInPDFParser()
    result = parser.parse_pdf(pdf_path)
    
    print("PDF Parsing Results:")
    print(f"Name: {result['name']}")
    print(f"URL: {result['url']}")
    print(f"Success: {result['success']}")
    print(f"\nProfile Text (first 500 chars):\n{result['profile_text'][:500] if result['profile_text'] else 'None'}")
    
    return result


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        test_pdf_parser(sys.argv[1])
    else:
        print("Usage: python pdf_parser.py <path_to_pdf>")
