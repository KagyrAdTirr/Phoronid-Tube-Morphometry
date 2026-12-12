# =========================================================
# 3D CURVATURE AND TORTUOSITY CALCULATOR
# Description: Reads skeleton images and scale data, finds the 
# longest continuous path, fits a B-spline, and calculates 3D 
# curvature and tortuosity for paired orthogonal views.
# =========================================================

import os
import glob
import numpy as np
import pandas as pd
import networkx as nx
from skimage import io
from scipy.interpolate import splprep, splev
from scipy.integrate import trapezoid 
import csv
import re
import warnings

warnings.filterwarnings('ignore')

# --- SETTINGS ---
# Define the directory where skeletons and scale_log.csv are stored
SKELETONS_DIR = r"C:\Path\To\Skeletons" 
SCALE_CSV = os.path.join(SKELETONS_DIR, "scale_log.csv")
OUTPUT_CSV = os.path.join(SKELETONS_DIR, "curvature_results_3D.csv")

# --- READ SCALE DATA ---
print("Reading scale file...")
scale_dict = {}
with open(SCALE_CSV, 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    next(reader, None) # Skip header
    for row in reader:
        if len(row) >= 2 and row[0].strip() != "":
            filename = row[0].strip().replace(".tif", "").replace(".tiff", "")
            if filename not in scale_dict: 
                try:
                    scale_dict[filename] = float(row[1]) 
                except ValueError:
                    pass 

print(f"Loaded scales for {len(scale_dict)} files.\n")

# --- HELPER FUNCTIONS ---
def build_graph_from_skeleton(image):
    """Builds a graph from white pixels of the skeleton image."""
    y_coords, x_coords = np.where(image > 0)
    pixels = list(zip(y_coords, x_coords))
    G = nx.Graph()
    G.add_nodes_from(pixels)
    
    for y, x in pixels:
        for dy in [-1, 0, 1]:
            for dx in [-1, 0, 1]:
                if dy == 0 and dx == 0: continue
                neighbor = (y + dy, x + dx)
                if neighbor in G:
                    weight = np.sqrt(dy**2 + dx**2)
                    G.add_edge((y, x), neighbor, weight=weight)
    return G

def extract_longest_path(G):
    """Finds the longest path in the graph to ignore small spurs."""
    if len(G.nodes) == 0: return []
    
    largest_cc = max(nx.connected_components(G), key=len)
    G_main = G.subgraph(largest_cc)
    
    endpoints = [node for node in G_main.nodes if G_main.degree(node) == 1]
    if not endpoints:
        endpoints = list(G_main.nodes)[:2] 
        if len(endpoints) < 2: return list(G_main.nodes)
        
    longest_path = []
    max_length = 0
    
    for i in range(len(endpoints)):
        for j in range(i + 1, len(endpoints)):
            try:
                path = nx.shortest_path(G_main, source=endpoints[i], target=endpoints[j], weight='weight')
                length = nx.shortest_path_length(G_main, source=endpoints[i], target=endpoints[j], weight='weight')
                if length > max_length:
                    max_length = length
                    longest_path = path
            except nx.NetworkXNoPath:
                continue
    return longest_path

def get_smooth_curve(filepath, pixel_mm):
    """Reads skeleton, extracts path, and returns smoothed coordinates and length."""
    img = io.imread(filepath)
    if len(img.shape) == 3: img = img[:,:,0] 
    
    G = build_graph_from_skeleton(img)
    path = extract_longest_path(G)
    
    if not path or len(path) < 10: return None, None, None
    
    y_coords = np.array([p[0] for p in path]) * pixel_mm
    x_coords = np.array([p[1] for p in path]) * pixel_mm
    
    # B-spline smoothing (s=1.0 removes pixel noise)
    tck, u = splprep([x_coords, y_coords], s=1.0, k=3) 
    
    u_new = np.linspace(0, 1, 1000)
    x_smooth, y_smooth = splev(u_new, tck)
    length = np.sum(np.sqrt(np.diff(x_smooth)**2 + np.diff(y_smooth)**2))
    
    return x_smooth, y_smooth, length

def calculate_curvature_1d(x, y):
    """Calculates 2D curvature using the discrete Menger formula."""
    curvatures = [0.0] 
    for i in range(1, len(x) - 1):
        p1, p2, p3 = np.array([x[i-1], y[i-1]]), np.array([x[i], y[i]]), np.array([x[i+1], y[i+1]])
        a, b, c = np.linalg.norm(p2-p1), np.linalg.norm(p3-p2), np.linalg.norm(p3-p1)
        s = (a + b + c) / 2.0
        area_sq = s * (s - a) * (s - b) * (s - c)
        if area_sq > 0:
            R = (a * b * c) / (4.0 * np.sqrt(area_sq))
            curvatures.append(1.0 / R) 
        else:
            curvatures.append(0.0)
    curvatures.append(0.0) 
    return np.array(curvatures)

# --- MAIN LOOP (PAIRED PROCESSING) ---
results = []
skeleton_files = glob.glob(os.path.join(SKELETONS_DIR, "skeleton_*.tif*"))

# Group files by base name (e.g., 'silt_1' from 'silt_1_1' and 'silt_1_2')
groups = {}
for filepath in skeleton_files:
    filename = os.path.basename(filepath)
    original_name = filename.replace("skeleton_", "").replace(".tif", "").replace(".tiff", "")
    
    match = re.match(r"(.*)_([12])$", original_name)
    if match:
        base_name = match.group(1) 
        view_num = match.group(2)  
        if base_name not in groups:
            groups[base_name] = {}
        groups[base_name][view_num] = (filepath, original_name)

print(f"Found {len(groups)} unique tubes. Starting 3D analysis...\n")

for base_name, views in groups.items():
    if "1" not in views or "2" not in views:
        print(f"[SKIP] Missing one view for {base_name}.")
        continue
        
    file1, orig1 = views["1"]
    file2, orig2 = views["2"]
    
    pixel_mm = scale_dict.get(orig1, scale_dict.get(orig2, None))
    if pixel_mm is None:
        print(f"[SKIP] No scale found for {base_name}")
        continue

    x1, y1, length1 = get_smooth_curve(file1, pixel_mm)
    x2, y2, length2 = get_smooth_curve(file2, pixel_mm)
    
    if x1 is None or x2 is None:
        print(f"[ERROR] Failed to extract skeleton for {base_name}")
        continue

    k1 = calculate_curvature_1d(x1, y1)
    k2 = calculate_curvature_1d(x2, y2)
    
    # 3D curvature calculation (vector addition)
    k3d = np.sqrt(k1**2 + k2**2)
    
    mean_length_2d = (length1 + length2) / 2.0
    
    # Tortuosity calculation (Arc length / Chord length)
    chord1 = np.sqrt((x1[-1] - x1[0])**2 + (y1[-1] - y1[0])**2)
    chord2 = np.sqrt((x2[-1] - x2[0])**2 + (y2[-1] - y2[0])**2)
    mean_chord = (chord1 + chord2) / 2.0
    tortuosity = mean_length_2d / mean_chord if mean_chord > 0 else 1.0
    
    mean_curvature = np.mean(k3d)
    integral_curvature = trapezoid(k3d, dx=mean_length_2d/1000)
    
    results.append({
        "Filename": base_name,
        "Length_View1_mm": length1,
        "Length_View2_mm": length2,
        "Mean_Curvature_3D": mean_curvature,
        "Integral_Curvature_3D": integral_curvature,
        "Tortuosity": tortuosity
    })
    
    print(f"Success: {base_name:12} | Length: {mean_length_2d:.1f} mm | Mean Curvature: {mean_curvature:.3f} | Tortuosity: {tortuosity:.2f}")

if results:
    df = pd.DataFrame(results)
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nDONE! Results saved to: {OUTPUT_CSV}")