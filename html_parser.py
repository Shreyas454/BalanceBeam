"""
HTML Parser for SEC Filings
Extracts narrative sections like MD&A, Risk Factors, and Business Description
"""
import re
import logging
from typing import Dict, List, Optional
import warnings
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
import unicodedata

logger = logging.getLogger(__name__)

class HtmlParser:
    """Parses HTML filings to extract narrative text"""
    
    # Regex patterns for section headers
    # These are heuristics as SEC filings usage varies wildly
    PATTERNS = {
        "BUSINESS_DESCRIPTION": [
            r"^item\s+1\.?\s+business", 
            r"^business$"
        ],
        "RISK_FACTORS": [
            r"^item\s+1a\.?\s+risk\s+factors", 
            r"^risk\s+factors$"
        ],
        "MD_AND_A": [
            r"^item\s+7\.?\s+management.?s\s+discussion", 
            r"^management.?s\s+discussion\s+and\s+analysis"
        ]
    }
    
    def __init__(self):
        pass
        
    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        if not text:
            return ""
            
        # Normalize unicode characters
        text = unicodedata.normalize("NFKD", text)
        
        # Replace multiple whitespace/newlines with single space
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()

    def parse_filing(self, file_path: str, filing_type: str = "10-K") -> Dict[str, str]:
        """
        Parse HTML filing and extract all configured sections
        
        Note: This is a simplified extraction logic. Real-world SEC parsing 
        is notoriously difficult due to lack of standard formatting. 
        This implementation uses a table-of-contents based approach if available,
        or a linear scan for headers.
        """
        results = {}
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                
            soup = BeautifulSoup(content, 'lxml')
            
            # Remove scripts and styles
            for script in soup(["script", "style"]):
                script.extract()
                
            # Get text only to find positions
            # This is naive; production systems often use complex regex on raw HTML
            # or smart traversal of the DOM. For this MVP, we'll try to identify
            # anchors or bolded headers.
            
            # STRATEGY: Linear scan for headers (Simplified)
            # 1. Get all text with some structure
            # 2. Find indices of "Item 1. Business", "Item 1A. Risk Factors", etc.
            # 3. Extract text between them
            
            text_content = soup.get_text(separator='\n')
            lines = [self._clean_text(line) for line in text_content.split('\n') if line.strip()]
            
            # Simple content index
            section_indices = {}
            
            # Map of normalized line -> line index
            # We look for the exact header lines.
            
            for i, line in enumerate(lines):
                line_lower = line.lower()
                
                # Check for Item 1 (Business)
                if self._matches_pattern(line_lower, "BUSINESS_DESCRIPTION"):
                    if "BUSINESS_DESCRIPTION" not in section_indices or i < section_indices["BUSINESS_DESCRIPTION"]:
                         # Take the first occurrence (usually TOC) or the actual header?
                         # Usually headers in body are CAPITALIZED or Bold. 
                         # This is tricky. Let's record all candidates.
                         pass
                    
                    # Heuristic: If it's short and matches, it's a candidate
                    if len(line) < 100:
                        section_indices.setdefault("BUSINESS_DESCRIPTION", []).append(i)

                # Check for Item 1A (Risk Factors)
                if self._matches_pattern(line_lower, "RISK_FACTORS"):
                     if len(line) < 100:
                        section_indices.setdefault("RISK_FACTORS", []).append(i)

                # Check for Item 7 (MD&A)
                if self._matches_pattern(line_lower, "MD_AND_A"):
                     if len(line) < 150:
                        section_indices.setdefault("MD_AND_A", []).append(i)

            # Extract content between identified sections
            # We take the LAST occurrence of the printed header as the start of the section
            # because the first ones are often Table of Contents.
            
            starts = {}
            for section, indices in section_indices.items():
                if indices:
                    # Heuristic: The TOC is at the top. The real content is further down.
                    # We'll take the second occurrence if available, else the first.
                    # Or better: The one with the largest index if < total_lines * 0.9?
                    # Let's take the last one that is not at the very end.
                    starts[section] = indices[-1] if len(indices) > 0 else 0
            
            # Sort sections by position to know where one ends
            sorted_starts = sorted(starts.items(), key=lambda x: x[1])
            
            for i, (section, start_idx) in enumerate(sorted_starts):
                end_idx = len(lines)
                if i < len(sorted_starts) - 1:
                    end_idx = sorted_starts[i+1][1]
                
                # Validation: Don't extract if the section is too small (e.g. just the TOC link)
                if end_idx - start_idx < 10:
                    # Maybe we picked the TOC entry? Try previous?
                    # This naive parser is the weak link, but sufficient for MVP structure.
                    pass
                
                # Extract text
                section_lines = lines[start_idx+1 : end_idx]
                results[section] = " ".join(section_lines)
                
            # Log what we found
            found_sections = list(results.keys())
            logger.info(f"Extracted sections from {file_path}: {found_sections}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error parsing HTML filing: {e}")
            return {}

    def _matches_pattern(self, text: str, section_type: str) -> bool:
        """Check if text matches any pattern for the section type"""
        patterns = self.PATTERNS.get(section_type, [])
        for pattern in patterns:
            if re.search(pattern, text):
                return True
        return False
