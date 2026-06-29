import json
import math
import os

def transform_to_gps_fixed(px, py, pz, tm, lat_orig, lon_orig):
    # Mapping Local X -> East and Local Z -> North
    world_east = (px * tm['m11']) + (py * tm['m21']) + (pz * tm['m31']) + tm['m41']
    world_north = (px * tm['m13']) + (py * tm['m23']) + (pz * tm['m33']) + tm['m43']
    
    lat_offset = world_north / 111320.0
    lon_offset = world_east / (111320.0 * math.cos(math.radians(lat_orig)))
    
    return [lon_orig + lon_offset, lat_orig + lat_offset]

def process_folder(folder_path, folder_name):
    info_path = os.path.join(folder_path, 'info.json')
    measurements_path = os.path.join(folder_path, 'measurements.json')

    # Check if both files exist in the subfolder
    if not os.path.exists(info_path) or not os.path.exists(measurements_path):
        return

    print(f"Processing: {folder_name}...")

    with open(info_path, 'r') as f:
        info = json.load(f)
    with open(measurements_path, 'r') as f:
        measurements = json.load(f)

    origin_lat = info['gpsLatitude']
    origin_lon = info['gpsLongitude']
    tm = info['transformToWorldMap']

    polygon_coords = []
    point_features = []

    for entry in measurements['measurements']:
        if entry.get('type') == 'area':
            for idx, pt in enumerate(entry['points']):
                lon_lat = transform_to_gps_fixed(pt['x'], pt['y'], pt['z'], tm, origin_lat, origin_lon)
                
                polygon_coords.append(lon_lat)
                
                point_features.append({
                    "type": "Feature",
                    "geometry": { "type": "Point", "coordinates": lon_lat },
                    "properties": {
                        "fid": idx + 1,
                        "folder": folder_name,
                        "title": info.get('title', 'Unknown'),
                        "local_z": pt['y']
                    }
                })
            
            if polygon_coords and polygon_coords[0] != polygon_coords[-1]:
                polygon_coords.append(polygon_coords[0])

    # Save Polygon File
    poly_output = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "geometry": { "type": "Polygon", "coordinates": [polygon_coords] },
            "properties": { "title": info.get('title'), "folder": folder_name }
        }]
    }
    with open(f"{folder_name}_polygon.geojson", "w") as f:
        json.dump(poly_output, f, indent=2)

    # Save Points File
    points_output = { "type": "FeatureCollection", "features": point_features }
    with open(f"{folder_name}_points.geojson", "w") as f:
        json.dump(points_output, f, indent=2)
    
    newData = {
        "type": "Feature",
                    "geometry": { "type": "Point", "coordinates": [origin_lat, origin_lon] },
                    "properties": {
                        "fid": idx + 1,
                        "folder": folder_name,
                        "title": info.get('title', 'Unknown'),
                        "local_z": pt['y']
                    }
    }
    # Save Location File
    points_output = newData
    with open(f"{folder_name}_location.geojson", "w") as f:
        json.dump(points_output, f, indent=2)

# --- Main Execution ---
# This script looks for subfolders in the current directory
current_directory = os.getcwd()

for item in os.listdir(current_directory):
    item_path = os.path.join(current_directory, item)
    if os.path.isdir(item_path):
        process_folder(item_path, item)

print("\nAll folders processed.")