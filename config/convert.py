import yaml
import numpy as np
from PIL import Image

# Load map metadata from YAML
with open("bcr_map.yaml", 'r') as f:
    meta = yaml.safe_load(f)

pgm_path = meta["image"]
resolution = meta["resolution"]
origin = meta["origin"]

# Convert PGM image to numpy array
img = Image.open(pgm_path).convert('L')
arr = np.array(img)
height, width = arr.shape

origin_x, origin_y = origin[0], origin[1]

# Export to .txt in x y z intensity 0 format
with open("bcr_map.txt", "w") as f:
    for i in range(height):
        for j in range(width):
            pixel = arr[i, j]

            # Only include free space and unknown
            if pixel != 0:  # occupied → skip
                continue

            x = origin_x + j * resolution
            y = origin_y + (height - i - 1) * resolution
            z = 0
            intensity = 0
            f.write(f"{x:.3f} {y:.3f} {z} {intensity} 0\n")

