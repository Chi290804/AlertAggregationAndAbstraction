#!/usr/bin/env python3
"""
Test script for denoise_jaccard with full debug output
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from preprocessing import read_input, label
from preprocessing.objects import Alert
import time

# Redirect stdout to file AND console
class Tee:
    def __init__(self, *files):
        self.files = files
    def write(self, data):
        for f in self.files:
            f.write(data)
            f.flush()
    def flush(self):
        for f in self.files:
            f.flush()

# Open output file
output_file = open('debug_output.txt', 'w')
sys.stdout = Tee(sys.stdout, output_file)

print("\n" + "="*80)
print("DENOISE_JACCARD DEBUG TEST")
print("="*80)

# Test with small dataset
files = [['data/ossec/ossec_cup.json', 'data/aminer/aminer_cup.txt']]
deltas = [5]
input_type = None
noise_level = 0.01

print(f"\n[TEST] Loading data with noise_level={noise_level}...")
print(f"[TEST] Files: {files}")
print(f"[TEST] Deltas: {deltas}")

try:
    # Load data with denoising enabled
    groups_dict = read_input.read_input(
        files, 
        deltas, 
        input_type, 
        noise_level, 
        enable_denoising=True
    )
    
    print(f"\n[TEST] SUCCESS! Data loaded successfully")
    print(f"[TEST] Groups dict keys: {groups_dict.keys()}")
    
    for delta, groups_list in groups_dict.items():
        print(f"\n[TEST] Delta={delta}: {len(groups_list)} groups")
        if isinstance(groups_list, list) and len(groups_list) > 0:
            first_group = groups_list[0]
            print(f"[TEST] First group alerts: {len(first_group)}")
    
except Exception as e:
    print(f"\n[TEST] ERROR: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*80)
print("TEST COMPLETE - Output saved to debug_output.txt")
print("="*80)

output_file.close()
