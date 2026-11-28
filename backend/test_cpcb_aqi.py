#!/usr/bin/env python3
"""
Comprehensive Test Suite for Indian CPCB AQI Calculator
Tests all categories, edge cases, and data sufficiency rules
"""
from utils.cpcb_aqi_calculator import CPCBAQICalculator

def print_test(name, passed, details=""):
    status = "✓ PASS" if passed else "✗ FAIL"
    print(f"\n{status}: {name}")
    if details:
        print(f"  {details}")

print("="*70)
print("INDIAN CPCB AQI CALCULATOR - COMPREHENSIVE TEST SUITE")
print("="*70)

# TEST 1: Good Category (AQI 0-50)
print("\n[TEST 1] Good Category")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 25.0,  # Sub-index: 42
    'pm10': 45.0,   # Sub-index: 45
    'no2': 35.0,    # Sub-index: 44
    'so2': 30.0,    # Sub-index: 38
})
passed = result['available'] and result['aqi'] <= 50 and result['category'] == 'Good'
print_test("Good Category", passed, f"AQI: {result.get('aqi')}, Category: {result.get('category')}")

# TEST 2: Satisfactory Category (AQI 51-100)
print("\n[TEST 2] Satisfactory Category")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 50.0,  # Sub-index: 83
    'pm10': 90.0,   # Sub-index: 90
    'no2': 70.0,    # Sub-index: 88
    'so2': 60.0,    # Sub-index: 75
})
passed = result['available'] and 51 <= result['aqi'] <= 100 and result['category'] == 'Satisfactory'
print_test("Satisfactory Category", passed, f"AQI: {result.get('aqi')}, Category: {result.get('category')}")

# TEST 3: Moderately Polluted Category (AQI 101-200)
print("\n[TEST 3] Moderately Polluted Category")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 75.0,  # Sub-index: 150
    'pm10': 180.0,  # Sub-index: 134
    'no2': 130.0,   # Sub-index: 149
    'so2': 200.0,   # Sub-index: 139
})
passed = result['available'] and 101 <= result['aqi'] <= 200 and result['category'] == 'Moderately Polluted'
print_test("Moderately Polluted Category", passed, f"AQI: {result.get('aqi')}, Category: {result.get('category')}")

# TEST 4: Poor Category (AQI 201-300)
print("\n[TEST 4] Poor Category")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 110.0,  # Sub-index: 269
    'pm10': 300.0,   # Sub-index: 251
    'no2': 230.0,    # Sub-index: 251
    'so2': 600.0,    # Sub-index: 253
})
passed = result['available'] and 201 <= result['aqi'] <= 300 and result['category'] == 'Poor'
print_test("Poor Category", passed, f"AQI: {result.get('aqi')}, Category: {result.get('category')}")

# TEST 5: Very Poor Category (AQI 301-400)
print("\n[TEST 5] Very Poor Category")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 180.0,  # Sub-index: 348
    'pm10': 400.0,   # Sub-index: 365
    'no2': 350.0,    # Sub-index: 368
    'so2': 1200.0,   # Sub-index: 338
})
passed = result['available'] and 301 <= result['aqi'] <= 400 and result['category'] == 'Very Poor'
print_test("Very Poor Category", passed, f"AQI: {result.get('aqi')}, Category: {result.get('category')}")

# TEST 6: Severe Category (AQI 401-500)
print("\n[TEST 6] Severe Category")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 300.0,  # Sub-index: 462
    'pm10': 500.0,   # Sub-index: 475
    'no2': 450.0,    # Sub-index: 450
    'so2': 1800.0,   # Sub-index: 414
})
passed = result['available'] and 401 <= result['aqi'] <= 500 and result['category'] == 'Severe'
print_test("Severe Category", passed, f"AQI: {result.get('aqi')}, Category: {result.get('category')}")

# TEST 7: Prominent Pollutant Identification
print("\n[TEST 7] Prominent Pollutant Identification")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 90.0,   # Sub-index: 200
    'pm10': 100.0,   # Sub-index: 100
    'no2': 50.0,     # Sub-index: 63
    'so2': 60.0,     # Sub-index: 75
})
passed = result['available'] and result['prominent_pollutant'] == 'PM2.5'
print_test("Prominent Pollutant", passed, f"Prominent: {result.get('prominent_pollutant')}, AQI: {result.get('aqi')}")

# TEST 8: Insufficient Pollutants (< 3)
print("\n[TEST 8] Insufficient Pollutants")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 50.0,
    'pm10': 80.0,
})
passed = not result['available'] and result['data_sufficiency'] == 'insufficient_pollutants'
print_test("Insufficient Pollutants Check", passed, f"Available: {result['available']}, Reason: {result['data_sufficiency']}")

# TEST 9: Missing Particulate Matter
print("\n[TEST 9] Missing PM2.5 and PM10")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'no2': 50.0,
    'so2': 60.0,
    'o3': 80.0,
    'co': 1.5,
})
passed = not result['available'] and result['data_sufficiency'] == 'missing_particulate'
print_test("Missing Particulate Matter", passed, f"Available: {result['available']}, Reason: {result['data_sufficiency']}")

# TEST 10: Data Sufficiency Check (Insufficient Hours)
print("\n[TEST 10] Insufficient Data Hours")
result = CPCBAQICalculator.calculate_cpcb_aqi(
    pollutants={
        'pm2_5': 50.0,
        'pm10': 80.0,
        'no2': 60.0,
    },
    data_availability={
        'pm2_5': 10,  # Only 10 hours, need 16
        'pm10': 15,   # Only 15 hours, need 16
        'no2': 12,    # Only 12 hours, need 16
    }
)
passed = not result['available'] and 'insufficient' in result['data_sufficiency']
print_test("Data Sufficiency Check", passed, f"Available: {result['available']}, Warnings: {len(result.get('warnings', []))}")

# TEST 11: Valid Data with Sufficient Hours
print("\n[TEST 11] Valid Data with Sufficient Hours")
result = CPCBAQICalculator.calculate_cpcb_aqi(
    pollutants={
        'pm2_5': 60.0,
        'pm10': 90.0,
        'no2': 70.0,
        'so2': 65.0,
    },
    data_availability={
        'pm2_5': 20,  # 20 hours >= 16 required
        'pm10': 24,   # Full day
        'no2': 18,    # 18 hours >= 16 required
        'so2': 16,    # Exactly 16 hours
    }
)
passed = result['available'] and result['data_sufficiency'] == 'sufficient'
print_test("Valid Data with Hours", passed, f"AQI: {result.get('aqi')}, Pollutants used: {len(result.get('pollutants_used', []))}")

# TEST 12: CO 8-Hour Average Requirement
print("\n[TEST 12] CO 8-Hour Average")
result = CPCBAQICalculator.calculate_cpcb_aqi(
    pollutants={
        'pm2_5': 50.0,
        'pm10': 80.0,
        'co': 1.8,  # mg/m³
        'no2': 60.0,
    },
    data_availability={
        'pm2_5': 20,
        'pm10': 20,
        'co': 7,  # 7 hours >= 6 required for 8-hour average
        'no2': 18,
    }
)
passed = result['available'] and 'co' in result['pollutants_used']
print_test("CO 8-Hour Average", passed, f"CO included: {'co' in result.get('pollutants_used', [])}")

# TEST 13: Null/Missing Values
print("\n[TEST 13] Handling Null Values")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 50.0,
    'pm10': None,  # Missing
    'no2': 60.0,
    'so2': 65.0,
})
passed = result['available'] and 'pm10' in result['pollutants_missing']
print_test("Null Value Handling", passed, f"Missing: {result.get('pollutants_missing')}")

# TEST 14: Negative Values
print("\n[TEST 14] Rejecting Negative Values")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': -10.0,  # Invalid
    'pm10': 80.0,
    'no2': 60.0,
    'so2': 65.0,
})
passed = not result['available']  # Should fail due to insufficient valid pollutants
print_test("Negative Value Rejection", passed, f"Available: {result['available']}")

# TEST 15: Sub-Index Calculation Accuracy
print("\n[TEST 15] Sub-Index Calculation Accuracy")
# PM2.5 = 60 µg/m³ should give sub-index = 100 exactly (at breakpoint)
sub_index = CPCBAQICalculator.calculate_sub_index('pm2_5', 60.0)
passed = sub_index == 100
print_test("Sub-Index Accuracy", passed, f"PM2.5=60 -> Sub-Index={sub_index}, Expected=100")

# TEST 16: Sub-Index Interpolation
print("\n[TEST 16] Sub-Index Interpolation")
# PM2.5 = 45 µg/m³ (between 31-60) should interpolate correctly
# Formula: I = [(100-51)/(60-31)] * (45-31) + 51 = (49/29) * 14 + 51 ≈ 75
sub_index = CPCBAQICalculator.calculate_sub_index('pm2_5', 45.0)
expected = round(((100 - 51) / (60 - 31)) * (45 - 31) + 51)
passed = abs(sub_index - expected) <= 1
print_test("Sub-Index Interpolation", passed, f"PM2.5=45 -> Sub-Index={sub_index}, Expected≈{expected}")

# TEST 17: Multiple Pollutants - Maximum Selection
print("\n[TEST 17] Overall AQI is Maximum Sub-Index")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 30.0,   # Sub-index: 50
    'pm10': 100.0,   # Sub-index: 100
    'no2': 180.0,    # Sub-index: 200
    'so2': 60.0,     # Sub-index: 75
})
passed = result['available'] and result['aqi'] == 200 and result['prominent_pollutant'] == 'NO2'
print_test("Maximum Sub-Index", passed, f"AQI: {result.get('aqi')}, Prominent: {result.get('prominent_pollutant')}")

# TEST 18: CO Unit Conversion
print("\n[TEST 18] CO Unit Conversion")
# CO from µg/m³ to mg/m³
co_ugm3 = 1500.0  # µg/m³
co_mgm3 = CPCBAQICalculator.convert_units('co', co_ugm3, 'µg/m³')
passed = co_mgm3 == 1.5
print_test("CO Unit Conversion", passed, f"{co_ugm3} µg/m³ = {co_mgm3} mg/m³")

# TEST 19: All 8 Pollutants
print("\n[TEST 19] All 8 Pollutants")
result = CPCBAQICalculator.calculate_cpcb_aqi({
    'pm2_5': 50.0,
    'pm10': 90.0,
    'no2': 70.0,
    'so2': 65.0,
    'co': 1.5,
    'o3': 90.0,
    'nh3': 300.0,
    'pb': 0.8,
})
passed = result['available'] and len(result['pollutants_used']) == 8
print_test("All 8 Pollutants", passed, f"Pollutants used: {len(result.get('pollutants_used', []))}/8")

# TEST 20: Model Estimate Warning
print("\n[TEST 20] Model Estimate Source Warning")
result = CPCBAQICalculator.calculate_cpcb_aqi(
    pollutants={'pm2_5': 50.0, 'pm10': 80.0, 'no2': 60.0},
    source_type='model_estimate'
)
has_warning = any('model' in str(w).lower() for w in result.get('warnings', []))
passed = has_warning
print_test("Model Estimate Warning", passed, f"Has model warning: {has_warning}")

# SUMMARY
print("\n" + "="*70)
print("TEST SUITE COMPLETED")
print("="*70)
print("\nAll CPCB AQI calculation tests executed.")
print("Review results above for any failures.")
