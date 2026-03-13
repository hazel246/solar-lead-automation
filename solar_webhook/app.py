from flask import Flask, request, jsonify
import re
import time
from anthropic import Anthropic

# ============================================
# CONFIGURATION
# ============================================

app = Flask(__name__)

# Initialize Anthropic client
# Reads API key from ANTHROPIC_API_KEY environment variable in .env file
client = Anthropic()

# ============================================
# MAIN WEBHOOK ENDPOINT
# ============================================

@app.route('/webhook', methods=['POST'])
def validate_lead():
    """
    Solar Lead Validation & AI Analysis Webhook
    
    This function:
    1. Receives lead data from a form
    2. Validates all fields (name, email, phone, address, service_type)
    3. Cleans the data (removes spaces, formats consistently)
    4. Sends to Claude AI for intelligent analysis
    5. Returns validated data + AI insights
    
    Returns:
        200: Success with cleaned data and AI analysis
        400: Validation errors
    """
    
    # ============================================
    # STEP 1: GET THE DATA
    # ============================================
    
    data = request.get_json()
    
    # If no data was sent, return error immediately
    if not data:
        return jsonify({
            'status': 'error',
            'message': 'No data received'
        }), 400
    
    # Create a list to store any validation errors
    errors = []
    
    # ============================================
    # STEP 2: VALIDATE & CLEAN EACH FIELD
    # ============================================
    
    # ----- VALIDATE NAME -----
    name = data.get('name', '').strip()  # Remove leading/trailing spaces
    
    if not name:
        errors.append('Name is required')
    elif len(name) < 2:
        errors.append('Name must be at least 2 characters')
    elif len(name) > 100:
        errors.append('Name is too long (max 100 characters)')
    
    # ----- VALIDATE EMAIL -----
    email = data.get('email', '').strip().lower()  # Lowercase for consistency
    
    # Regex pattern to check if email looks valid
    # Pattern: something@something.something
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if not email:
        errors.append('Email is required')
    elif not re.match(email_pattern, email):
        errors.append('Email format is invalid')
    
    # ----- VALIDATE PHONE -----
    phone = data.get('phone', '').strip()
    
    # Clean phone: keep ONLY digits (remove parentheses, dashes, spaces, everything)
    # Example: "(555) 123-4567" becomes "5551234567"
    cleaned_phone = ''.join(filter(str.isdigit, phone))
    
    if not phone:
        errors.append('Phone is required')
    elif not cleaned_phone:
        errors.append('Phone must contain numbers')
    elif len(cleaned_phone) < 10 or len(cleaned_phone) > 15:
        errors.append('Phone must be between 10-15 digits')

    
    # ----- VALIDATE ADDRESS -----
    address = data.get('address', '').strip()
    
    if not address:
        errors.append('Address is required')
    elif len(address) < 5:
        errors.append('Address seems too short')
    
    # ----- VALIDATE SERVICE TYPE -----
    service_type = data.get('service_type', '').strip().lower()  # Lowercase for consistency
    
    # List of valid service types
    valid_services = ['solar panels','battery','maintenance','consultation']
    
    if not service_type:
        errors.append('Service type is required')
    elif service_type not in valid_services:
        errors.append(f'Service type must be one of: {", ".join(valid_services)}')
    
    # ============================================
    # STEP 3: IF VALIDATION FAILED, RETURN ERRORS
    # ============================================
    
    if errors:
        return jsonify({
            'status': 'error',
            'errors': errors
        }), 400
    
    # ============================================
    # STEP 4: CALL CLAUDE AI FOR ANALYSIS
    # ============================================
    
    try:
        # Create the AI prompt
        prompt = f"""You are analyzing a solar installation lead. Based on the information provided, assess:

1. Lead Quality (high/medium/low)
2. Urgency Level (immediate/soon/later)
3. Budget Likelihood (mention if service type indicates budget level)
4. Personalized Response Message (friendly, helpful, 2-3 sentences)

Lead Information:
- Name: {name}
- Email: {email}
- Phone: {cleaned_phone}
- Address: {address}
- Service Type: {service_type}

Return your analysis in this exact format:
LEAD_QUALITY: [high/medium/low]
URGENCY: [immediate/soon/later]
BUDGET_NOTE: [brief note about budget expectations]
MESSAGE: [personalized 2-3 sentence response]"""

        # Retry logic for handling temporary API issues
        max_retries = 3
        retry_delay = 2  # seconds
        
        for attempt in range(max_retries):
            try:
                print(f"🤖 Calling Claude AI (attempt {attempt + 1}/{max_retries})...")
                
                # Use prefilling to guarantee consistent format - Claude starts with LEAD_QUALITY:
                messages = [
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": "LEAD_QUALITY: "}  # Prefill: lock Claude into format
                ]
                
                # Call Claude API
                message = client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=1024,
                    temperature=0.2,  # Low temperature for consistent lead analysis
                    messages=messages
                    # No stop sequence - let Claude complete all sections naturally
                )
                
                # If successful, extract response and break out of retry loop
                ai_response = "LEAD_QUALITY: " + message.content[0].text
                print(f"✅ AI Response received successfully!")
                break
                
            except Exception as api_error:
                error_str = str(api_error)
                
                # If API is overloaded and we have retries left, wait and try again
                if ("overloaded" in error_str.lower() or "529" in error_str) and attempt < max_retries - 1:
                    print(f"⚠️ API temporarily overloaded, retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff (2s, 4s, 8s)
                    continue
                else:
                    # If it's a different error or last attempt, raise it
                    raise api_error
        
        # Parse the AI response into structured data
        ai_analysis = {
            'raw_analysis': ai_response,
            'lead_analyzed': True
        }
        
        # Extract structured fields from the response
        lines = ai_response.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('LEAD_QUALITY:'):
                ai_analysis['lead_quality'] = line.split(':', 1)[1].strip()
            elif line.startswith('URGENCY:'):
                ai_analysis['urgency'] = line.split(':', 1)[1].strip()
            elif line.startswith('BUDGET_NOTE:'):
                ai_analysis['budget_note'] = line.split(':', 1)[1].strip()
            elif line.startswith('MESSAGE:'):
                ai_analysis['personalized_message'] = line.split(':', 1)[1].strip()
        
    except Exception as e:
        # If AI analysis fails completely, still return success but note the error
        print(f"❌ AI Error: {str(e)}")
        ai_analysis = {
            'error': f'AI analysis failed: {str(e)}',
            'lead_analyzed': False
        }
    
    # ============================================
    # STEP 5: RETURN SUCCESS WITH DATA + AI INSIGHTS
    # ============================================
    
    return jsonify({
        'status': 'success',
        'message': 'Lead validated and analyzed successfully',
        'data': {
            'name': name,
            'email': email,
            'phone': cleaned_phone,  # Return the cleaned version
            'address': address,
            'service_type': service_type
        },
        'ai_analysis': ai_analysis
    }), 200

# ============================================
# RUN THE APP
# ============================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 SOLAR LEAD VALIDATION & AI ANALYSIS WEBHOOK")
    print("="*60)
    print("Server starting on http://localhost:5000")
    print("Webhook endpoint: http://localhost:5000/webhook")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)