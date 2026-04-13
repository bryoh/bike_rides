import pytest
from physics import PhysicsEngine, FatigueModel

def test_calculate_virtual_power_flat_no_wind():
    engine = PhysicsEngine()
    # 5 m/s, 0% grade, 100 kg, 0.3 CdA, 0.005 Crr
    power = engine.calculate_virtual_power(
        speed_ms=5.0,
        grade_pct=0.0,
        total_weight_kg=100.0,
        cda=0.3,
        crr=0.005,
        wind_speed_ms=0.0
    )
    
    # Expected calculation:
    # P_grav = 100 * 9.81 * 5 * 0 = 0
    # P_roll = 100 * 9.81 * 5 * 0.005 = 24.525
    # P_aero = 0.5 * 1.225 * 0.3 * (5^2) * 5 = 22.96875
    # P_total = 47.49375
    
    assert power == pytest.approx(47.49375)

def test_calculate_virtual_power_climbing():
    engine = PhysicsEngine()
    # 5 m/s, 5% grade, 100 kg, 0.3 CdA, 0.005 Crr
    power = engine.calculate_virtual_power(
        speed_ms=5.0,
        grade_pct=5.0,
        total_weight_kg=100.0,
        cda=0.3,
        crr=0.005,
        wind_speed_ms=0.0
    )
    
    # Expected calculation:
    # P_grav = 100 * 9.81 * 5 * 0.05 = 245.25
    # P_roll = 100 * 9.81 * 5 * 0.005 = 24.525
    # P_aero = 22.96875
    # P_total = 245.25 + 24.525 + 22.96875 = 292.74375
    
    assert power == pytest.approx(292.74375)

def test_calculate_virtual_power_headwind():
    engine = PhysicsEngine()
    # 5 m/s, 0% grade, 100 kg, 0.3 CdA, 0.005 Crr, 2 m/s headwind
    # Headwind: wind_direction_deg == segment_bearing_deg
    power = engine.calculate_virtual_power(
        speed_ms=5.0,
        grade_pct=0.0,
        total_weight_kg=100.0,
        cda=0.3,
        crr=0.005,
        wind_speed_ms=2.0,
        wind_direction_deg=90.0,
        segment_bearing_deg=90.0
    )
    
    # Expected calculation:
    # v_eff = 5 + 2 = 7
    # P_aero = 0.5 * 1.225 * 0.3 * (7^2) * 5 = 45.01875
    # P_total = 0 + 24.525 + 45.01875 = 69.54375
    
    assert power == pytest.approx(69.54375)

def test_calculate_virtual_power_tailwind():
    engine = PhysicsEngine()
    # 5 m/s, 0% grade, 100 kg, 0.3 CdA, 0.005 Crr, 2 m/s tailwind
    # Tailwind: abs(wind_direction_deg - segment_bearing_deg) == 180
    power = engine.calculate_virtual_power(
        speed_ms=5.0,
        grade_pct=0.0,
        total_weight_kg=100.0,
        cda=0.3,
        crr=0.005,
        wind_speed_ms=2.0,
        wind_direction_deg=270.0,
        segment_bearing_deg=90.0
    )
    
    # Expected calculation:
    # v_eff = 5 - 2 = 3
    # P_aero = 0.5 * 1.225 * 0.3 * (3^2) * 5 = 8.26875
    # P_total = 0 + 24.525 + 8.26875 = 32.79375
    
    assert power == pytest.approx(32.79375)

def test_calculate_virtual_power_descent_clipping():
    engine = PhysicsEngine()
    # 10 m/s, -10% grade (very steep descent), 100 kg, 0.3 CdA, 0.005 Crr
    power = engine.calculate_virtual_power(
        speed_ms=10.0,
        grade_pct=-10.0,
        total_weight_kg=100.0,
        cda=0.3,
        crr=0.005,
        wind_speed_ms=0.0
    )
    
    # Expected calculation:
    # P_grav = 100 * 9.81 * 10 * -0.1 = -981.0
    # P_roll = 100 * 9.81 * 10 * 0.005 = 4.905
    # P_aero = 0.5 * 1.225 * 0.3 * (10^2) * 10 = 183.75
    # P_total = -981.0 + 4.905 + 183.75 = -792.345
    # Result should be clipped to 0
    
    assert power == 0.0

def test_fatigue_model_trimp():
    model = FatigueModel()
    # duration 1h (3600s), avg_hr 150, max_hr 190, rest_hr 60
    trimp = model.calculate_trimp(3600, 150, 190, 60)
    
    # hrr = (150-60)/(190-60) = 90/130 = 0.6923
    # duration_min = 60
    # trimp = 60 * 0.6923 * 0.64 * exp(1.92 * 0.6923)
    # trimp = 60 * 0.6923 * 0.64 * exp(1.3292)
    # trimp = 26.5846 * 3.778 = 100.44
    
    assert trimp == pytest.approx(100.44, rel=1e-3)

def test_fatigue_model_metrics():
    model = FatigueModel(ctl_days=42, atl_days=7)
    # 5 days of 100 TRIMP
    trimp_series = [100] * 5
    ctl, atl, tsb = model.calculate_metrics(trimp_series)
    
    assert len(ctl) == 5
    assert len(atl) == 5
    assert len(tsb) == 5
    
    # Check if they are increasing
    assert all(ctl[i] < ctl[i+1] for i in range(len(ctl)-1))
    assert all(atl[i] < atl[i+1] for i in range(len(atl)-1))
    
    # ATL should rise faster than CTL
    assert atl[-1] > ctl[-1]
    assert tsb[-1] < 0
