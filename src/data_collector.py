"""
LinkedIn Profile Data Collection Module

Supports multiple methods for collecting LinkedIn profile data:
1. Manual (copy/paste)
2. Browser automation (Selenium/Playwright)
3. API-based (third-party services)
"""

import logging
from pathlib import Path
from typing import Dict, Optional, List
import time

logger = logging.getLogger(__name__)


class LinkedInDataCollector:
    """
    Collect LinkedIn profile data using various methods
    """
    
    def __init__(self, config: Dict):
        self.config = config
        self.method = config.get('data_collection', {}).get('method', 'manual')
        logger.info(f"Initialized data collector with method: {self.method}")
    
    def collect_profile(self, linkedin_url: str, name: str) -> Dict[str, str]:
        """
        Collect profile data based on configured method
        
        Args:
            linkedin_url: LinkedIn profile URL
            name: Person's name for file organization
            
        Returns:
            Dict with profile_data and metadata
        """
        if self.method == 'manual':
            return self._collect_manual(linkedin_url, name)
        elif self.method == 'selenium':
            return self._collect_selenium(linkedin_url, name)
        elif self.method == 'playwright':
            return self._collect_playwright(linkedin_url, name)
        elif self.method == 'api':
            return self._collect_api(linkedin_url, name)
        else:
            raise ValueError(f"Unknown collection method: {self.method}")
    
    def _collect_manual(self, linkedin_url: str, name: str) -> Dict[str, str]:
        """
        Manual collection - reads from pre-saved files
        
        User should manually copy profile data and save to:
        data/raw_profiles/{name}.txt
        """
        file_path = Path(f"data/raw_profiles/{name}.txt")
        
        if not file_path.exists():
            logger.warning(f"Profile file not found: {file_path}")
            logger.info(f"Please:")
            logger.info(f"1. Visit: {linkedin_url}")
            logger.info(f"2. Copy all profile text")
            logger.info(f"3. Save to: {file_path}")
            
            # Create directory if it doesn't exist
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            return {
                'status': 'pending',
                'linkedin_url': linkedin_url,
                'name': name,
                'profile_data': None,
                'message': f'Please save profile data to {file_path}'
            }
        
        with open(file_path, 'r', encoding='utf-8') as f:
            profile_data = f.read()
        
        logger.info(f"Loaded profile data for {name} ({len(profile_data)} chars)")
        
        return {
            'status': 'success',
            'linkedin_url': linkedin_url,
            'name': name,
            'profile_data': profile_data,
            'collection_method': 'manual',
            'timestamp': time.time()
        }
    
    def _collect_selenium(self, linkedin_url: str, name: str) -> Dict[str, str]:
        """
        Collect using Selenium browser automation
        
        WARNING: Use cautiously to avoid LinkedIn restrictions
        """
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
        except ImportError:
            logger.error("Selenium not installed. Run: pip install selenium")
            raise
        
        browser_config = self.config.get('data_collection', {}).get('browser', {})
        headless = browser_config.get('headless', False)
        wait_time = browser_config.get('wait_time', 2)
        
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument('--headless')
        
        # Add user-agent to appear more human
        options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36')
        
        logger.info(f"Launching browser to collect: {linkedin_url}")
        
        driver = webdriver.Chrome(options=options)
        
        try:
            driver.get(linkedin_url)
            time.sleep(wait_time)
            
            # Wait for profile to load
            wait = WebDriverWait(driver, 10)
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            
            # Scroll to load lazy-loaded content
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(wait_time)
            
            # Get page source
            profile_html = driver.page_source
            
            # Also get visible text
            profile_text = driver.find_element(By.TAG_NAME, "body").text
            
            logger.info(f"Collected profile for {name} ({len(profile_text)} chars)")
            
            return {
                'status': 'success',
                'linkedin_url': linkedin_url,
                'name': name,
                'profile_data': profile_text,
                'profile_html': profile_html,
                'collection_method': 'selenium',
                'timestamp': time.time()
            }
            
        finally:
            driver.quit()
    
    def _collect_playwright(self, linkedin_url: str, name: str) -> Dict[str, str]:
        """
        Collect using Playwright browser automation
        
        Playwright is often more robust than Selenium
        """
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.error("Playwright not installed. Run: pip install playwright && playwright install")
            raise
        
        browser_config = self.config.get('data_collection', {}).get('browser', {})
        headless = browser_config.get('headless', False)
        wait_time = browser_config.get('wait_time', 2)
        
        logger.info(f"Launching Playwright browser to collect: {linkedin_url}")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            )
            page = context.new_page()
            
            try:
                page.goto(linkedin_url)
                page.wait_for_load_state('networkidle')
                time.sleep(wait_time)
                
                # Scroll to load content
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                time.sleep(wait_time)
                
                # Get content
                profile_html = page.content()
                profile_text = page.inner_text('body')
                
                logger.info(f"Collected profile for {name} ({len(profile_text)} chars)")
                
                return {
                    'status': 'success',
                    'linkedin_url': linkedin_url,
                    'name': name,
                    'profile_data': profile_text,
                    'profile_html': profile_html,
                    'collection_method': 'playwright',
                    'timestamp': time.time()
                }
                
            finally:
                browser.close()
    
    def _collect_api(self, linkedin_url: str, name: str) -> Dict[str, str]:
        """
        Collect using third-party API (e.g., Proxycurl, ScrapIn)
        
        This is the most compliant method but requires paid API access
        """
        import requests
        
        api_config = self.config.get('data_collection', {}).get('api', {})
        provider = api_config.get('provider')
        api_key = api_config.get('api_key')
        
        if not provider or not api_key:
            raise ValueError("API provider and key must be configured for API collection method")
        
        logger.info(f"Collecting via {provider} API: {linkedin_url}")
        
        if provider == 'proxycurl':
            return self._collect_proxycurl(linkedin_url, name, api_key)
        elif provider == 'scrapin':
            return self._collect_scrapin(linkedin_url, name, api_key)
        else:
            raise ValueError(f"Unsupported API provider: {provider}")
    
    def _collect_proxycurl(self, linkedin_url: str, name: str, api_key: str) -> Dict[str, str]:
        """Collect using Proxycurl API"""
        import requests
        
        endpoint = 'https://nubela.co/proxycurl/api/v2/linkedin'
        headers = {'Authorization': f'Bearer {api_key}'}
        params = {'url': linkedin_url}
        
        response = requests.get(endpoint, headers=headers, params=params)
        response.raise_for_status()
        
        data = response.json()
        
        # Convert structured data to text format for analysis
        profile_data = self._format_proxycurl_data(data)
        
        logger.info(f"Collected profile for {name} via Proxycurl")
        
        return {
            'status': 'success',
            'linkedin_url': linkedin_url,
            'name': name,
            'profile_data': profile_data,
            'raw_api_data': data,
            'collection_method': 'proxycurl',
            'timestamp': time.time()
        }
    
    def _collect_scrapin(self, linkedin_url: str, name: str, api_key: str) -> Dict[str, str]:
        """Collect using ScrapIn API"""
        import requests
        
        # ScrapIn API format (example - check their docs)
        endpoint = 'https://api.scrapin.io/enrichment/profile'
        headers = {'x-api-key': api_key}
        params = {'linkedinUrl': linkedin_url}
        
        response = requests.get(endpoint, headers=headers, params=params)
        response.raise_for_status()
        
        data = response.json()
        profile_data = str(data)  # Simple conversion
        
        logger.info(f"Collected profile for {name} via ScrapIn")
        
        return {
            'status': 'success',
            'linkedin_url': linkedin_url,
            'name': name,
            'profile_data': profile_data,
            'raw_api_data': data,
            'collection_method': 'scrapin',
            'timestamp': time.time()
        }
    
    def _format_proxycurl_data(self, data: Dict) -> str:
        """Format Proxycurl JSON data into readable text"""
        lines = []
        
        # Basic info
        if 'full_name' in data:
            lines.append(f"Name: {data['full_name']}")
        if 'headline' in data:
            lines.append(f"Headline: {data['headline']}")
        if 'summary' in data:
            lines.append(f"\nSummary:\n{data['summary']}")
        
        # Experience
        if 'experiences' in data:
            lines.append("\n--- Experience ---")
            for exp in data['experiences']:
                lines.append(f"\n{exp.get('title')} at {exp.get('company')}")
                if exp.get('description'):
                    lines.append(exp['description'])
        
        # Education
        if 'education' in data:
            lines.append("\n--- Education ---")
            for edu in data['education']:
                lines.append(f"{edu.get('school')} - {edu.get('degree_name')}")
        
        # Skills
        if 'skills' in data:
            lines.append(f"\n--- Skills ---")
            lines.append(", ".join(data['skills']))
        
        return "\n".join(lines)


def create_sample_profile_file():
    """Create a sample profile file for manual collection testing"""
    sample_dir = Path("data/raw_profiles")
    sample_dir.mkdir(parents=True, exist_ok=True)
    
    sample_content = """
John Doe
VP of Engineering at TechStartup Inc.
San Francisco Bay Area

About:
Passionate engineering leader with 15 years of experience building and scaling high-performing teams. 
Currently leading engineering at TechStartup as we scale from 20 to 100+ engineers.

Recent Activity:
- Posted about challenges in microservices migration
- Shared thoughts on team velocity during architectural changes
- Presented at EngineeringConf 2024 on "Scaling Teams Without Losing Culture"

Experience:
VP of Engineering | TechStartup Inc. | 2022 - Present
- Leading engineering organization through hypergrowth
- Migrating monolith to microservices architecture
- Building out platform team and DevOps practices

Director of Engineering | BigTech Corp | 2018 - 2022
- Managed 5 engineering teams (40+ engineers)
- Led cloud migration initiative
- Improved deployment frequency from monthly to daily

Skills:
Engineering Leadership, Microservices, Cloud Architecture, Team Building, 
Technical Strategy, Agile, DevOps, Platform Engineering
"""
    
    sample_file = sample_dir / "john_doe_sample.txt"
    with open(sample_file, 'w') as f:
        f.write(sample_content.strip())
    
    logger.info(f"Created sample profile file: {sample_file}")


if __name__ == "__main__":
    # Create sample file for testing
    create_sample_profile_file()
    print("Sample profile file created in data/raw_profiles/")
