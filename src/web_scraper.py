"""
Web scraping and crawling functionality.
Simple, reliable implementation using requests and BeautifulSoup.
"""
import re
import requests
from typing import List, Optional, Dict
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from langchain_text_splitters import RecursiveCharacterTextSplitter


@dataclass
class ScrapedContent:
    """Represents scraped content from a URL."""
    url: str
    title: str
    content: str
    markdown: str
    links: List[str]
    metadata: Dict


@dataclass
class CrawlConfig:
    """Configuration for GPT-style crawling."""
    url: str  # Starting URL
    match: Optional[str] = None  # URL pattern to match (glob style)
    selector: Optional[str] = None  # CSS selector to grab content from
    max_pages_to_crawl: int = 10  # Max pages to crawl
    max_depth: int = 2  # Max crawl depth
    same_domain_only: bool = True  # Stay on same domain
    keywords: Optional[List[str]] = None  # Keywords to prioritize


class GPTCrawler:
    """
    GPT-style web crawler using requests and BeautifulSoup.
    Reliable, synchronous implementation that works with Streamlit.
    """
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", " ", ""]
        )
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        })
    
    def validate_url(self, url: str) -> bool:
        """Validate if the URL is properly formatted."""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
    
    def normalize_url(self, url: str) -> str:
        """Normalize URL by adding https if missing."""
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url
    
    def _match_url_pattern(self, url: str, pattern: str) -> bool:
        """Match URL against a glob pattern."""
        import fnmatch
        return fnmatch.fnmatch(url, pattern)
    
    def _html_to_markdown(self, soup: BeautifulSoup, selector: Optional[str] = None) -> str:
        """Convert HTML to clean markdown-like text."""
        # If selector provided, use only that content
        if selector:
            content_elem = soup.select_one(selector)
            if content_elem:
                # Create a copy to avoid modifying original
                soup = BeautifulSoup(str(content_elem), 'html.parser')
        
        # Remove unwanted elements
        for tag in soup.find_all(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe', 'noscript', 'form', 'button']):
            tag.decompose()
        
        markdown_lines = []
        
        # Process headings
        for i in range(1, 7):
            for heading in soup.find_all(f'h{i}'):
                text = heading.get_text(strip=True)
                if text:
                    markdown_lines.append(f"{'#' * i} {text}\n")
        
        # Process lists
        for ul in soup.find_all(['ul', 'ol']):
            for li in ul.find_all('li', recursive=False):
                text = li.get_text(strip=True)
                if text:
                    markdown_lines.append(f"- {text}")
        
        # Process paragraphs
        for p in soup.find_all('p'):
            text = p.get_text(separator=' ', strip=True)
            if text and len(text) > 10:
                markdown_lines.append(f"\n{text}\n")
        
        # Process code blocks
        for code in soup.find_all(['code', 'pre']):
            text = code.get_text(strip=True)
            if text:
                markdown_lines.append(f"\n```\n{text}\n```\n")
        
        # Get any remaining text
        remaining = soup.get_text(separator='\n', strip=True)
        if remaining and len(remaining) > 50:
            markdown_lines.append(remaining)
        
        # Clean up
        content = '\n'.join(markdown_lines)
        content = re.sub(r'\n{3,}', '\n\n', content)
        content = re.sub(r' {2,}', ' ', content)
        
        return content.strip()
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract all links from the page."""
        links = []
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            if href.startswith('#') or href.startswith('javascript:') or href.startswith('mailto:'):
                continue
            full_url = urljoin(base_url, href)
            # Clean URL - remove fragments
            full_url = full_url.split('#')[0]
            if self.validate_url(full_url) and full_url not in links:
                links.append(full_url)
        return links[:100]
    
    def _extract_metadata(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract metadata from the page."""
        metadata = {"url": url}
        
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            metadata['description'] = meta_desc.get('content', '')
        
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        if meta_keywords:
            metadata['keywords'] = meta_keywords.get('content', '')
        
        og_title = soup.find('meta', property='og:title')
        if og_title:
            metadata['og_title'] = og_title.get('content', '')
        
        og_desc = soup.find('meta', property='og:description')
        if og_desc:
            metadata['og_description'] = og_desc.get('content', '')
        
        return metadata
    
    def _fetch_page(self, url: str) -> BeautifulSoup:
        """Fetch a page and return BeautifulSoup object."""
        response = self.session.get(url, timeout=30, verify=True)
        response.raise_for_status()
        return BeautifulSoup(response.content, 'html.parser')
    
    def scrape_url(self, url: str, selector: Optional[str] = None) -> ScrapedContent:
        """Scrape content from a single URL."""
        url = self.normalize_url(url)
        
        if not self.validate_url(url):
            raise ValueError(f"Invalid URL: {url}")
        
        soup = self._fetch_page(url)
        
        # Get title
        title = soup.title.string.strip() if soup.title and soup.title.string else "No title"
        
        # Extract metadata and links
        metadata = self._extract_metadata(soup, url)
        links = self._extract_links(soup, url)
        
        # Convert to markdown
        markdown_content = self._html_to_markdown(soup, selector)
        
        return ScrapedContent(
            url=url,
            title=title,
            content=markdown_content,
            markdown=markdown_content,
            links=links,
            metadata=metadata
        )
    
    def scrape_multiple_urls(self, urls: List[str], selector: Optional[str] = None) -> List[ScrapedContent]:
        """Scrape content from multiple URLs."""
        results = []
        for url in urls:
            try:
                content = self.scrape_url(url, selector)
                results.append(content)
            except Exception as e:
                print(f"Error scraping {url}: {e}")
        return results
    
    def deep_crawl(
        self,
        start_url: str,
        max_pages: int = 10,
        max_depth: int = 2,
        same_domain_only: bool = True,
        keywords: Optional[List[str]] = None,
        selector: Optional[str] = None,
        match_pattern: Optional[str] = None
    ) -> List[ScrapedContent]:
        """
        Deep crawl a website using BFS strategy.
        
        Args:
            start_url: The starting URL to crawl
            max_pages: Maximum number of pages to crawl
            max_depth: Maximum depth to crawl
            same_domain_only: Whether to stay on the same domain
            keywords: Optional keywords to prioritize relevant pages
            selector: CSS selector to extract content from
            match_pattern: URL pattern to match (glob style)
        """
        start_url = self.normalize_url(start_url)
        
        if not self.validate_url(start_url):
            raise ValueError(f"Invalid URL: {start_url}")
        
        base_domain = urlparse(start_url).netloc
        visited = set()
        to_visit = [(start_url, 0)]  # (url, depth)
        results = []
        
        while to_visit and len(results) < max_pages:
            url, depth = to_visit.pop(0)
            
            # Skip if already visited
            if url in visited:
                continue
            
            # Skip if exceeds depth
            if depth > max_depth:
                continue
            
            # Check domain restriction
            if same_domain_only and urlparse(url).netloc != base_domain:
                continue
            
            # Check URL pattern match
            if match_pattern and not self._match_url_pattern(url, match_pattern):
                continue
            
            visited.add(url)
            
            try:
                print(f"Crawling: {url}")
                content = self.scrape_url(url, selector)
                
                # Calculate keyword score if provided
                if keywords:
                    content_lower = content.content.lower()
                    score = sum(1 for kw in keywords if kw.lower() in content_lower)
                    content.metadata['keyword_score'] = score
                
                results.append(content)
                
                # Add links to queue (only if not at max depth)
                if depth < max_depth:
                    for link in content.links:
                        if link not in visited:
                            # Prioritize links with keywords in URL
                            if keywords and any(kw.lower() in link.lower() for kw in keywords):
                                to_visit.insert(0, (link, depth + 1))
                            else:
                                to_visit.append((link, depth + 1))
                
            except Exception as e:
                print(f"Error crawling {url}: {e}")
        
        # Sort by keyword score if keywords provided
        if keywords:
            results.sort(key=lambda x: x.metadata.get('keyword_score', 0), reverse=True)
        
        return results
    
    def crawl_website(
        self,
        start_url: str,
        max_pages: int = 10,
        same_domain_only: bool = True
    ) -> List[ScrapedContent]:
        """Crawl a website (alias for deep_crawl with default depth)."""
        return self.deep_crawl(
            start_url=start_url,
            max_pages=max_pages,
            max_depth=2,
            same_domain_only=same_domain_only
        )
    
    def crawl_with_config(self, config: CrawlConfig) -> List[ScrapedContent]:
        """Crawl using a GPT Crawler style config object."""
        return self.deep_crawl(
            start_url=config.url,
            max_pages=config.max_pages_to_crawl,
            max_depth=config.max_depth,
            same_domain_only=config.same_domain_only,
            keywords=config.keywords,
            selector=config.selector,
            match_pattern=config.match
        )
    
    def split_content(self, content: str) -> List[str]:
        """Split content into chunks."""
        return self.text_splitter.split_text(content)


# Aliases for backward compatibility
WebScraper = GPTCrawler
Crawl4AIScraper = GPTCrawler
