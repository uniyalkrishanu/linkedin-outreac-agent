"""
LinkedIn Profile Analyzer Module
Supports both OpenAI API and Ollama (local)
"""

import logging
import json
import os
from typing import Dict, Any

from utils import load_prompt_template

logger = logging.getLogger(__name__)


class ProfileAnalyzer:
    """Analyze LinkedIn profiles using LLM"""
    
    def __init__(self, config: Dict):
        self.config = config
        
        # Prioritize environment variables from startup script
        self.provider = os.environ.get('AI_PROVIDER') or config.get('provider', 'openai')
        self.model = os.environ.get('AI_MODEL') or config.get('model', 'gpt-4o-mini')
        
        # Load analysis prompt template
        self.analysis_template = load_prompt_template('analysis_prompt.txt')
        
        # Initialize client based on provider
        logger.info(f"Final Detection - Provider: {self.provider}, Model: {self.model}")
        
        if self.provider == 'ollama':
            import ollama
            self.client = ollama
            logger.info(f"Initialized ProfileAnalyzer with Ollama: {self.model}")
        elif self.provider == 'openai':
            from openai import OpenAI
            api_key = os.environ.get('OPENAI_API_KEY') or config.get('openai_api_key')
            
            if not api_key:
                logger.error("OpenAI provider selected but no API key found!")
                raise ValueError("OpenAI API key missing. Please provide it in START.bat, config.yaml, or .env")
                
            self.client = OpenAI(api_key=api_key)
            logger.info(f"Initialized ProfileAnalyzer with OpenAI: {self.model}")
        elif self.provider == 'grok':
            from openai import OpenAI
            api_key = os.environ.get('GROK_API_KEY') or config.get('grok_api_key')
            
            if not api_key:
                logger.error("Grok provider selected but no API key found!")
                raise ValueError("Grok API key missing. Please provide it in .env file or config.yaml")
                
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://api.x.ai/v1"
            )
            logger.info(f"Initialized ProfileAnalyzer with Grok: {self.model}")
        else:
            logger.error(f"Unknown AI provider: {self.provider}")
            raise ValueError(f"Unsupported AI provider: {self.provider}")
    
    def analyze(self, profile_data: str, name: str, custom_context: str = "") -> Dict[str, Any]:
        """Analyze a LinkedIn profile and extract insights"""
        logger.info(f"Analyzing profile for {name}")
        
        prompt = self._prepare_analysis_prompt(profile_data, custom_context)
        
        try:
            if self.provider == 'ollama':
                try:
                    response = self.client.chat(
                        model=self.model,
                        messages=[{'role': 'user', 'content': prompt}],
                        options={'temperature': 0.3}
                    )
                    analysis_text = response['message']['content']
                except Exception as e:
                    msg = str(e).lower()
                    if "model" in msg and "not found" in msg:
                        raise RuntimeError(
                            f"Ollama model '{self.model}' is not installed. "
                            f"Run: ollama pull {self.model}"
                        ) from e
                    raise
            else:
                # Works for both OpenAI and Grok (both use OpenAI SDK)
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{'role': 'user', 'content': prompt}],
                    temperature=0.3,
                    max_tokens=2000
                )
                analysis_text = response.choices[0].message.content
            
            logger.info(f"Raw API response (first 500 chars): {analysis_text[:500]}")
            
            # Parse JSON from response
            analysis = self._parse_analysis_response(analysis_text)
            analysis['name'] = name
            
            logger.info(f"Successfully analyzed profile for {name}")
            logger.info(f"Fit score: {analysis.get('relevance_assessment', {}).get('fit_score', 'N/A')}/10")
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing profile: {e}")
            raise
    
    def _prepare_analysis_prompt(self, profile_data: str, custom_context: str = "") -> str:
        """Prepare the analysis prompt with profile data"""
        company = self.config.get('company', {})
        target = self.config.get('target_audience', {})
        
        prompt = self.analysis_template.format(
            profile_data=profile_data,
            target_industries=", ".join(target.get('industries', [])),
            target_roles=", ".join(target.get('roles', [])),
            service_description=company.get('service', ''),
            value_proposition=company.get('value_proposition', '')
        )
        
        if custom_context:
            prompt += f"\n\nAdditional context: {custom_context}"
        
        return prompt
    
    def _parse_analysis_response(self, response_text: str) -> Dict[str, Any]:
        """Parse analysis response, extracting JSON"""
        try:
            if '```json' in response_text:
                json_start = response_text.find('```json') + 7
                json_end = response_text.find('```', json_start)
                json_str = response_text[json_start:json_end].strip()
            elif '```' in response_text:
                json_start = response_text.find('```') + 3
                json_end = response_text.find('```', json_start)
                json_str = response_text[json_start:json_end].strip()
            else:
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                json_str = response_text[start:end]
            
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON: {e}")
            return self._create_fallback_analysis(response_text)
    
    def _create_fallback_analysis(self, response_text: str) -> Dict[str, Any]:
        """Create fallback analysis if JSON parsing fails"""
        return {
            "basic_info": {"name": "", "current_role": "", "current_company": ""},
            "professional_profile": {"key_skills": [], "expertise_areas": []},
            "relevance_assessment": {
                "fit_score": 5,
                "best_angle_for_outreach": "General professional connection"
            },
            "raw_analysis": response_text[:500]
        }
    
    def should_proceed_with_outreach(self, analysis: Dict, min_score: int = 5) -> bool:
        """Determine if profile meets minimum criteria"""
        fit_score = analysis.get('relevance_assessment', {}).get('fit_score', 0)
        return fit_score >= min_score
