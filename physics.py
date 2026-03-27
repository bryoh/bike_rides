import numpy as np
import math
from typing import Dict, Any

class PhysicsEngine:
    def __init__(self):
        # Constants
        self.g = 9.81  # m/s^2
        self.rho_air = 1.225  # kg/m^3 (Standard air density)

    def calculate_bearing(self, lat1, lon1, lat2, lon2):
        """
        Calculates the bearing between two points in degrees.
        """
        lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
        lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)
        
        y = math.sin(lon2_rad - lon1_rad) * math.cos(lat2_rad)
        x = math.cos(lat1_rad) * math.sin(lat2_rad) - \
            math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(lon2_rad - lon1_rad)
        
        bearing = math.degrees(math.atan2(y, x))
        return (bearing + 360) % 360

    def calculate_virtual_power(self, 
                                speed_ms: float, 
                                grade_pct: float, 
                                total_weight_kg: float,
                                cda: float, 
                                crr: float,
                                wind_speed_ms: float = 0.0,
                                wind_direction_deg: float = 0.0,
                                segment_bearing_deg: float = 0.0) -> float:
        """
        Estimates total power (Watts) using physics: P_total = P_grav + P_roll + P_aero.
        """
        # 1. Gravity Power: P_grav = m * g * v * sin(theta)
        # For small angles, sin(theta) approx grade (e.g., 0.05 for 5%)
        grade_decimal = grade_pct / 100.0
        p_grav = total_weight_kg * self.g * speed_ms * grade_decimal
        
        # 2. Rolling Resistance: P_roll = m * g * v * Crr * cos(theta)
        # cos(theta) approx 1 for cycling grades
        p_roll = total_weight_kg * self.g * speed_ms * crr
        
        # 3. Aero Drag: P_aero = 0.5 * rho * CdA * (v_bike + v_wind_comp)^2 * (v_bike)
        # Effective wind component: Cosine of the difference between bearing and wind dir
        # Wind direction is "from" (e.g., 270 is from West). 
        # Bearing is "towards" (e.g., 90 is towards East).
        # We need relative wind direction.
        angle_diff_rad = math.radians(wind_direction_deg - segment_bearing_deg)
        wind_component = wind_speed_ms * math.cos(angle_diff_rad) # Headwind is positive
        
        v_eff = speed_ms + wind_component
        # We only apply aero if v_eff > 0, though physics says drag is squared.
        # Wind speed can be negative (tailwind).
        p_aero = 0.5 * self.rho_air * cda * (v_eff**2) * speed_ms
        
        # Total Power
        p_total = p_grav + p_roll + p_aero
        
        return max(0, p_total) # Power can't be negative

class FatigueModel:
    def __init__(self, ctl_days=42, atl_days=7):
        self.ctl_days = ctl_days
        self.atl_days = atl_days

    def calculate_trimp(self, duration_sec: float, avg_hr: float, max_hr: float, rest_hr: float = 60.0) -> float:
        """
        Calculates TRIMP (Training Impulse) using the Banister model.
        """
        if not avg_hr or not max_hr:
            return 0.0
            
        hrr = (avg_hr - rest_hr) / (max_hr - rest_hr) # Heart Rate Reserve %
        duration_min = duration_sec / 60.0
        
        # Coefficient for males (1.92) - Using standard value
        trimp = duration_min * hrr * 0.64 * math.exp(1.92 * hrr)
        return trimp

    def calculate_metrics(self, daily_trimp_series):
        """
        Calculates CTL, ATL, and TSB from a daily series of TRIMP values.
        daily_trimp_series: A list/array of TRIMP values per day.
        """
        # Simple weighted moving average (EMA)
        # CTL = Today's TRIMP * (1-e^-1/42) + Yesterday's CTL * (e^-1/42)
        # Simplified:
        alpha_ctl = 2 / (self.ctl_days + 1)
        alpha_atl = 2 / (self.atl_days + 1)
        
        ctl = [0.0]
        atl = [0.0]
        
        for t in daily_trimp_series:
            ctl.append(t * alpha_ctl + ctl[-1] * (1 - alpha_ctl))
            atl.append(t * alpha_atl + atl[-1] * (1 - alpha_atl))
            
        ctl = ctl[1:]
        atl = atl[1:]
        tsb = [c - a for c, a in zip(ctl, atl)]
        
        return ctl, atl, tsb

if __name__ == "__main__":
    engine = PhysicsEngine()
    # Test: 102kg, 20km/h (5.55m/s), 5% grade, CdA 0.35, Crr 0.005
    p = engine.calculate_virtual_power(5.55, 5.0, 102, 0.35, 0.005)
    print(f"Estimated Power: {p:.2f} W")
