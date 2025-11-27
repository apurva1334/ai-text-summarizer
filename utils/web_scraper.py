import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import re

def scrape_website(url: str) -> str:
    """
    Scrape main content from a website URL
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "header", "footer"]):
            script.decompose()
        
        # Try to find main content areas
        content_selectors = [
            'article',
            '.article',
            '#article',
            '.content',
            '#content',
            '.post-content',
            '.entry-content',
            'main',
            '.main-content'
        ]
        
        content = None
        for selector in content_selectors:
            content = soup.select_one(selector)
            if content:
                break
        
        # If no specific content area found, use body
        if not content:
            content = soup.find('body')
        
        if content:
            # Get text and clean it
            text = content.get_text()
            text = clean_text(text)
            return text
        else:
            return clean_text(soup.get_text())
            
    except Exception as e:
        raise Exception(f"Web scraping failed: {str(e)}")

def clean_text(text: str) -> str:
    """
    Clean and normalize extracted text
    """
    # Remove extra whitespace and newlines
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\n+', '\n', text)
    text = text.strip()
    
    return text