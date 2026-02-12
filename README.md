# LinkedIn Outreach Agent

Create personalized LinkedIn messages using AI.

---

## Quick Start

### Setup (Windows & Mac)

1. **Get Grok API Key**
   - Visit: https://x.ai/api
   - Sign up/login with your X (Twitter) account
   - Generate an API key
   - Copy the API key

2. **Configure API Key**
   - Open `.env` file in the project root
   - Paste your API key: `GROK_API_KEY=your-key-here`
   - Save the file

3. **Install Dependencies**
   ```
   pip install -r requirements.txt
   ```

4. **Run the App**
   ```
   streamlit run app.py
   ```

5. **Open Browser**
   - App opens at http://localhost:8501
   - Upload a LinkedIn profile PDF and generate messages!

---

## How to Use

1. **Download LinkedIn Profile PDF:**
   - Go to the prospect's LinkedIn profile
   - Click the "More" button (three dots)
   - Select "Save to PDF" or "Download profile"
   - Save the PDF file

2. **Upload PDF in the App:**
   - Click "Browse files" or drag & drop the PDF
   - The app will automatically extract name, LinkedIn URL, and profile content

3. **Add Context (Optional):**
   - Enter any additional context about how you know them

4. **Generate Messages:**
   - Click "Generate Messages"
   - Wait 10-30 seconds for AI processing
   - Review the 3 personalized message variants

5. **Copy & Send:**
   - Click "📋 Copy" on your favorite message
   - Click "💬 Send Message" to open LinkedIn
   - Paste and send!

---

## Requirements

- Windows 10/11 or Mac
- 8GB RAM minimum
- Internet connection
- Grok API key (get from https://x.ai/api) - add to `.env` file
- Python 3.8+ with pip

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| App won't start | Check that Grok API key is set in `.env` file |
| "API key missing" error | Add `GROK_API_KEY=your-key` to `.env` file |
| PDF parsing fails | Ensure PDF is a valid LinkedIn profile export |
| Copy button doesn't work | Use modern browser (Chrome, Firefox, Edge) - clipboard API requires HTTPS or localhost |
| Slow response | Normal - AI takes 10-30 seconds |
| Port in use | Close other apps using port 8501 |

---

## Support

Contact: Subhashini Uniyal  
Thinker Media Group
