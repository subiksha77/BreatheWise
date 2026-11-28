"""
Official Indian CPCB National AQI Calculator

Implements the Central Pollution Control Board (CPCB) National Air Quality Index
methodology as per official guidelines.

Reference: CPCB National Air Quality Index (AQI) Guidelines
"""
from typing import Dict, Optional
import math
import logging

logger = logging.getLogger(__name__)


class CPCBAQICalculator:
    """
    Calculate Indian National AQI using official CPCB methodology.
    
    Pollutants: PM2.5, PM10, NO2, SO2, CO, O3, NH3, Pb
    Categories: Good, Satisfactory, Moderately Polluted, Poor, Very Poor, Severe
    """
    
    # Official CPCB AQI Breakpoints
    # Format: (C_low, C_high, I_low, I_high)
    BREAKPOINTS = {
        'pm2_5': [  # 24-hour average, µg/m³
            (0, 30, 0, 50),
            (31, 60, 51, 100),
            (61, 90, 101, 200),
            (91, 120, 201, 300),
            (121, 250, 301, 400),
            (251, 999, 401, 500),
        ],
        'pm10': [  # 24-hour average, µg/m³
            (0, 50, 0, 50),
            (51, 100, 51, 100),
            (101, 250, 101, 200),
            (251, 350, 201, 300),
            (351, 430, 301, 400),
            (431, 999, 401, 500),
        ],
        'no2': [  # 24-hour average, µg/m³
            (0, 40, 0, 50),
            (41, 80, 51, 100),
            (81, 180, 101, 200),
            (181, 280, 201, 300),
            (281, 400, 301, 400),
            (401, 999, 401, 500),
        ],
        'so2': [  # 24-hour average, µg/m³
            (0, 40, 0, 50),
            (41, 80, 51, 100),
            (81, 380, 101, 200),
            (381, 800, 201, 300),
            (801, 1600, 301, 400),
            (1601, 9999, 401, 500),
        ],
        'co': [  # 8-hour average, mg/m³
            (0, 1.0, 0, 50),
            (1.1, 2.0, 51, 100),
            (2.1, 10, 101, 200),
            (10.1, 17, 201, 300),
            (17.1, 34, 301, 400),
            (34.1, 99, 401, 500),
        ],
        'o3': [  # 8-hour average, µg/m³
            (0, 50, 0, 50),
            (51, 100, 51, 100),
            (101, 168, 101, 200),
            (169, 208, 201, 300),
            (209, 748, 301, 400),
            (749, 9999, 401, 500),
        ],
        'nh3': [  # 24-hour average, µg/m³
            (0, 200, 0, 50),
            (201, 400, 51, 100),
            (401, 800, 101, 200),
            (801, 1200, 201, 300),
            (1201, 1800, 301, 400),
            (1801, 9999, 401, 500),
        ],
        'pb': [  # 24-hour average, µg/m³
            (0, 0.5, 0, 50),
            (0.51, 1.0, 51, 100),
            (1.1, 2.0, 101, 200),
            (2.1, 3.0, 201, 300),
            (3.1, 3.5, 301, 400),
            (3.51, 99, 401, 500),
        ],
    }
    
    # AQI Categories
    CATEGORIES = [
        (0, 50, 'Good', '#009933', 'Minimal Impact'),
        (51, 100, 'Satisfactory', '#58ff09', 'Minor breathing discomfort to sensitive people'),
        (101, 200, 'Moderately Polluted', '#fff700', 'Breathing discomfort to people with lung, heart disease, children and older adults'),
        (201, 300, 'Poor', '#ff7e00', 'Breathing discomfort to most people on prolonged exposure'),
        (301, 400, 'Very Poor', '#ff0000', 'Respiratory illness on prolonged exposure'),
        (401, 500, 'Severe', '#990000', 'Affects healthy people and seriously impacts those with existing diseases'),
    ]
    
    # Required averaging periods (hours)
    AVERAGING_PERIODS = {
        'pm2_5': 24,
        'pm10': 24,
        'no2': 24,
        'so2': 24,
        'co': 8,
        'o3': 8,
        'nh3': 24,
        'pb': 24,
    }
    
    # Minimum data sufficiency: 16 hours for 24-hour average, 6 hours for 8-hour average
    MIN_DATA_HOURS = {
        pollutant: 16 for pollutant in ('pm2_5', 'pm10', 'no2', 'so2', 'co', 'o3', 'nh3', 'pb')
    }
    
    @staticmethod
    def calculate_sub_index(pollutant: str, concentration: float) -> Optional[int]:
        """
        Calculate AQI sub-index for a single pollutant using official CPCB formula.
        
        Formula: I_p = [(I_high - I_low) / (C_high - C_low)] × (C_p - C_low) + I_low
        
        Args:
            pollutant: Pollutant name (pm2_5, pm10, no2, so2, co, o3, nh3, pb)
            concentration: Pollutant concentration in appropriate units
        
        Returns:
            AQI sub-index (0-500) or None if invalid
        """
        if pollutant not in CPCBAQICalculator.BREAKPOINTS:
            logger.warning(f"Unknown pollutant: {pollutant}")
            return None
        
        if concentration is None:
            return None
        try:
            concentration = float(concentration)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(concentration) or concentration < 0:
            return None
        
        # Round concentration to 1 decimal place as per CPCB guidelines
        concentration = round(concentration, 1)
        
        breakpoints = CPCBAQICalculator.BREAKPOINTS[pollutant]
        
        # Interpolate across the published CPCB concentration ranges.
        for c_low, c_high, i_low, i_high in breakpoints:
            if c_low <= concentration <= c_high:
                # Apply official CPCB interpolation formula
                if c_high == c_low:
                    sub_index = i_low
                else:
                    sub_index = ((i_high - i_low) / (c_high - c_low)) * (concentration - c_low) + i_low
                
                return round(sub_index)
        
        # Concentrations above the final published breakpoint remain capped at AQI 500.
        return 500
    
    @staticmethod
    def get_category(aqi: int) -> Dict[str, str]:
        """
        Get AQI category information.
        
        Returns:
            Dictionary with category, color, and health_implication
        """
        if aqi is None:
            return {
                'category': 'Unknown',
                'color': '#808080',
                'health_implication': 'AQI could not be calculated'
            }
        
        for aqi_low, aqi_high, category, color, health_impl in CPCBAQICalculator.CATEGORIES:
            if aqi_low <= aqi <= aqi_high:
                return {
                    'category': category,
                    'color': color,
                    'health_implication': health_impl
                }
        
        # AQI > 500
        return {
            'category': 'Severe',
            'color': '#7e0023',
            'health_implication': 'Emergency conditions - entire population affected'
        }
    
    @staticmethod
    def calculate_cpcb_aqi(
        pollutants: Dict[str, float],
        data_availability: Optional[Dict[str, int]] = None,
        source_type: str = 'unknown'
    ) -> Dict:
        """
        Calculate overall Indian National AQI from pollutant concentrations.
        
        CPCB Rules:
        1. At least 3 pollutants required
        2. At least one must be PM2.5 or PM10
        3. Each pollutant needs sufficient data coverage (16h for 24h avg, 6h for 8h avg)
        4. Overall AQI is the maximum sub-index
        
        Args:
            pollutants: Dictionary of pollutant concentrations
                       pm2_5, pm10 (µg/m³), no2, so2, o3, nh3, pb (µg/m³), co (mg/m³)
            data_availability: Hours of valid data for each pollutant
            source_type: 'cpcb_station', 'model_estimate', 'other'
        
        Returns:
            Dictionary with AQI calculation results and metadata
        """
        result = {
            'available': False,
            'aqi': None,
            'category': None,
            'color': None,
            'health_implication': None,
            'prominent_pollutant': None,
            'sub_indices': {},
            'pollutants_used': [],
            'pollutants_insufficient': [],
            'pollutants_missing': [],
            'data_sufficiency': 'insufficient',
            'calculation_standard': 'Indian CPCB National AQI',
            'source_type': source_type,
            'warnings': [],
        }

        if source_type == 'model_estimate':
            result['data_sufficiency'] = 'unsuitable_source'
            result['warnings'].append(
                "CPCB National AQI unavailable: Open-Meteo model values are estimates/forecasts, "
                "not CPCB-quality ground station observations."
            )
            return result
        
        # Validate pollutants and calculate sub-indices
        valid_sub_indices = {}
        
        for pollutant_key, concentration in pollutants.items():
            if concentration is None:
                result['pollutants_missing'].append(pollutant_key)
                continue

            try:
                concentration = float(concentration)
            except (TypeError, ValueError):
                result['pollutants_missing'].append(pollutant_key)
                continue
            if not math.isfinite(concentration) or concentration < 0:
                result['pollutants_missing'].append(pollutant_key)
                result['warnings'].append(f"{pollutant_key.upper()}: invalid or negative concentration")
                continue
            
            # Check data sufficiency if provided
            if data_availability and pollutant_key in data_availability:
                hours_available = data_availability[pollutant_key]
                min_required = CPCBAQICalculator.MIN_DATA_HOURS.get(pollutant_key, 16)
                
                if hours_available < min_required:
                    result['pollutants_insufficient'].append(pollutant_key)
                    result['warnings'].append(
                        f"{pollutant_key.upper()}: Only {hours_available}h available, need {min_required}h minimum"
                    )
                    continue
            else:
                result['pollutants_insufficient'].append(pollutant_key)
                result['warnings'].append(
                    f"{pollutant_key.upper()}: valid hourly coverage is missing"
                )
                continue
            
            # Calculate sub-index
            sub_index = CPCBAQICalculator.calculate_sub_index(pollutant_key, concentration)
            
            if sub_index is not None:
                valid_sub_indices[pollutant_key] = sub_index
                result['sub_indices'][pollutant_key] = sub_index
                result['pollutants_used'].append(pollutant_key)
        
        # Apply CPCB minimum data requirements
        num_valid_pollutants = len(valid_sub_indices)
        has_particulate = 'pm2_5' in valid_sub_indices or 'pm10' in valid_sub_indices
        
        # Check if requirements are met
        if num_valid_pollutants < 3:
            result['warnings'].append(
                f"Insufficient pollutants: {num_valid_pollutants} valid, minimum 3 required for CPCB AQI"
            )
            result['data_sufficiency'] = 'insufficient_pollutants'
            return result
        
        if not has_particulate:
            result['warnings'].append(
                "No PM2.5 or PM10 data: At least one particulate matter measurement required for CPCB AQI"
            )
            result['data_sufficiency'] = 'missing_particulate'
            return result
        
        # Calculate overall AQI as maximum sub-index
        overall_aqi = max(valid_sub_indices.values())
        prominent_pollutant = max(valid_sub_indices, key=valid_sub_indices.get)
        
        category_info = CPCBAQICalculator.get_category(overall_aqi)
        
        result.update({
            'available': True,
            'aqi': overall_aqi,
            'category': category_info['category'],
            'color': category_info['color'],
            'health_implication': category_info['health_implication'],
            'prominent_pollutant': prominent_pollutant.upper().replace('_', '.'),
            'data_sufficiency': 'sufficient',
        })
        
        # Add warnings for model estimates vs official monitoring
        if source_type == 'model_estimate':
            result['warnings'].append(
                "This is a CPCB AQI estimate calculated from model data, not official CPCB station monitoring"
            )
        
        return result
    
    @staticmethod
    def convert_units(pollutant: str, value: float, from_unit: str, to_unit: str = None) -> Optional[float]:
        """
        Convert pollutant units to CPCB standard units.
        
        Standard units:
        - PM2.5, PM10, NO2, SO2, O3, NH3, Pb: µg/m³
        - CO: mg/m³
        """
        if value is None or value < 0:
            return None
        
        # CO conversions
        if pollutant == 'co':
            if from_unit == 'µg/m³' or from_unit == 'ug/m³':
                return value / 1000  # Convert µg/m³ to mg/m³
            elif from_unit == 'ppm':
                # CO: 1 ppm = 1.145 mg/m³ at 25°C
                return value * 1.145
        
        # Other pollutants already in µg/m³
        return value
