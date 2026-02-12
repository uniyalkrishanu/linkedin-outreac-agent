"""
LinkedIn Message Generator Module
Supports both OpenAI API and Ollama (local)
"""

import logging
import json
import os
from typing import Dict, Any, List

from utils import load_prompt_template

logger = logging.getLogger(__name__)


class MessageGenerator:
    """Generate personalized LinkedIn messages using LLM"""
    
    def __init__(self, config: Dict):
        self.config = config
        
        # Prioritize environment variables from startup script
        self.provider = os.environ.get('AI_PROVIDER') or config.get('provider', 'openai')
        self.model = os.environ.get('AI_MODEL') or config.get('model', 'gpt-4o-mini')
        
        self.message_template = load_prompt_template('message_prompt.txt')
        
        # Initialize client based on provider
        logger.info(f"Final Detection - Provider: {self.provider}, Model: {self.model}")
        
        if self.provider == 'ollama':
            import ollama
            self.client = ollama
            logger.info(f"Initialized MessageGenerator with Ollama: {self.model}")
        elif self.provider == 'openai':
            from openai import OpenAI
            api_key = os.environ.get('OPENAI_API_KEY') or config.get('openai_api_key')
            
            if not api_key:
                logger.error("OpenAI provider selected but no API key found!")
                raise ValueError("OpenAI API key missing. Please provide it in START.bat, config.yaml, or .env")
                
            self.client = OpenAI(api_key=api_key)
            logger.info(f"Initialized MessageGenerator with OpenAI: {self.model}")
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
            logger.info(f"Initialized MessageGenerator with Grok: {self.model}")
        else:
            logger.error(f"Unknown AI provider: {self.provider}")
            raise ValueError(f"Unsupported AI provider: {self.provider}")
    
    def generate(self, analysis: Dict, custom_context: str = "", num_variants: int = 3) -> List[Dict]:
        """Generate personalized message variants"""
        name = analysis.get('name', analysis.get('basic_info', {}).get('name', 'Unknown'))
        logger.info(f"Generating messages for {name}")
        
        prompt = self._prepare_message_prompt(analysis, custom_context, num_variants)
        
        try:
            if self.provider == 'ollama':
                try:
                    response = self.client.chat(
                        model=self.model,
                        messages=[{'role': 'user', 'content': prompt}],
                        options={'temperature': 0.7}
                    )
                    response_text = response['message']['content']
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
                    temperature=0.7,
                    max_tokens=3000
                )
                response_text = response.choices[0].message.content
            
            variants = self._parse_message_response(response_text)
            
            # Score and sort
            for variant in variants:
                variant['calculated_personalization_score'] = self._calculate_personalization_score(variant)
            
            variants.sort(key=lambda x: x.get('calculated_personalization_score', 0), reverse=True)
            
            logger.info(f"Generated {len(variants)} message variants for {name}")
            return variants
            
        except Exception as e:
            logger.error(f"Error generating messages: {e}")
            raise
    
    def _prepare_message_prompt(self, analysis: Dict, custom_context: str, num_variants: int) -> str:
        """Prepare the message generation prompt"""
        company = self.config.get('company', {})
        style = self.config.get('message_style', {})
        
        return self.message_template.format(
            profile_analysis=json.dumps(analysis, indent=2),
            company_name=company.get('name', ''),
            service=company.get('service', ''),
            value_proposition=company.get('value_proposition', ''),
            your_name=company.get('your_name', ''),
            your_title=company.get('your_title', ''),
            tone=style.get('tone', 'professional'),
            length=style.get('length', 'medium'),
            include_cta=style.get('include_cta', True),
            cta_type=style.get('cta_type', 'soft'),
            custom_context=custom_context or "None provided",
            num_variants=num_variants
        )
    
    def _parse_message_response(self, response_text: str) -> List[Dict]:
        """Parse message variants from response"""
        variants = []
        
        # Try to find JSON blocks
        json_blocks = []
        text = response_text
        
        while '```json' in text or ('{' in text and '"variant_number"' in text):
            if '```json' in text:
                start = text.find('```json') + 7
                end = text.find('```', start)
                if end > start:
                    json_blocks.append(text[start:end].strip())
                    text = text[end+3:]
                else:
                    break
            elif '```' in text:
                start = text.find('```') + 3
                end = text.find('```', start)
                if end > start:
                    json_blocks.append(text[start:end].strip())
                    text = text[end+3:]
                else:
                    break
            else:
                start = text.find('{')
                end = text.find('}', start) + 1
                depth = 1
                for i in range(start + 1, len(text)):
                    if text[i] == '{':
                        depth += 1
                    elif text[i] == '}':
                        depth -= 1
                        if depth == 0:
                            end = i + 1
                            break
                if end > start:
                    json_blocks.append(text[start:end])
                    text = text[end:]
                else:
                    break
        
        for block in json_blocks:
            try:
                parsed = json.loads(block)
                if isinstance(parsed, dict) and 'message' in parsed:
                    variants.append(parsed)
                elif isinstance(parsed, list):
                    variants.extend([v for v in parsed if isinstance(v, dict) and 'message' in v])
            except json.JSONDecodeError:
                continue
        
        if not variants:
            variants = [self._create_fallback_message(response_text)]
        
        return variants
    
    def _create_fallback_message(self, response_text: str) -> Dict:
        """Create fallback if parsing fails"""
        clean_text = response_text.replace('```json', '').replace('```', '').strip()
        if len(clean_text) > 500:
            clean_text = clean_text[:500]
        
        return {
            "variant_number": 1,
            "message": clean_text,
            "personalization_score": 5,
            "personalization_elements": [],
            "conversation_hook_used": "General",
            "estimated_response_rate": "10-15%"
        }
    
    def _calculate_personalization_score(self, variant: Dict) -> int:
        """Calculate personalization score"""
        score = variant.get('personalization_score', 5)
        elements = variant.get('personalization_elements', [])
        score += min(len(elements), 3)
        return min(score, 10)
