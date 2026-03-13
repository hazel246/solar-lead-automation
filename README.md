# Solar Lead Automation

An AI-powered solar lead scoring and validation system built with Flask and Anthropic's Claude API.

## Features

- **Lead Validation**: Validates and cleans lead data (name, email, phone, address)
- **AI Scoring**: Uses Claude AI with 10+ years of solar sales expertise to score leads
- **Conversation Memory**: Multi-turn conversations for follow-up questions about leads
- **Batch Processing**: Process multiple leads from CSV files
- **Webhook API**: HTTP endpoint to integrate with forms and CRM systems

## Project Structure

```
solar_webhook/
├── app.py                 # Flask webhook endpoint for lead validation
├── solar_lead_scorer.py   # Lead scoring engine with AI integration
├── test.py               # Test suite for the webhook
└── sample_leads.csv      # Example lead data for testing
```

## Setup

1. **Install dependencies**:
   ```bash
   pip install flask anthropic python-dotenv
   ```

2. **Set up environment variables**:
   Create a `.env` file in the `solar_webhook/` directory:
   ```
   ANTHROPIC_API_KEY=your_api_key_here
   ```

3. **Run the Flask webhook**:
   ```bash
   python solar_webhook/app.py
   ```

4. **Run the lead scorer**:
   ```bash
   python solar_webhook/solar_lead_scorer.py
   ```

## API Usage

### POST /webhook
Validates a lead and returns AI-powered scoring:

```bash
curl -X POST http://localhost:5000/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "5551234567",
    "address": "123 Main St",
    "service_type": "solar_installation"
  }'
```

## Testing

Run the test suite:
```bash
python solar_webhook/test.py
```

## Technologies

- **Flask** - Web framework
- **Anthropic Claude API** - AI/LLM for lead scoring
- **Python** - Programming language
- **CSV** - Data processing for batch leads

## License

MIT
