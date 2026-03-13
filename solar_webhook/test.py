import requests
import json
import time

# ============================================
# CONFIGURATION
# ============================================

WEBHOOK_URL = 'http://localhost:5000/webhook'
DELAY_BETWEEN_TESTS = 1  # seconds (to avoid overwhelming API)

# ============================================
# HELPER FUNCTION
# ============================================

def test_lead(test_name, data, test_number, total_tests):
    """
    Test a lead and display results in a clean, readable format
    
    Args:
        test_name: Description of the test
        data: Lead data to send
        test_number: Current test number
        total_tests: Total number of tests
    """
    print(f"\n{'='*70}")
    print(f"TEST {test_number}/{total_tests}: {test_name}")
    print(f"{'='*70}")
    
    # Show what we're sending
    print(f"\n📤 SENDING:")
    print(f"   Name: {data.get('name', 'N/A')}")
    print(f"   Email: {data.get('email', 'N/A')}")
    print(f"   Phone: {data.get('phone', 'N/A')}")
    print(f"   Address: {data.get('address', 'N/A')}")
    print(f"   Service: {data.get('service_type', 'N/A')}")
    
    # Send the request
    try:
        response = requests.post(WEBHOOK_URL, json=data)
        status = response.status_code
        result = response.json()
    except requests.exceptions.ConnectionError:
        print(f"\n❌ ERROR: Cannot connect to webhook!")
        print(f"   Make sure Flask is running: python app.py")
        return
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        return
    
    print(f"\n📡 STATUS: {status}")
    
    # ============================================
    # SUCCESS RESPONSE (200)
    # ============================================
    
    if status == 200:
        print(f"\n✅ SUCCESS - Lead Validated & Analyzed")
        
        # Show cleaned data
        print(f"\n📋 CLEANED DATA:")
        data_fields = result.get('data', {})
        print(f"   Name: {data_fields.get('name', 'N/A')}")
        print(f"   Email: {data_fields.get('email', 'N/A')}")
        print(f"   Phone: {data_fields.get('phone', 'N/A')}")
        print(f"   Address: {data_fields.get('address', 'N/A')}")
        print(f"   Service: {data_fields.get('service_type', 'N/A')}")
        
        # Show AI analysis
        ai = result.get('ai_analysis', {})
        
        if ai.get('lead_analyzed'):
            print(f"\n🤖 AI ANALYSIS:")
            print(f"   Lead Quality: {ai.get('lead_quality', 'N/A').upper()}")
            print(f"   Urgency: {ai.get('urgency', 'N/A').upper()}")
            print(f"   Budget Note: {ai.get('budget_note', 'N/A')}")
            
            print(f"\n💬 PERSONALIZED MESSAGE:")
            message = ai.get('personalized_message', 'N/A')
            # Wrap long messages
            if len(message) > 70:
                words = message.split()
                lines = []
                current_line = "   "
                for word in words:
                    if len(current_line) + len(word) + 1 <= 73:
                        current_line += word + " "
                    else:
                        lines.append(current_line.rstrip())
                        current_line = "   " + word + " "
                lines.append(current_line.rstrip())
                print("\n".join(lines))
            else:
                print(f"   {message}")
        else:
            print(f"\n⚠️ AI Analysis Failed:")
            print(f"   {ai.get('error', 'Unknown error')}")
    
    # ============================================
    # ERROR RESPONSE (400)
    # ============================================
    
    elif status == 400:
        print(f"\n❌ VALIDATION FAILED")
        print(f"\n📝 Errors found:")
        for error in result.get('errors', []):
            print(f"   • {error}")
    
    # ============================================
    # OTHER STATUS CODES
    # ============================================
    
    else:
        print(f"\n⚠️ UNEXPECTED STATUS: {status}")
        print(f"Response: {json.dumps(result, indent=2)}")

# ============================================
# TEST SUITE
# ============================================

def run_tests():
    """Run the complete test suite"""
    
    print("\n" + "="*70)
    print("🧪 SOLAR LEAD VALIDATION & AI ANALYSIS - COMPREHENSIVE TEST SUITE")
    print("="*70)
    print(f"Webhook URL: {WEBHOOK_URL}")
    print(f"Delay between tests: {DELAY_BETWEEN_TESTS} second(s)")
    print("="*70)
    
    # Define all test cases
    tests = [
        # TEST 1: High-Quality Lead
        (
            "High-Quality Lead - Premium Location + Corporate Email",
            {
                "name": "Robert Chen",
                "email": "robert.chen@techcorp.com",
                "phone": "5559998888",  # Clean format
                "address": "789 Executive Drive, Beverly Hills, CA 90210",
                "service_type": "solar panels"
            }
        ),
        
        # TEST 2: High-Quality Lead with Formatted Phone
        (
            "High-Quality Lead - Formatted Phone Number",
            {
                "name": "Jennifer Williams",
                "email": "j.williams@enterprise.com",
                "phone": "(555) 888-7777",  # Should clean this
                "address": "456 Luxury Lane, Manhattan, NY 10001",
                "service_type": "solar panels"
            }
        ),
        
        # TEST 3: Medium-Quality Lead
        (
            "Medium-Quality Lead - Standard Residential",
            {
                "name": "Sarah Johnson",
                "email": "sarah@email.com",
                "phone": "555-123-4567",  # Should clean this
                "address": "456 Oak Avenue, Springfield, IL",
                "service_type": "solar panels"
            }
        ),
        
        # TEST 4: Low-Quality Lead (Just Exploring)
        (
            "Low-Quality Lead - Consultation Only",
            {
                "name": "Mike Smith",
                "email": "mike123@gmail.com",
                "phone": "5551112222",
                "address": "123 Main St, Apt 4B, Anytown, USA",
                "service_type": "consultation"
            }
        ),
        
        # TEST 5: Battery Installation
        (
            "Battery Installation Inquiry",
            {
                "name": "Lisa Anderson",
                "email": "l.anderson@email.com",
                "phone": "555 777 4444",  # Spaces - should clean
                "address": "890 Maple Street, Austin, TX 78701",
                "service_type": "battery"
            }
        ),
        
        # TEST 6: Maintenance Request
        (
            "Maintenance Request - Existing Customer",
            {
                "name": "David Park",
                "email": "david.park@company.com",
                "phone": "555.333.9999",  # Dots - should clean
                "address": "567 Pine Road, Seattle, WA 98101",
                "service_type": "maintenance"
            }
        ),
        
        # TEST 7: Messy Data (Should Clean)
        (
            "Messy Data - Extra Spaces & Mixed Case",
            {
                "name": "  Maria Garcia  ",  # Extra spaces
                "email": "MARIA@EMAIL.COM",  # Uppercase - should lowercase
                "phone": "(555) 222-3333",  # Parentheses & dashes
                "address": "  234 Elm Street, Portland, OR  ",  # Extra spaces
                "service_type": "Solar Panels"  # Mixed case - should lowercase
            }
        ),
        
        # TEST 8: International Format Phone
        (
            "International Phone Format",
            {
                "name": "Ahmed Hassan",
                "email": "ahmed@email.com",
                "phone": "+1-555-444-5555",  # Plus sign and dashes
                "address": "789 Global Avenue, Miami, FL 33101",
                "service_type": "solar panels"
            }
        ),
        
        # TEST 9: Invalid - Empty Name
        (
            "Invalid Lead - Empty Name",
            {
                "name": "",  # EMPTY - should fail
                "email": "test@email.com",
                "phone": "5551234567",
                "address": "123 Test St",
                "service_type": "consultation"
            }
        ),
        
        # TEST 10: Invalid - Bad Email
        (
            "Invalid Lead - Bad Email Format",
            {
                "name": "John Doe",
                "email": "not-an-email",  # No @ - should fail
                "phone": "5551234567",
                "address": "456 Test Ave",
                "service_type": "battery"
            }
        ),
        
        # TEST 11: Invalid - Phone Too Short
        (
            "Invalid Lead - Phone Too Short",
            {
                "name": "Jane Smith",
                "email": "jane@email.com",
                "phone": "12345",  # Only 5 digits - should fail
                "address": "789 Test Blvd",
                "service_type": "solar panels"
            }
        ),
        
        # TEST 12: Invalid - Multiple Errors
        (
            "Invalid Lead - Multiple Validation Errors",
            {
                "name": "",  # Empty
                "email": "bad-email",  # Invalid format
                "phone": "123",  # Too short
                "address": "",  # Empty
                "service_type": "windows"  # Not in valid list
            }
        ),
    ]
    
    total_tests = len(tests)
    
    # Run each test
    for i, (test_name, test_data) in enumerate(tests, 1):
        test_lead(test_name, test_data, i, total_tests)
        
        # Wait between tests (except after last one)
        if i < total_tests:
            time.sleep(DELAY_BETWEEN_TESTS)
    
    # Summary
    print(f"\n{'='*70}")
    print(f"✅ TEST SUITE COMPLETE - {total_tests} tests run")
    print(f"{'='*70}\n")

# ============================================
# RUN THE TESTS
# ============================================

if __name__ == '__main__':
    run_tests()