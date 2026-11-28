"""Documented greenhouse gas emission factors for personal sustainable transport & household energy estimates.

Sources:
- UK DESNZ / DEFRA 2024 Greenhouse Gas Conversion Factors for Company Reporting (Passenger vehicles & local bus/rail).
- US EPA Emission Factors for Greenhouse Gas Inventories (Grid electricity average benchmark & passenger vehicle comparison).

All calculations represent estimated personal tailpipe/operational CO2e avoided based on user-supplied distance and mode.
They do not claim direct city-wide AQI reduction from a single trip.
"""

TRANSPORT_FACTORS_KG_PER_KM = {
    "petrol_car_solo": {
        "label": "Petrol Car (Solo Driver)",
        "kg_co2e_per_km": 0.170,
        "source": "UK DESNZ/DEFRA 2024 average petrol passenger car",
    },
    "diesel_car_solo": {
        "label": "Diesel Car (Solo Driver)",
        "kg_co2e_per_km": 0.168,
        "source": "UK DESNZ/DEFRA 2024 average diesel passenger car",
    },
    "motorcycle": {
        "label": "Motorcycle / Scooter (Petrol)",
        "kg_co2e_per_km": 0.113,
        "source": "UK DESNZ/DEFRA 2024 average motorbike",
    },
    "carpool_2": {
        "label": "Carpool (2 occupants)",
        "kg_co2e_per_km": 0.085,
        "source": "Derived per-passenger share (0.170 / 2)",
    },
    "carpool_3": {
        "label": "Carpool (3+ occupants)",
        "kg_co2e_per_km": 0.057,
        "source": "Derived per-passenger share (0.170 / 3)",
    },
    "public_bus": {
        "label": "Public Bus",
        "kg_co2e_per_km": 0.096,
        "source": "UK DESNZ/DEFRA 2024 local bus average per passenger-km",
    },
    "metro_rail": {
        "label": "Metro / Commuter Rail",
        "kg_co2e_per_km": 0.035,
        "source": "UK DESNZ/DEFRA 2024 national/light rail per passenger-km",
    },
    "electric_vehicle": {
        "label": "Electric Vehicle (Grid-charged)",
        "kg_co2e_per_km": 0.047,
        "source": "UK DESNZ/DEFRA 2024 battery electric car (grid-mix dependent)",
    },
    "bicycle": {
        "label": "Cycling",
        "kg_co2e_per_km": 0.000,
        "source": "Zero direct tailpipe operational emissions",
    },
    "walking": {
        "label": "Walking",
        "kg_co2e_per_km": 0.000,
        "source": "Zero direct tailpipe operational emissions",
    },
}

ENERGY_ACTION_SAVINGS_KG = {
    "led_lighting_day": {
        "label": "Switch to LED / Turn off unused lights (est. 1.5 kWh saved)",
        "estimated_kwh_saved": 1.5,
        "kg_co2e_saved": 0.675,
        "assumption": "Assumes ~0.45 kg CO2e/kWh regional grid factor; actual grid intensity varies by country/region.",
    },
    "ac_thermostat_shift": {
        "label": "Raise AC cooling setpoint by 2°C or reduce runtime by 2h (est. 2.5 kWh saved)",
        "estimated_kwh_saved": 2.5,
        "kg_co2e_saved": 1.125,
        "assumption": "Assumes 1.25 kW average compressor draw for 2 hours at ~0.45 kg CO2e/kWh.",
    },
    "cold_wash_laundry": {
        "label": "Cold-water laundry & air drying instead of heated dryer (est. 2.8 kWh saved)",
        "estimated_kwh_saved": 2.8,
        "kg_co2e_saved": 1.260,
        "assumption": "Assumes electric dryer cycle avoidance (~2.8 kWh) at ~0.45 kg CO2e/kWh.",
    },
    "unplug_standby": {
        "label": "Eliminate phantom/standby appliance loads (est. 0.8 kWh saved)",
        "estimated_kwh_saved": 0.8,
        "kg_co2e_saved": 0.360,
        "assumption": "Assumes 0.8 kWh/day saved across entertainment & charger standby circuits.",
    },
}


def calculate_transport_co2_savings(
    distance_km: float,
    baseline_mode: str = "petrol_car_solo",
    chosen_mode: str = "public_bus",
) -> dict:
    dist = max(0.0, float(distance_km or 0.0))
    baseline = TRANSPORT_FACTORS_KG_PER_KM.get(baseline_mode, TRANSPORT_FACTORS_KG_PER_KM["petrol_car_solo"])
    chosen = TRANSPORT_FACTORS_KG_PER_KM.get(chosen_mode, TRANSPORT_FACTORS_KG_PER_KM["public_bus"])

    baseline_kg = round(dist * baseline["kg_co2e_per_km"], 4)
    chosen_kg = round(dist * chosen["kg_co2e_per_km"], 4)
    saved_kg = round(max(0.0, baseline_kg - chosen_kg), 4)

    return {
        "distance_km": round(dist, 2),
        "baseline_mode": baseline_mode,
        "baseline_label": baseline["label"],
        "chosen_mode": chosen_mode,
        "chosen_label": chosen["label"],
        "baseline_emissions_kg": baseline_kg,
        "chosen_emissions_kg": chosen_kg,
        "estimated_co2_saved_kg": saved_kg,
        "methodology_note": (
            f"Estimated using {baseline['source']} ({baseline['kg_co2e_per_km']} kg CO2e/km) "
            f"vs {chosen['source']} ({chosen['kg_co2e_per_km']} kg CO2e/km). "
            "Estimates reflect personal trip emissions avoided, not direct city-wide AQI changes."
        ),
    }


def calculate_energy_co2_savings(action_key: str) -> dict:
    action = ENERGY_ACTION_SAVINGS_KG.get(action_key)
    if not action:
        raise ValueError(f"Unsupported energy action: {action_key}")
    return {
        "action_key": action_key,
        "label": action["label"],
        "estimated_kwh_saved": action["estimated_kwh_saved"],
        "estimated_co2_saved_kg": action["kg_co2e_saved"],
        "assumption": action["assumption"],
    }


def get_emissions_methodology() -> dict:
    return {
        "transport_factors": TRANSPORT_FACTORS_KG_PER_KM,
        "energy_factors": ENERGY_ACTION_SAVINGS_KG,
        "disclaimer": (
            "All CO2 figures are transparent personal estimates derived from published conversion factors "
            "(UK DESNZ/DEFRA 2024 & standard grid-intensity benchmarks). Individual trip choices lower personal "
            "footprint; measurable city-wide AQI shifts depend on broader fleet, meteorology, and regional emissions."
        ),
    }
