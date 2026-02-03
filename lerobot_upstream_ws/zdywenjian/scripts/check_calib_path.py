import sys
from pathlib import Path
from lerobot.common.constants import HF_LEROBOT_CALIBRATION, ROBOTS, TELEOPERATORS
from lerobot.robots.robot import Robot
from lerobot.teleoperators.teleoperator import Teleoperator

print(f"HF_LEROBOT_CALIBRATION: {HF_LEROBOT_CALIBRATION}")
print(f"ROBOTS: {ROBOTS}")
print(f"TELEOPERATORS: {TELEOPERATORS}")

# Simulate the path construction
robot_name = "so101_follower"
robot_id = "my_awesome_follower_arm"
robot_path = HF_LEROBOT_CALIBRATION / ROBOTS / robot_name / f"{robot_id}.json"
print(f"Expected Robot Path: {robot_path}")
print(f"Exists? {robot_path.exists()}")

teleop_name = "so101_leader"
teleop_id = "my_awesome_leader_arm"
teleop_path = HF_LEROBOT_CALIBRATION / TELEOPERATORS / teleop_name / f"{teleop_id}.json"
print(f"Expected Teleop Path: {teleop_path}")
print(f"Exists? {teleop_path.exists()}")
