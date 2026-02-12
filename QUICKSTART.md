# Quick Start Guide

Get up and running with the LinkedIn Outreach Agent in 5 minutes.

## Prerequisites

- Python 3.8 or higher
- Anthropic API key (get from https://console.anthropic.com/)
- LinkedIn account (for manual data collection)

## Step 1: Installation

```bash
# Navigate to project directory
cd linkedin-outreach-agent

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Mac/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Configuration

1. **Set up your API key**:

```bash
# Edit config/config.yaml
# Replace "your-api-key-here" with your actual Anthropic API key
```

2. **Configure your company info**:

Edit `config/config.yaml` and update:
- `company.name`: Your company name
- `company.service`: What you offer
- `company.value_proposition`: Your value prop
- `company.your_name`: Your name
- `target_audience`: Who you're targeting

## Step 3: Collect Your First Profile

### Manual Method (Recommended for First Try)

1. Visit a LinkedIn profile
2. Copy all the text (Cmd+A / Ctrl+A, then Cmd+C / Ctrl+C)
3. Save to `data/raw_profiles/firstname_lastname.txt`

Example:
```bash
mkdir -p data/raw_profiles
# Create a file: data/raw_profiles/john_doe.txt
# Paste the LinkedIn profile text
```

A sample profile has already been created for you at:
`data/raw_profiles/john_doe_sample.txt`

## Step 4: Process Single Profile

```bash
cd src
python agent.py --mode single \
  --name "John Doe" \
  --url "https://www.linkedin.com/in/johndoe"
```

This will:
1. Look for `data/raw_profiles/john_doe.txt`
2. Analyze the profile using Claude
3. Generate 3 message variants
4. Save results to `data/outputs/`

## Step 5: Review Output

Check `data/outputs/` for:
- Full JSON analysis
- Personalized messages
- Personalization scores
- Conversation hooks identified

## Step 6: Batch Processing

1. **Create your prospects list**:

Edit `data/prospects.csv`:
```csv
name,linkedin_url,notes
Jane Smith,https://linkedin.com/in/janesmith,Met at TechConf
John Doe,https://linkedin.com/in/johndoe,Referred by Sarah
```

2. **Collect profiles manually**:
   - Visit each LinkedIn profile
   - Copy and save to `data/raw_profiles/[name].txt`

3. **Run batch processing**:
```bash
cd src
python agent.py --mode batch --prospects ../data/prospects.csv
```

4. **Review results**:
   - `data/outputs/messages_[timestamp].csv` - Ready-to-send messages
   - `data/outputs/batch_results_[timestamp].json` - Full analysis

## Common Commands

```bash
# Process single profile
python src/agent.py --mode single --name "John Smith" --url "https://linkedin.com/in/johnsmith"

# Process batch with custom prospects file
python src/agent.py --mode batch --prospects data/my_prospects.csv

# Test the analyzer directly
cd src
python profile_analyzer.py

# Test message generator
python message_generator.py
```

## Troubleshooting

### "API key not found"
- Check that `config/config.yaml` has valid API key
- Key should start with `sk-ant-`

### "Profile file not found"
- Make sure you saved the profile text to correct path
- Path should be: `data/raw_profiles/[name].txt`
- Name should match exactly (underscores for spaces)

### "Rate limit exceeded"
- Wait a minute and try again
- Adjust `rate_limiting.max_requests_per_minute` in config

### Messages seem too generic
- Lower `quality.min_personalization_score` to see more variants
- Add more context in the `notes` field of prospects.csv
- Ensure profile data includes recent posts/activities

## Tips for Best Results

1. **Include rich profile data**: Recent posts, achievements, and activities lead to better personalization
2. **Add context**: Use the "notes" field to add context (how you met, mutual connections, etc.)
3. **Review before sending**: Always review AI-generated messages
4. **Track what works**: Note which messages get responses
5. **Refine your prompts**: Edit `prompts/message_prompt.txt` to match your style

## Next Steps

- Try browser automation (see README.md)
- Set up API-based collection (see data_collector.py)
- Customize message templates (edit prompts/message_prompt.txt)
- Integrate with your CRM

## Need Help?

- Check the full README.md
- Review example outputs in data/outputs/
- Look at the code comments in src/
- Test individual components before batch processing
