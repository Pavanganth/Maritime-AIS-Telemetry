import os
import random
import math
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# Set seeds for deterministic anomaly verification
np.random.seed(42)
random.seed(42)

def generate_synthetic_ais():
    print('[*] Initializing Synthetic AIS Telemetry Generator...')
    
    start_time = datetime(2026, 9, 9, 0, 0, 0)
    total_hours = 24
    ping_interval_minutes = 10
    num_pings = int((total_hours * 60) / ping_interval_minutes) # 144 pings per vessel
    time_points = [start_time + timedelta(minutes=i * ping_interval_minutes) for i in range(num_pings)]
    
    data = []
    
    # -------------------------------------------------------------
    # 1. Generate 200 Normal Commercial Vessels
    # Corridors in Gulf of Oman / Persian Gulf (Lat 23.5 to 26.5, Lon 56.0 to 60.0)
    # -------------------------------------------------------------
    vessel_types = ['Crude Oil Tanker', 'Container Ship', 'Bulk Carrier', 'Chemical Tanker', 'LPG Tanker', 'General Cargo']
    vessel_names = [
        'AL-MARJAN', 'PACIFIC TRADER', 'NORDIC STAR', 'MAERSK DRIFT', 'EVER GLORY', 
        'HAPAG HOPE', 'CMA CGM TITAN', 'MSC VENICE', 'BAHRI LEADER', 'PETRO MERIDIAN'
    ]
    
    print(f'[*] Generating 200 normal vessels across shipping corridors ({num_pings} pings each)...')
    
    for v_idx in range(200):
        mmsi = 200000000 + v_idx + 1
        name = f"{random.choice(vessel_names)}-{v_idx + 1:03d}"
        v_type = random.choice(vessel_types)
        
        # Base trajectory parameters
        # Most vessels transit NW to SE or SE to NW along shipping lanes
        direction = 1 if random.random() > 0.5 else -1
        base_lat = random.uniform(23.8, 25.8)
        base_lon = random.uniform(56.2, 59.2)
        base_speed = random.uniform(11.0, 17.5) # knots
        base_cog = (135.0 if direction == 1 else 315.0) + random.uniform(-10.0, 10.0)
        
        lat = base_lat
        lon = base_lon
        
        for t in time_points:
            # Add small realistic noise
            speed_noise = random.uniform(-0.4, 0.4)
            cog_noise = random.uniform(-1.5, 1.5)
            sog = max(5.0, round(base_speed + speed_noise, 1))
            cog = round((base_cog + cog_noise) % 360.0, 1)
            heading = int(round(cog + random.uniform(-1.0, 1.0)) % 360)
            
            data.append({
                'mmsi': mmsi,
                'vessel_name': name,
                'vessel_type': v_type,
                'timestamp': t.strftime('%Y-%m-%d %H:%M:%S'),
                'lat': round(lat, 6),
                'lon': round(lon, 6),
                'sog': sog,
                'cog': cog,
                'heading': heading,
                'is_anomaly': False
            })
            
            # Advance coordinates: 1 knot = 1.852 km/h
            dist_km = (sog * 1.852) * (ping_interval_minutes / 60.0)
            dlat = (dist_km * math.cos(math.radians(cog))) / 111.0
            dlon = (dist_km * math.sin(math.radians(cog))) / (111.0 * math.cos(math.radians(lat)))
            lat += dlat
            lon += dlon

    # -------------------------------------------------------------
    # 2. Injected Transshipment Anomaly (Dark Fleet Rendezvous)
    # Vessel A: MMSI 999111001 ('NEBULA VOYAGER') - Dark Tanker
    # Vessel B: MMSI 999111002 ('OCEAN GLORY')    - Partner Tanker
    # Blackout for Vessel A: 12:30 to 15:00 (150 mins transponder gap)
    # Clandestine Meeting: 15:00 to 17:00 (120 mins drift < 1.5 kts, parallel headings)
    # Location: Gulf of Oman offshore sector (approx 24.8520 N, 58.1450 E)
    # -------------------------------------------------------------
    print('[*] Injecting Dark Fleet transshipment anomaly (blackout + 2-hour clandestine rendezvous)...')
    
    dark_mmsi = 999111001
    dark_name = 'NEBULA VOYAGER'
    partner_mmsi = 999111002
    partner_name = 'OCEAN GLORY'
    
    rendezvous_lat = 24.852100
    rendezvous_lon = 58.145200
    
    # Generate Dark Tanker track
    # 00:00 - 12:30: Cruising towards rendezvous sector
    dark_lat = 24.200000
    dark_lon = 57.400000
    dark_speed = 13.5
    dark_cog = 45.0
    
    for t in time_points:
        hour = t.hour + t.minute / 60.0
        
        # Blackout period: 12:30 to 14:50 (turn off AIS pings!)
        if 12.5 <= hour < 15.0:
            # TRANSMISSION SILENCE (Transponder off)
            continue
            
        elif 15.0 <= hour <= 17.0:
            # RENDEZVOUS PHASE (15:00 - 17:00, 120 minutes)
            # Drifting together at low speed < 1.5 knots, parallel headings
            drift_sog = round(random.uniform(0.6, 1.1), 1)
            drift_heading = 142 # Aligned heading
            drift_cog = 145.0
            
            # Position jitter within 100 meters
            p_lat = rendezvous_lat + random.uniform(-0.0004, 0.0004)
            p_lon = rendezvous_lon + random.uniform(-0.0004, 0.0004)
            
            data.append({
                'mmsi': dark_mmsi,
                'vessel_name': dark_name,
                'vessel_type': 'Crude Oil Tanker',
                'timestamp': t.strftime('%Y-%m-%d %H:%M:%S'),
                'lat': round(p_lat, 6),
                'lon': round(p_lon, 6),
                'sog': drift_sog,
                'cog': drift_cog,
                'heading': drift_heading,
                'is_anomaly': True
            })
            
        elif hour > 17.0:
            # POST-RENDEZVOUS: Breaking away eastward
            elapsed_after = (hour - 17.0)
            away_lat = rendezvous_lat + (elapsed_after * 0.12)
            away_lon = rendezvous_lon + (elapsed_after * 0.18)
            data.append({
                'mmsi': dark_mmsi,
                'vessel_name': dark_name,
                'vessel_type': 'Crude Oil Tanker',
                'timestamp': t.strftime('%Y-%m-%d %H:%M:%S'),
                'lat': round(away_lat, 6),
                'lon': round(away_lon, 6),
                'sog': 14.2,
                'cog': 56.0,
                'heading': 56,
                'is_anomaly': False
            })
        else:
            # PRE-BLACKOUT (00:00 to 12:20)
            cur_lat = dark_lat + (hour / 12.5) * (rendezvous_lat - 0.2 - dark_lat)
            cur_lon = dark_lon + (hour / 12.5) * (rendezvous_lon - 0.2 - dark_lon)
            data.append({
                'mmsi': dark_mmsi,
                'vessel_name': dark_name,
                'vessel_type': 'Crude Oil Tanker',
                'timestamp': t.strftime('%Y-%m-%d %H:%M:%S'),
                'lat': round(cur_lat, 6),
                'lon': round(cur_lon, 6),
                'sog': dark_speed,
                'cog': dark_cog,
                'heading': int(dark_cog),
                'is_anomaly': False
            })

    # Generate Partner Tanker track
    partner_start_lat = 25.600000
    partner_start_lon = 58.800000
    
    for t in time_points:
        hour = t.hour + t.minute / 60.0
        
        if 15.0 <= hour <= 17.0:
            # RENDEZVOUS PHASE (15:00 - 17:00)
            # Parallel heading with Dark Tanker (145 vs 142)
            drift_sog = round(random.uniform(0.7, 1.2), 1)
            drift_heading = 145 # Parallel heading!
            drift_cog = 148.0
            
            # Position alongside Partner: ~120 meters separation
            p_lat = rendezvous_lat + 0.0008 + random.uniform(-0.0002, 0.0002)
            p_lon = rendezvous_lon + 0.0008 + random.uniform(-0.0002, 0.0002)
            
            data.append({
                'mmsi': partner_mmsi,
                'vessel_name': partner_name,
                'vessel_type': 'Crude Oil Tanker',
                'timestamp': t.strftime('%Y-%m-%d %H:%M:%S'),
                'lat': round(p_lat, 6),
                'lon': round(p_lon, 6),
                'sog': drift_sog,
                'cog': drift_cog,
                'heading': drift_heading,
                'is_anomaly': True
            })
            
        elif hour > 17.0:
            # Departing southward
            elapsed_after = (hour - 17.0)
            away_lat = rendezvous_lat - (elapsed_after * 0.14)
            away_lon = rendezvous_lon + (elapsed_after * 0.05)
            data.append({
                'mmsi': partner_mmsi,
                'vessel_name': partner_name,
                'vessel_type': 'Crude Oil Tanker',
                'timestamp': t.strftime('%Y-%m-%d %H:%M:%S'),
                'lat': round(away_lat, 6),
                'lon': round(away_lon, 6),
                'sog': 13.8,
                'cog': 160.0,
                'heading': 160,
                'is_anomaly': False
            })
        else:
            # Approaching rendezvous spot from North
            cur_lat = partner_start_lat + (hour / 15.0) * (rendezvous_lat - partner_start_lat)
            cur_lon = partner_start_lon + (hour / 15.0) * (rendezvous_lon - partner_start_lon)
            data.append({
                'mmsi': partner_mmsi,
                'vessel_name': partner_name,
                'vessel_type': 'Crude Oil Tanker',
                'timestamp': t.strftime('%Y-%m-%d %H:%M:%S'),
                'lat': round(cur_lat, 6),
                'lon': round(cur_lon, 6),
                'sog': 12.4,
                'cog': 215.0,
                'heading': 215,
                'is_anomaly': False
            })

    df = pd.DataFrame(data)
    os.makedirs('data', exist_ok=True)
    out_path = os.path.join('data', 'raw_ais_telemetry.csv')
    df.to_csv(out_path, index=False)
    print(f'[+] Telemetry generation complete: {len(df):,} records saved to {out_path}')
    print(f'    - Total vessels: {df["mmsi"].nunique()}')
    print(f'    - Anomaly pings: {df["is_anomaly"].sum()}')
    return df

if __name__ == '__main__':
    generate_synthetic_ais()
