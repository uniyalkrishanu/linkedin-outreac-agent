# Advanced Usage & Deployment Guide

## Workflow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    LINKEDIN OUTREACH AGENT                   │
└─────────────────────────────────────────────────────────────┘

INPUT: LinkedIn Profile URLs + Context
  │
  ├─────────────────────────────────────────────────────────┐
  │                                                         │
  ▼                                                         │
┌──────────────────────┐                                    │
│  DATA COLLECTION     │                                    │
│                      │                                    │
│  Options:            │                                    │
│  • Manual Copy/Paste │                                    │
│  • Browser Auto      │                                    │
│  • API Service       │                                    │
└──────────────────────┘                                    │
  │                                                         │
  │ Profile Text/HTML                                       │
  ▼                                                         │
┌──────────────────────┐                                    │
│ PROFILE ANALYSIS     │                                    │
│ (Claude API)         │                                    │
│                      │                                    │
│ Extracts:            │                                    │
│ • Skills             │                                    │
│ • Pain Points        │                                    │
│ • Interests          │                                    │
│ • Conversation Hooks │                                    │
│ • Fit Score (0-10)   │                                    │
└──────────────────────┘                                    │
  │                                                         │
  │ Structured Analysis JSON                                │
  ▼                                                         │
┌──────────────────────┐                                    │
│ FIT ASSESSMENT       │                                    │
│                      │                                    │
│ Score < Threshold?   ├─── YES ──► SKIP (Low Priority)   │
│                      │                                    │
└──────────────────────┘                                    │
  │                                                         │
  │ NO (Good Fit)                                           │
  ▼                                                         │
┌──────────────────────┐                                    │
│ MESSAGE GENERATION   │                                    │
│ (Claude API)         │                                    │
│                      │                                    │
│ Generates:           │                                    │
│ • 3 Variants         │                                    │
│ • Personalized       │                                    │
│ • Different Angles   │                                    │
│ • Scored 1-10        │                                    │
└──────────────────────┘                                    │
  │                                                         │
  │ Message Variants                                        │
  ▼                                                         │
┌──────────────────────┐                                    │
│ QUALITY CONTROL      │                                    │
│                      │                                    │
│ • Check Min Score    │                                    │
│ • Flag Templates     │                                    │
│ • Select Best        │                                    │
└──────────────────────┘                                    │
  │                                                         │
  │ Recommended Message                                     │
  ▼                                                         │
┌──────────────────────┐                                    │
│ HUMAN REVIEW         │◄───────────────────────────────────┘
│                      │
│ You decide:          │
│ • Send as-is         │
│ • Edit & send        │
│ • Try different var  │
│ • Skip prospect      │
└──────────────────────┘
  │
  │ Approved Message
  ▼
OUTPUT: Personalized LinkedIn Messages
```

## Data Flow Details

### Input Data Structure
```
prospects.csv
├── name: "Jane Smith"
├── linkedin_url: "https://linkedin.com/in/janesmith"
└── notes: "Met at TechConf, interested in scaling"
```

### Intermediate Data
```json
{
  "profile_analysis": {
    "fit_score": 9,
    "pain_points": [...],
    "conversation_hooks": [...]
  }
}
```

### Output Data
```csv
name,role,company,fit_score,message,status
Jane Smith,VP Eng,TechCo,9,"Hi Jane...",ready
```

## Deployment Options

### Option 1: Local Development (Current Setup)

**Best for**: Testing, small batches (< 50 profiles)

```bash
# Run on your laptop
python src/agent.py --mode batch
```

**Pros:**
- Simple setup
- Full control
- No infrastructure costs

**Cons:**
- Must keep computer running
- Manual operation
- No scheduling

### Option 2: Cloud VM Deployment

**Best for**: Regular batches (50-500 profiles)

```bash
# Deploy to AWS EC2, Google Cloud, or Digital Ocean

# 1. Launch Ubuntu VM
# 2. Clone repository
git clone your-repo-url
cd linkedin-outreach-agent

# 3. Install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 4. Configure
# Upload your config.yaml with API key

# 5. Set up cron for scheduled runs
crontab -e
# Add: 0 9 * * 1 /path/to/venv/bin/python /path/to/agent.py --mode batch
```

**Pros:**
- Runs 24/7
- Can schedule
- Relatively cheap ($5-20/month)

**Cons:**
- Need to manage VM
- Manual file uploads

### Option 3: Serverless (AWS Lambda/Google Cloud Functions)

**Best for**: Large scale, automated workflows

```python
# lambda_handler.py
import json
from src.agent import LinkedInOutreachAgent

def lambda_handler(event, context):
    # Triggered by S3 upload of prospects.csv
    bucket = event['Records'][0]['s3']['bucket']['name']
    key = event['Records'][0]['s3']['object']['key']
    
    # Download prospects file
    # ... 
    
    # Initialize agent
    agent = LinkedInOutreachAgent()
    
    # Process batch
    results = agent.batch_process(prospects_file)
    
    # Upload results to S3
    # ...
    
    return {
        'statusCode': 200,
        'body': json.dumps(f'Processed {len(results)} profiles')
    }
```

**Pros:**
- Scales automatically
- Pay per use
- Event-driven

**Cons:**
- More complex setup
- Cold starts
- Time limits

### Option 4: Docker Container

**Best for**: Consistent deployment across environments

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "src/agent.py", "--mode", "batch"]
```

```bash
# Build
docker build -t linkedin-agent .

# Run
docker run -v $(pwd)/data:/app/data \
  -v $(pwd)/config:/app/config \
  linkedin-agent
```

## Integration Patterns

### 1. CRM Integration (HubSpot, Salesforce)

```python
# Add to agent.py

def sync_to_crm(self, result: Dict):
    """Sync processed prospect to CRM"""
    
    import requests
    
    # HubSpot example
    contact_data = {
        "properties": {
            "email": result.get('email'),
            "firstname": result.get('name').split()[0],
            "linkedin_url": result.get('linkedin_url'),
            "fit_score": result.get('analysis', {}).get('fit_score'),
            "outreach_message": result.get('formatted_message'),
            "message_personalization_score": result.get('personalization_score')
        }
    }
    
    headers = {
        "Authorization": f"Bearer {self.config['crm']['api_key']}",
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        "https://api.hubapi.com/crm/v3/objects/contacts",
        headers=headers,
        json=contact_data
    )
    
    return response.json()
```

### 2. Email Notification on Completion

```python
# Add to agent.py

def send_notification(self, results: List[Dict]):
    """Send email when batch completes"""
    
    import smtplib
    from email.mime.text import MIMEText
    
    summary = self._generate_summary(results)
    
    msg = MIMEText(summary)
    msg['Subject'] = f'LinkedIn Outreach Batch Complete ({len(results)} profiles)'
    msg['From'] = self.config['notifications']['from_email']
    msg['To'] = self.config['notifications']['to_email']
    
    with smtplib.SMTP(self.config['notifications']['smtp_host']) as server:
        server.send_message(msg)
```

### 3. Slack Integration

```python
def post_to_slack(self, result: Dict):
    """Post high-fit prospects to Slack"""
    
    if result.get('fit_score', 0) >= 8:
        slack_message = {
            "text": f"🎯 High-fit prospect: {result['name']}",
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*{result['name']}*\n{result['role']} at {result['company']}\nFit Score: {result['fit_score']}/10"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"```{result['formatted_message']}```"
                    }
                }
            ]
        }
        
        requests.post(
            self.config['slack']['webhook_url'],
            json=slack_message
        )
```

## Advanced Customizations

### Custom Analysis Criteria

Edit `prompts/analysis_prompt.txt` to add industry-specific insights:

```
# For FinTech consulting, add:
"fintech_specific": {
  "regulatory_awareness": [],
  "compliance_challenges": [],
  "security_focus": []
}
```

### A/B Testing Framework

```python
# src/ab_testing.py

class MessageABTest:
    """Track message variant performance"""
    
    def __init__(self):
        self.variants = {}
        
    def log_send(self, variant_id: str, recipient: str):
        """Log when a variant is sent"""
        pass
    
    def log_response(self, variant_id: str, response_type: str):
        """Log prospect response"""
        # response_type: 'positive', 'negative', 'none'
        pass
    
    def get_winning_variant(self) -> str:
        """Return variant with highest response rate"""
        pass
```

### Multi-Language Support

```python
# config.yaml
language: "en"  # or "es", "fr", etc.

# Adjust prompts for language
if config['language'] != 'en':
    analysis_prompt += f"\n\nRespond in {config['language']}"
```

## Performance Optimization

### Caching Profile Analysis

```python
import hashlib
import pickle

def get_cached_analysis(profile_data: str) -> Optional[Dict]:
    """Check if we've analyzed this profile before"""
    
    profile_hash = hashlib.md5(profile_data.encode()).hexdigest()
    cache_file = f"cache/analysis_{profile_hash}.pkl"
    
    if os.path.exists(cache_file):
        with open(cache_file, 'rb') as f:
            return pickle.load(f)
    return None

def cache_analysis(profile_data: str, analysis: Dict):
    """Save analysis to cache"""
    
    profile_hash = hashlib.md5(profile_data.encode()).hexdigest()
    cache_file = f"cache/analysis_{profile_hash}.pkl"
    
    with open(cache_file, 'wb') as f:
        pickle.dump(analysis, f)
```

### Parallel Processing

```python
from concurrent.futures import ThreadPoolExecutor

def batch_process_parallel(self, prospects: List[Dict], max_workers: int = 3):
    """Process multiple prospects in parallel"""
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(self.process_profile, p['name'], p['linkedin_url'])
            for p in prospects
        ]
        
        results = [f.result() for f in futures]
    
    return results
```

## Monitoring & Analytics

### Track Key Metrics

```python
class OutreachMetrics:
    def __init__(self):
        self.metrics = {
            'profiles_processed': 0,
            'avg_fit_score': 0,
            'messages_generated': 0,
            'avg_personalization_score': 0,
            'response_rate': 0,
            'meeting_conversion_rate': 0
        }
    
    def log_event(self, event_type: str, data: Dict):
        """Log metrics event"""
        # Send to analytics platform
        pass
```

### Cost Tracking

```python
def calculate_cost(self, results: List[Dict]) -> float:
    """Calculate Anthropic API costs"""
    
    total_input_tokens = sum(r.get('input_tokens', 0) for r in results)
    total_output_tokens = sum(r.get('output_tokens', 0) for r in results)
    
    # Claude Sonnet 4 pricing (example - check current prices)
    input_cost = (total_input_tokens / 1_000_000) * 3.00
    output_cost = (total_output_tokens / 1_000_000) * 15.00
    
    return input_cost + output_cost
```

## Security Best Practices

1. **Never commit API keys**: Use environment variables
2. **Encrypt sensitive data**: Use encryption for stored profiles
3. **Rate limit**: Prevent abuse with strict rate limiting
4. **Audit logs**: Track all API calls and data access
5. **Data retention**: Auto-delete old profile data

## Scaling Considerations

| Scale | Profiles/Month | Recommended Setup | Est. Cost |
|-------|---------------|-------------------|-----------|
| Small | < 50 | Local machine | $5-10 |
| Medium | 50-500 | Cloud VM + cron | $20-50 |
| Large | 500-5000 | Serverless + queue | $100-300 |
| Enterprise | 5000+ | Kubernetes + monitoring | $500+ |

## Next Steps

1. Start with local deployment and manual collection
2. Gather data on what works (response rates, message variants)
3. Refine prompts based on results
4. Automate data collection once process is proven
5. Scale infrastructure as needed
6. Integrate with your existing tools (CRM, email, etc.)
