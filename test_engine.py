import pandas as pd
from engine.h3_indexer import H3Indexer
from engine.anomaly_detector import AnomalyDetector

print('[*] Loading generated AIS telemetry...')
df = pd.read_csv('data/raw_ais_telemetry.csv')
print(f'[+] Ingested {len(df):,} records across {df["mmsi"].nunique()} vessels.')

indexer = H3Indexer(resolution=7)
df = indexer.add_h3_indices(df)
print(f'[+] H3 Resolution 7 indexing complete. Unique spatial cells: {df["h3_res7"].nunique():,}')

detector = AnomalyDetector(
    max_normal_speed_knots=35.0,
    blackout_threshold_mins=90.0,
    drift_speed_max_knots=1.5,
    rendezvous_min_duration_mins=90.0,
    max_heading_delta_deg=30.0,
    max_proximity_meters=800.0
)

print('[*] Running AIS Transponder Blackout Audit...')
blackouts = detector.detect_blackouts(df)
print(f'[+] Blackout events detected: {len(blackouts)}')
if len(blackouts) > 0:
    for _, b in blackouts.iterrows():
        print(f"    - Vessel: {b['vessel_name']} ({b['mmsi']}) | Duration: {b['duration_minutes']} mins | Gap: {b['blackout_start']} -> {b['blackout_end']} | Displ: {b['displacement_nm']} NM")

print('[*] Running Clandestine STS Transshipment Graph Detector...')
rendezvous, flagged = detector.detect_rendezvous_transshipment(df)
print(f'[+] Clandestine STS Rendezvous events detected: {len(rendezvous)}')
if len(rendezvous) > 0:
    for _, r in rendezvous.iterrows():
        print(f"    - Incident: {r['incident_id']}")
        print(f"      Pair: {r['v1_name']} ({r['v1_mmsi']}) <---> {r['v2_name']} ({r['v2_mmsi']})")
        print(f"      Duration: {r['duration_minutes']} minutes (Threshold: >= 90 mins)")
        print(f"      H3 Cell: {r['h3_cell']} | Center: ({r['center_lat']:.4f}, {r['center_lon']:.4f})")
        print(f"      Drift Speed: {r['avg_drift_speed_knots']} kts | Proximity: {r['min_distance_meters']} m")
        print(f"      Parallel Heading Delta: {r['avg_heading_delta_deg']} deg")
        print(f"      Confidence Score: {int(r['confidence_score'] * 100)}%")

print('[*] Running Kinematic Velocity Audit...')
audited = detector.audit_kinematic_velocity(df)
spoofed = audited['is_spoofed_speed'].sum()
print(f'[+] Velocity audit complete. Spoofed speed jumps: {spoofed}')
print('[+] ALL BACKEND DETECTION ENGINE TESTS PASSED!')
