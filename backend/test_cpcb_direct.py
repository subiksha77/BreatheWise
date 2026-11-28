from utils.cpcb_aqi_calculator import CPCBAQICalculator

# Test with sample Open-Meteo data
pollutants = {
    'pm2_5': 20.9,
    'pm10': 17.1,
    'no2': 4.3,
    'so2': 5.0,
    'o3': 107.0,
    'co': 0.5,  # mg/m³ after conversion
}

result = CPCBAQICalculator.calculate_cpcb_aqi(
    pollutants=pollutants,
    data_availability=None,
    source_type='model_estimate'
)

print("CPCB AQI Calculation Result:")
print(f"  Available: {result.get('available')}")
print(f"  AQI: {result.get('aqi')}")
print(f"  Category: {result.get('category')}")
print(f"  Prominent: {result.get('prominent_pollutant')}")
print(f"  Pollutants Used: {result.get('pollutants_used')}")
print(f"  Warnings: {result.get('warnings')}")
