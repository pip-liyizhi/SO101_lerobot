import sys
import os
from pathlib import Path

# Add project root to sys.path
project_root = Path(__file__).resolve().parents[3]
sys.path.append(str(project_root))
sys.path.append(str(project_root / "pi05/zdywenjian/scripts"))

# Patch transformers
import patch_openpi_transformers

# Patch SOFollower to duplicate front camera to top
from lerobot.robots.so_follower.so_follower import SOFollower

orig_get_obs = SOFollower.get_observation

def patched_get_obs(self):
    obs = orig_get_obs(self)
    # Duplicate front camera (video6) to top camera (video8 slot)
    # Policy expects 'observation.images.top'
    # Robot provides 'front', 'side' (based on config)
    # We add 'top' as a copy of 'front'
    if "front" in obs and "top" not in obs:
        obs["top"] = obs["front"]
    return obs

SOFollower.get_observation = patched_get_obs

# Run lerobot record
from lerobot.scripts.lerobot_record import main

if __name__ == "__main__":
    main()
