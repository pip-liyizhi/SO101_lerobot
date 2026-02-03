#!/usr/bin/env python

# Copyright 2025 The HuggingFace Inc. team. All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import logging
import math
import os
import time
from dataclasses import dataclass, field
from typing import Any, Protocol, TypeVar, runtime_checkable

import numpy as np
import torch
import torchvision.transforms.functional as F  # noqa: N812

from lerobot.configs.types import PipelineFeatureType, PolicyFeature
from lerobot.teleoperators.teleoperator import Teleoperator
from lerobot.teleoperators.utils import TeleopEvents

from .core import EnvTransition, PolicyAction, TransitionKey
from .pipeline import (
    ComplementaryDataProcessorStep,
    InfoProcessorStep,
    ObservationProcessorStep,
    ProcessorStep,
    ProcessorStepRegistry,
    TruncatedProcessorStep,
)

GRIPPER_KEY = "gripper"
DISCRETE_PENALTY_KEY = "discrete_penalty"
TELEOP_ACTION_KEY = "teleop_action"
# [ZELANDO_MOD] 遥操作时直接下发「主臂→从臂映射后的关节」，绕过 IK，保证关节一一对应
TELEOP_TARGET_JOINTS_KEY = "teleop_target_joints"


@runtime_checkable
class HasTeleopEvents(Protocol):
    """
    Minimal protocol for objects that provide teleoperation events.

    This protocol defines the `get_teleop_events()` method, allowing processor
    steps to interact with teleoperators that support event-based controls
    (like episode termination or success flagging) without needing to know the
    teleoperator's specific class.
    """

    def get_teleop_events(self) -> dict[str, Any]:
        """
        Get extra control events from the teleoperator.

        Returns:
            A dictionary containing control events such as:
            - `is_intervention`: bool - Whether the human is currently intervening.
            - `terminate_episode`: bool - Whether to terminate the current episode.
            - `success`: bool - Whether the episode was successful.
            - `rerecord_episode`: bool - Whether to rerecord the episode.
        """
        ...


# Type variable constrained to Teleoperator subclasses that also implement events
TeleopWithEvents = TypeVar("TeleopWithEvents", bound=Teleoperator)


def _check_teleop_with_events(teleop: Teleoperator) -> None:
    """
    Runtime check that a teleoperator implements the `HasTeleopEvents` protocol.

    Args:
        teleop: The teleoperator instance to check.

    Raises:
        TypeError: If the teleoperator does not have a `get_teleop_events` method.
    """
    if not isinstance(teleop, HasTeleopEvents):
        raise TypeError(
            f"Teleoperator {type(teleop).__name__} must implement get_teleop_events() method. "
            f"Compatible teleoperators: GamepadTeleop, KeyboardEndEffectorTeleop"
        )


@ProcessorStepRegistry.register("add_teleop_action_as_complementary_data")
@dataclass
class AddTeleopActionAsComplimentaryDataStep(ComplementaryDataProcessorStep):
    """
    Adds the raw action from a teleoperator to the transition's complementary data.

    When kinematics/motor_names/end_effector_step_sizes are provided and the leader
    returns joint positions: 主臂关节 → 线性映射为从臂关节 q_mapped → 从臂 FK(q_mapped) 得 T_curr；
    增量 T_curr - T_prev 作为 delta_x/y/z 给算法；遥操作时直接下发 q_mapped 给从臂（绕过 IK）。

    Attributes:
        teleop_device: The teleoperator instance to get the action from.
        kinematics: Optional RobotKinematics (follower URDF) for FK of mapped joints.
        motor_names: Optional list of motor names (order = bus.motors, include gripper).
        end_effector_step_sizes: Optional dict with "x","y","z" for scaling deltas to policy units.
        leader_to_follower_scale: Optional [s0..s5] per-joint scale; q_follower_i = scale_i * q_leader_i + offset_i.
        leader_to_follower_offset: Optional [o0..o5] per-joint offset. Default 1 and 0.
    """

    teleop_device: Teleoperator
    kinematics: Any = None
    motor_names: list[str] | None = None
    end_effector_step_sizes: dict[str, float] | None = None
    leader_to_follower_scale: list[float] | None = None  # [ZELANDO_MOD] 主→从关节线性映射
    leader_to_follower_offset: list[float] | None = None
    gripper_open_range: list[float] | None = None  # [min, max] 角度区间，此区间内判定为“开”，下发开区间中值
    gripper_close_range: list[float] | None = None  # [min, max] 角度区间，此区间内判定为“关”，下发关区间中值
    _last_leader_joints: dict[str, float] | None = field(default=None, init=False, repr=False)
    _T_prev_teleop: np.ndarray | None = field(default=None, init=False, repr=False)  # 上一帧的 teleop FK 位姿，用于与当前帧 FK 算增量
    _prev_intervention_for_relax: bool = field(default=False, init=False, repr=False)  # 用于在「合并后的干预状态」下统一 relax/unrelax（含 L 键进入）

    def _gripper_angle_to_discrete_and_mid(
        self, leader_g: float
    ) -> tuple[float, float]:
        """根据主臂夹爪角度返回 (算法用 0/1, 下发从臂的目标角度中值)。主臂开→从臂开、主臂关→从臂关；若物理方向相反则交换下发的开/关中值。"""
        open_r = self.gripper_open_range
        close_r = self.gripper_close_range
        if not open_r or not close_r or len(open_r) < 2 or len(close_r) < 2:
            return (1.0 + (leader_g - 50.0) / 100.0), float(leader_g)
        open_mid = (open_r[0] + open_r[1]) / 2.0
        close_mid = (close_r[0] + close_r[1]) / 2.0
        threshold = (open_r[1] + close_r[0]) / 2.0
        if leader_g <= threshold:
            # 主臂在“开”区间 → 算法记 0(开)，从臂也开：主从方向相反时下发 close_mid 才让从臂开
            return 0.0, close_mid
        # 主臂在“关”区间 → 算法记 1(关)，从臂也关：主从方向相反时下发 open_mid 才让从臂关
        return 1.0, open_mid

    def complementary_data(self, complementary_data: dict) -> dict:
        """
        Retrieves the teleoperator's action and adds it to the complementary data.
        Uses incremental DeltaT mapping when kinematics is set; otherwise falls back
        to joint-delta heuristic for SO101Leader.
        """
        new_complementary_data = dict(complementary_data)
        info = self.transition.get(TransitionKey.INFO, {})
        is_intervention = info.get(TeleopEvents.IS_INTERVENTION, False)
        sync_in_progress = info.get(SYNC_IN_PROGRESS_KEY, False)
        # [ZELANDO_MOD] 自由探索阶段主臂始终松软；进入遥操作时（含同步完成后）主臂 relax 由 SyncLeaderToFollowerStep 处理
        if not is_intervention:
            self._prev_intervention_for_relax = False
            if hasattr(self.teleop_device, "relax"):
                try:
                    self.teleop_device.relax()
                except Exception as e:
                    logging.getLogger(__name__).debug("add_teleop relax (free explore): %s", e)
        else:
            self._prev_intervention_for_relax = True

        try:
            leader_joints_raw = self.teleop_device.get_action()
        except (ConnectionError, OSError) as e:
            logging.getLogger(__name__).warning("[ZELANDO_MOD] Leader get_action failed: %s, using last.", e)
            leader_joints_raw = self._last_leader_joints
        if leader_joints_raw is None:
            leader_joints_raw = {}

        if (
            self.kinematics is not None
            and self.motor_names is not None
            and self.end_effector_step_sizes is not None
            and isinstance(leader_joints_raw, dict)
            and all(k.endswith(".pos") for k in leader_joints_raw.keys())
        ):
            # Build q_leader in same order as kinematics joint_names (exclude gripper)
            ik_joint_names = [n for n in self.motor_names if n != "gripper"]
            q_leader = np.array(
                [float(leader_joints_raw.get(f"{n}.pos", 0.0)) for n in ik_joint_names],
                dtype=float,
            )
            if len(q_leader) != len(ik_joint_names):
                q_leader = np.zeros(len(ik_joint_names), dtype=float)
                for i, n in enumerate(ik_joint_names):
                    q_leader[i] = float(leader_joints_raw.get(f"{n}.pos", 0.0))

            # [ZELANDO_MOD] 主臂关节 → 从臂关节线性映射：q_mapped_i = scale_i * q_leader_i + offset_i
            n_arm = len(ik_joint_names)
            scale = self.leader_to_follower_scale if self.leader_to_follower_scale is not None and len(self.leader_to_follower_scale) >= n_arm else None
            offset = self.leader_to_follower_offset if self.leader_to_follower_offset is not None and len(self.leader_to_follower_offset) >= n_arm else None
            if scale is not None and offset is not None:
                q_mapped = np.array([scale[i] * q_leader[i] + offset[i] for i in range(n_arm)], dtype=float)
            else:
                q_mapped = q_leader.copy()

            # Follower joints from observation (current env state)
            obs = self.transition.get(TransitionKey.OBSERVATION) or {}
            q_follower = np.array([float(obs.get(f"{n}.pos", 0.0)) for n in ik_joint_names], dtype=float)

            try:
                step_x = float(self.end_effector_step_sizes.get("x", 0.02))
                step_y = float(self.end_effector_step_sizes.get("y", 0.02))
                step_z = float(self.end_effector_step_sizes.get("z", 0.02))
            except Exception:
                step_x = step_y = step_z = 0.02

            if is_intervention:
                # [ZELANDO_MOD] 同步阶段：从臂保持当前位置，主臂正在 2 秒内跟到从臂
                if sync_in_progress:
                    gripper_key = "gripper.pos"
                    teleop_target_joints = {k: float(v) for k, v in obs.items() if isinstance(k, str) and k.endswith(".pos")}
                    if gripper_key not in teleop_target_joints and gripper_key in obs:
                        teleop_target_joints[gripper_key] = float(obs[gripper_key])
                    new_complementary_data[TELEOP_TARGET_JOINTS_KEY] = teleop_target_joints
                    leader_action = {"delta_x": 0.0, "delta_y": 0.0, "delta_z": 0.0, GRIPPER_KEY: float(obs.get("gripper.pos", 0.0))}
                    new_complementary_data[TELEOP_ACTION_KEY] = leader_action
                    if isinstance(leader_joints_raw, dict):
                        self._last_leader_joints = dict(leader_joints_raw)
                    return new_complementary_data
                # 首帧干预：不下发主臂映射关节，避免从臂“猛地回收”（主从初始位姿可能不一致）
                first_intervention_step = self._T_prev_teleop is None
                # 从臂 FK(q_mapped) 得当前帧末端位姿，再算增量给算法
                T_curr = self.kinematics.forward_kinematics(q_mapped)
                if self._T_prev_teleop is None:
                    T_prev = self.kinematics.forward_kinematics(q_follower)
                else:
                    T_prev = self._T_prev_teleop
                delta_pos = T_curr[:3, 3] - T_prev[:3, 3]
                delta_x = delta_pos[0] / step_x
                delta_y = delta_pos[1] / step_y
                delta_z = delta_pos[2] / step_z
                self._T_prev_teleop = T_curr.copy()

                gripper_key = "gripper.pos"
                leader_g = float(leader_joints_raw.get(gripper_key, 0.0))
                gripper_val, gripper_target_pos = self._gripper_angle_to_discrete_and_mid(leader_g)
                leader_action = {"delta_x": float(delta_x), "delta_y": float(delta_y), "delta_z": float(delta_z), GRIPPER_KEY: float(gripper_val)}

                # [ZELANDO_MOD] 遥操作时直接下发映射后的关节给从臂；夹爪按开/合区间判定并下发区间中值
                if first_intervention_step:
                    _q_send = q_follower
                    _g_send = float(obs.get(gripper_key, gripper_target_pos))
                else:
                    _q_send = q_mapped
                    _g_send = gripper_target_pos
                teleop_target_joints = {f"{n}.pos": float(_q_send[i]) for i, n in enumerate(ik_joint_names)}
                teleop_target_joints[gripper_key] = float(_g_send)
                new_complementary_data[TELEOP_TARGET_JOINTS_KEY] = teleop_target_joints
            else:
                self._T_prev_teleop = None
                leader_action = {"delta_x": 0.0, "delta_y": 0.0, "delta_z": 0.0, GRIPPER_KEY: 0.0}
            if not is_intervention:
                new_complementary_data.pop(TELEOP_TARGET_JOINTS_KEY, None)

            if isinstance(leader_joints_raw, dict):
                self._last_leader_joints = dict(leader_joints_raw)
            new_complementary_data[TELEOP_ACTION_KEY] = leader_action
            return new_complementary_data

        # Fallback: SO101Leader joint-delta heuristic (no FK)
        if isinstance(leader_joints_raw, dict) and all(k.endswith(".pos") for k in leader_joints_raw.keys()):
            if self._last_leader_joints is not None:
                joint_deltas = []
                motor_names = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]
                for motor_name in motor_names:
                    key = f"{motor_name}.pos"
                    if key in leader_joints_raw and key in self._last_leader_joints:
                        joint_deltas.append(leader_joints_raw[key] - self._last_leader_joints[key])
                    else:
                        joint_deltas.append(0.0)
                scale_factor = 0.001
                delta_x = joint_deltas[0] * scale_factor * 0.5 + joint_deltas[3] * scale_factor * 0.3
                delta_y = joint_deltas[1] * scale_factor * 0.8 + joint_deltas[4] * scale_factor * 0.2
                delta_z = joint_deltas[2] * scale_factor * 0.8
                # [ZELANDO_MOD] 夹爪：1+(L-F)/100 使从臂夹爪跟踪主臂
                gripper_key = "gripper.pos"
                leader_g = float(leader_joints_raw.get(gripper_key, 0.0))
                gripper_val, gripper_target_pos = self._gripper_angle_to_discrete_and_mid(leader_g)
                leader_action = {"delta_x": delta_x, "delta_y": delta_y, "delta_z": delta_z, GRIPPER_KEY: float(gripper_val)}
            else:
                leader_action = {"delta_x": 0.0, "delta_y": 0.0, "delta_z": 0.0, GRIPPER_KEY: 0.0}
            if isinstance(leader_joints_raw, dict):
                self._last_leader_joints = dict(leader_joints_raw)
        else:
            leader_action = leader_joints_raw

        new_complementary_data[TELEOP_ACTION_KEY] = leader_action
        return new_complementary_data

    def reset(self) -> None:
        """[ZELANDO_MOD] 回合重置时清空上一帧 teleop FK；下一回合为自由探索，主臂保持松软（relax）。"""
        if self._prev_intervention_for_relax and hasattr(self.teleop_device, "relax"):
            try:
                self.teleop_device.relax()
            except Exception as e:
                logging.getLogger(__name__).debug("add_teleop relax on reset: %s", e)
            self._prev_intervention_for_relax = False
        self._T_prev_teleop = None

    def transform_features(
        self, features: dict[PipelineFeatureType, dict[str, PolicyFeature]]
    ) -> dict[PipelineFeatureType, dict[str, PolicyFeature]]:
        return features


@ProcessorStepRegistry.register("sync_leader_to_follower")
@dataclass
class SyncLeaderToFollowerStep(ProcessorStep):
    """
    [ZELANDO_MOD] 自由探索：不驱动主臂（主臂保持松软）。
    按 L 请求遥操作时：从臂立即保持当前位置；主臂 unrelax，在 sync_duration_sec 秒内匀速移动到从臂当前关节角，然后 relax，
    之后操作者扳动主臂即可遥操作从臂。sync_in_progress 期间从臂由 AddTeleopAction 用 obs 保持。
    """

    teleop_device: Teleoperator
    sync_duration_sec: float = 2.0  # 主臂从当前位姿匀速跟到从臂位姿的时长（秒）
    _last_commanded_leader: dict[str, float] | None = field(default=None, init=False, repr=False)
    _sync_phase_done: bool = field(default=False, init=False, repr=False)
    _sync_start_time: float | None = field(default=None, init=False, repr=False)
    _sync_target_follower: dict[str, float] | None = field(default=None, init=False, repr=False)

    def __call__(self, transition: EnvTransition) -> EnvTransition:
        info = transition.get(TransitionKey.INFO, {})
        info = dict(info) if info else {}
        is_intervention = info.get(TeleopEvents.IS_INTERVENTION, False)
        intervention_requested = info.get(INTERVENTION_REQUESTED_KEY, False)
        obs = transition.get(TransitionKey.OBSERVATION)

        if not hasattr(self.teleop_device, "set_target_positions"):
            if obs and isinstance(obs, dict) and not is_intervention and not intervention_requested:
                self._last_commanded_leader = {k: float(v) for k, v in obs.items() if isinstance(k, str) and k.endswith(".pos")}
            transition[TransitionKey.INFO] = info
            return transition

        # 已处于遥操作且同步已完成：不驱动主臂
        if is_intervention and self._sync_phase_done:
            info[SYNC_IN_PROGRESS_KEY] = False
            transition[TransitionKey.INFO] = info
            return transition

        # L 键请求遥操作：同步阶段——从臂保持(IS_INTERVENTION=True + sync_in_progress)，主臂 2 秒内匀速跟到从臂再 relax
        if intervention_requested:
            info[TeleopEvents.IS_INTERVENTION] = True  # 从臂立即保持，由 AddTeleopAction 用 obs 作为 teleop_target_joints
            if not self._sync_phase_done and obs and isinstance(obs, dict):
                try:
                    # 首步：unrelax 主臂，记录目标（从臂当前关节）与开始时间
                    if self._sync_start_time is None:
                        self._sync_start_time = time.perf_counter()
                        self._sync_target_follower = {k: float(v) for k, v in obs.items() if isinstance(k, str) and k.endswith(".pos")}
                        if hasattr(self.teleop_device, "unrelax"):
                            try:
                                self.teleop_device.unrelax()
                            except Exception as e:
                                logging.getLogger(__name__).debug("sync_leader unrelax: %s", e)
                    info[SYNC_IN_PROGRESS_KEY] = True
                    # 匀速插值：alpha 从 0 到 1  over sync_duration_sec
                    elapsed = time.perf_counter() - (self._sync_start_time or 0)
                    alpha = min(1.0, elapsed / self.sync_duration_sec)
                    current_leader = self.teleop_device.get_action()
                    if isinstance(current_leader, dict) and self._sync_target_follower:
                        target = {}
                        for k in self._sync_target_follower:
                            if k not in current_leader:
                                continue
                            a = float(current_leader.get(k, 0))
                            b = float(self._sync_target_follower[k])
                            target[k] = a * (1.0 - alpha) + b * alpha
                        if target:
                            self.teleop_device.set_target_positions(target)
                    if alpha >= 1.0:
                        self._sync_phase_done = True
                        self._sync_start_time = None
                        self._sync_target_follower = None
                        if hasattr(self.teleop_device, "relax"):
                            try:
                                self.teleop_device.relax()
                            except Exception as e:
                                logging.getLogger(__name__).debug("sync_leader relax: %s", e)
                        info[SYNC_IN_PROGRESS_KEY] = False
                except Exception as e:
                    logging.getLogger(__name__).debug("sync_leader_to_follower: %s", e)
            elif self._sync_phase_done:
                info[SYNC_IN_PROGRESS_KEY] = False
            transition[TransitionKey.INFO] = info
            return transition

        # 自由探索：不驱动主臂
        if not intervention_requested:
            self._sync_phase_done = False
            self._sync_start_time = None
            self._sync_target_follower = None
        info[SYNC_IN_PROGRESS_KEY] = False
        if obs and isinstance(obs, dict):
            self._last_commanded_leader = {k: float(v) for k, v in obs.items() if isinstance(k, str) and k.endswith(".pos")}
        transition[TransitionKey.INFO] = info
        return transition

    def reset(self) -> None:
        """[ZELANDO_MOD] 每回合开始时清空同步阶段状态。"""
        self._sync_phase_done = False
        self._sync_start_time = None
        self._sync_target_follower = None
        try:
            if hasattr(self.teleop_device, "get_action"):
                current = self.teleop_device.get_action()
                if isinstance(current, dict):
                    self._last_commanded_leader = {
                        k: float(v) for k, v in current.items()
                        if isinstance(k, str) and k.endswith(".pos")
                    }
        except Exception as e:
            logging.getLogger(__name__).debug("sync_leader_to_follower reset: %s", e)

    def transform_features(
        self, features: dict[PipelineFeatureType, dict[str, PolicyFeature]]
    ) -> dict[PipelineFeatureType, dict[str, PolicyFeature]]:
        return features


@ProcessorStepRegistry.register("detect_leader_motion_intervention")
@dataclass
class DetectLeaderMotionInterventionStep(InfoProcessorStep):
    """
    [ZELANDO_MOD] 以「主臂实际与上一步发给主臂的指令之差 > 阈值」判定人为干预：
    主臂本应跟随从臂到某角度，因被人强行扳动而没跟到，偏差 > motion_threshold 即进入遥操作。
    进入遥操作时主臂 relax。本回合内一旦进入遥操作则一直保持，不根据偏差减小而退出；
    仅在下一回合 reset 时自动退出并 unrelax。motion_threshold 与主臂关节单位一致（度或归一化值）。
    """

    teleop_device: Teleoperator
    motion_threshold: float = 10.0  # 与主臂关节单位一致：use_degrees 时为度，否则为归一化范围；正常跟随误差可能 1～5，需足够大才视为人为扳动
    sync_leader_step: Any = None  # SyncLeaderToFollowerStep，用来取 last_commanded
    _prev_is_intervention: bool = field(default=False, init=False, repr=False)
    _episode_entered_intervention: bool = field(default=False, init=False, repr=False)  # 本回合是否已进入遥操作，一旦为 True 则本回合内不再退出

    def info(self, info: dict[str, Any]) -> dict[str, Any]:
        is_intervention = False
        if not hasattr(self.teleop_device, "get_action"):
            info[TeleopEvents.IS_INTERVENTION] = self._prev_is_intervention if self._episode_entered_intervention else False
            return info

        try:
            # 本回合已进入过遥操作则不再根据偏差退出，直到下回合 reset
            if self._episode_entered_intervention:
                is_intervention = True
                info[TeleopEvents.IS_INTERVENTION] = True
                self._prev_is_intervention = True
                return info

            current_leader = self.teleop_device.get_action()
            if not isinstance(current_leader, dict):
                info[TeleopEvents.IS_INTERVENTION] = self._prev_is_intervention
                return info

            last_cmd = None
            if self.sync_leader_step is not None and hasattr(self.sync_leader_step, "_last_commanded_leader"):
                last_cmd = getattr(self.sync_leader_step, "_last_commanded_leader")

            if last_cmd is None:
                is_intervention = False
            else:
                devs = [abs(float(current_leader.get(k, 0)) - float(last_cmd.get(k, 0))) for k in last_cmd if k in current_leader]
                max_dev = max(devs) if devs else 0.0
                is_intervention = max_dev > self.motion_threshold
                if is_intervention:
                    self._episode_entered_intervention = True

            # 仅「进入」遥操作时主臂放松；退出只发生在 reset() 里
            if is_intervention and not self._prev_is_intervention and hasattr(self.teleop_device, "relax"):
                try:
                    self.teleop_device.relax()
                except Exception as e:
                    logging.getLogger(__name__).debug("teleop relax: %s", e)
            self._prev_is_intervention = is_intervention
            info[TeleopEvents.IS_INTERVENTION] = is_intervention
        except Exception as e:
            logging.warning("[ZELANDO_MOD] detect_leader_deviation: %s", e)
            info[TeleopEvents.IS_INTERVENTION] = self._prev_is_intervention
        return info

    def reset(self) -> None:
        """[ZELANDO_MOD] 仅在下一回合调用：清除本回合干预状态；下一回合为自由探索，主臂保持松软（relax）。"""
        if self._prev_is_intervention and hasattr(self.teleop_device, "relax"):
            try:
                self.teleop_device.relax()
            except Exception as e:
                logging.getLogger(__name__).debug("teleop relax on reset: %s", e)
        self._prev_is_intervention = False
        self._episode_entered_intervention = False

    def transform_features(self, features):
        return features


# [ZELANDO_MOD] 从 run_actor 键盘监听写入的文件读取 s/ESC 事件，供 InterventionActionProcessorStep 使用
HIL_TELEOP_EVENTS_FILE = "/tmp/hil_teleop_events"
# [ZELANDO_MOD] L 键切换遥操作：run_actor 写 0/1，本 step 读取并合并 IS_INTERVENTION；reset 时写 0 使每回合从自由探索开始
HIL_INTERVENTION_FLAG_FILE = "/tmp/hil_intervention_requested"


# [ZELANDO_MOD] L 键请求遥操作时先不直接设 IS_INTERVENTION，由 SyncLeaderToFollowerStep 完成「主臂跟从臂→放松」后再设
INTERVENTION_REQUESTED_KEY = "intervention_requested"
# [ZELANDO_MOD] 同步阶段中：从臂保持不动，主臂正在匀速跟到从臂；AddTeleopAction 用 obs 作为 teleop_target_joints（保持）
SYNC_IN_PROGRESS_KEY = "sync_in_progress"


@ProcessorStepRegistry.register("hil_intervention_from_file")
@dataclass
class HILInterventionFromFileStep(InfoProcessorStep):
    """
    [ZELANDO_MOD] 读取 /tmp/hil_intervention_requested（L 键切换 0/1），
    文件为 1 时设 intervention_requested=True 且 IS_INTERVENTION=True，使主臂 relax、从臂走遥操作关节。
    （当前 pipeline 无 SyncLeaderToFollowerStep，故直接设 IS_INTERVENTION；若日后接入 sync 步可再拆开）
    reset() 时写 0，保证每回合从自由探索开始。
    """

    def info(self, info: dict) -> dict:
        new_info = dict(info)
        try:
            if os.path.exists(HIL_INTERVENTION_FLAG_FILE):
                with open(HIL_INTERVENTION_FLAG_FILE, "r") as f:
                    val = (f.read() or "").strip()
                if val == "1":
                    new_info[INTERVENTION_REQUESTED_KEY] = True
                    # IS_INTERVENTION 由 SyncLeaderToFollowerStep 设置（同步阶段从臂保持，同步完成后为遥操作）
                elif val == "0":
                    new_info[INTERVENTION_REQUESTED_KEY] = False
                    new_info[TeleopEvents.IS_INTERVENTION] = False
        except Exception as e:
            logging.getLogger(__name__).debug("hil_intervention_from_file: %s", e)
        return new_info

    def reset(self) -> None:
        """每回合开始时清空 L 键遥操作标志，保证本回合从自由探索开始。"""
        try:
            with open(HIL_INTERVENTION_FLAG_FILE, "w") as f:
                f.write("0")
        except Exception as e:
            logging.getLogger(__name__).debug("hil_intervention_from_file reset: %s", e)

    def transform_features(self, features):
        return features


@ProcessorStepRegistry.register("hil_teleop_events_from_file")
@dataclass
class HILTeleopEventsFromFileStep(InfoProcessorStep):
    """
    [ZELANDO_MOD] 读取 /tmp/hil_teleop_events（run_actor 按 s/ESC 时写入），
    设置 success / terminate_episode，使按 s 能保存成功、ESC 标记失败。
    """

    def info(self, info: dict) -> dict:
        new_info = dict(info)
        try:
            if os.path.exists(HIL_TELEOP_EVENTS_FILE):
                with open(HIL_TELEOP_EVENTS_FILE, "r") as f:
                    line = (f.read() or "").strip()
                try:
                    os.remove(HIL_TELEOP_EVENTS_FILE)
                except Exception:
                    pass
                if line == "success":
                    new_info[TeleopEvents.SUCCESS] = True
                    new_info[TeleopEvents.TERMINATE_EPISODE] = True
                elif line == "terminate":
                    new_info[TeleopEvents.SUCCESS] = False
                    new_info[TeleopEvents.TERMINATE_EPISODE] = True
                elif line == "rerecord":
                    new_info[TeleopEvents.TERMINATE_EPISODE] = True
                    new_info[TeleopEvents.RERECORD_EPISODE] = True
        except Exception as e:
            logging.getLogger(__name__).debug("hil_teleop_events_from_file: %s", e)
        return new_info

    def transform_features(self, features):
        return features


@ProcessorStepRegistry.register("add_teleop_action_as_info")
@dataclass
class AddTeleopEventsAsInfoStep(InfoProcessorStep):
    """
    Adds teleoperator control events (e.g., terminate, success) to the transition's info.

    This step extracts control events from teleoperators that support event-based
    interaction, making these signals available to other parts of the system.

    Attributes:
        teleop_device: An instance of a teleoperator that implements the
                       `HasTeleopEvents` protocol.
    """

    teleop_device: TeleopWithEvents

    def __post_init__(self):
        """Validates that the provided teleoperator supports events after initialization."""
        _check_teleop_with_events(self.teleop_device)

    def info(self, info: dict) -> dict:
        """
        Retrieves teleoperator events and updates the info dictionary.

        Args:
            info: The incoming info dictionary.

        Returns:
            A new dictionary including the teleoperator events.
        """
        new_info = dict(info)

        teleop_events = self.teleop_device.get_teleop_events()
        new_info.update(teleop_events)
        return new_info

    def transform_features(
        self, features: dict[PipelineFeatureType, dict[str, PolicyFeature]]
    ) -> dict[PipelineFeatureType, dict[str, PolicyFeature]]:
        return features


@ProcessorStepRegistry.register("image_crop_resize_processor")
@dataclass
class ImageCropResizeProcessorStep(ObservationProcessorStep):
    """
    Crops and/or resizes image observations.

    This step iterates through all image keys in an observation dictionary and applies
    the specified transformations. It handles device placement, moving tensors to the
    CPU if necessary for operations not supported on certain accelerators like MPS.

    Attributes:
        crop_params_dict: A dictionary mapping image keys to cropping parameters
                          (top, left, height, width).
        resize_size: A tuple (height, width) to resize all images to.
    """

    crop_params_dict: dict[str, tuple[int, int, int, int]] | None = None
    resize_size: tuple[int, int] | None = None

    def observation(self, observation: dict) -> dict:
        """
        Applies cropping and resizing to all images in the observation dictionary.

        Args:
            observation: The observation dictionary, potentially containing image tensors.

        Returns:
            A new observation dictionary with transformed images.
        """
        if self.resize_size is None and not self.crop_params_dict:
            return observation

        new_observation = dict(observation)

        # Process all image keys in the observation
        for key in observation:
            if "image" not in key:
                continue

            image = observation[key]
            device = image.device
            # NOTE (maractingi): No mps kernel for crop and resize, so we need to move to cpu
            if device.type == "mps":
                image = image.cpu()
            # Crop if crop params are provided for this key
            if self.crop_params_dict is not None and key in self.crop_params_dict:
                crop_params = self.crop_params_dict[key]
                image = F.crop(image, *crop_params)
            if self.resize_size is not None:
                image = F.resize(image, self.resize_size)
                image = image.clamp(0.0, 1.0)
            new_observation[key] = image.to(device)

        return new_observation

    def get_config(self) -> dict[str, Any]:
        """
        Returns the configuration of the step for serialization.

        Returns:
            A dictionary with the crop parameters and resize dimensions.
        """
        return {
            "crop_params_dict": self.crop_params_dict,
            "resize_size": self.resize_size,
        }

    def transform_features(
        self, features: dict[PipelineFeatureType, dict[str, PolicyFeature]]
    ) -> dict[PipelineFeatureType, dict[str, PolicyFeature]]:
        """
        Updates the image feature shapes in the policy features dictionary if resizing is applied.

        Args:
            features: The policy features dictionary.

        Returns:
            The updated policy features dictionary with new image shapes.
        """
        if self.resize_size is None:
            return features
        for key in features[PipelineFeatureType.OBSERVATION]:
            if "image" in key:
                nb_channel = features[PipelineFeatureType.OBSERVATION][key].shape[0]
                features[PipelineFeatureType.OBSERVATION][key] = PolicyFeature(
                    type=features[PipelineFeatureType.OBSERVATION][key].type,
                    shape=(nb_channel, *self.resize_size),
                )
        return features


@dataclass
@ProcessorStepRegistry.register("time_limit_processor")
class TimeLimitProcessorStep(TruncatedProcessorStep):
    """
    Tracks episode steps and enforces a time limit by truncating the episode.

    Attributes:
        max_episode_steps: The maximum number of steps allowed per episode.
        current_step: The current step count for the active episode.
    """

    max_episode_steps: int
    current_step: int = 0

    def truncated(self, truncated: bool) -> bool:
        """
        Increments the step counter and sets the truncated flag if the time limit is reached.

        Args:
            truncated: The incoming truncated flag.

        Returns:
            True if the episode step limit is reached, otherwise the incoming value.
        """
        self.current_step += 1
        if self.current_step >= self.max_episode_steps:
            truncated = True
        # TODO (steven): missing an else truncated = False?
        return truncated

    def get_config(self) -> dict[str, Any]:
        """
        Returns the configuration of the step for serialization.

        Returns:
            A dictionary containing the `max_episode_steps`.
        """
        return {
            "max_episode_steps": self.max_episode_steps,
        }

    def reset(self) -> None:
        """Resets the step counter, typically called at the start of a new episode."""
        self.current_step = 0

    def transform_features(
        self, features: dict[PipelineFeatureType, dict[str, PolicyFeature]]
    ) -> dict[PipelineFeatureType, dict[str, PolicyFeature]]:
        return features


@dataclass
@ProcessorStepRegistry.register("gripper_penalty_processor")
class GripperPenaltyProcessorStep(ComplementaryDataProcessorStep):
    """
    Applies a penalty for inefficient gripper usage.

    This step penalizes actions that attempt to close an already closed gripper or
    open an already open one, based on position thresholds.

    Attributes:
        penalty: The negative reward value to apply.
        max_gripper_pos: The maximum position value for the gripper, used for normalization.
    """

    penalty: float = -0.01
    max_gripper_pos: float = 30.0

    def complementary_data(self, complementary_data: dict) -> dict:
        """
        Calculates the gripper penalty and adds it to the complementary data.

        Args:
            complementary_data: The incoming complementary data, which should contain
                                raw joint positions.

        Returns:
            A new complementary data dictionary with the `discrete_penalty` key added.
        """
        action = self.transition.get(TransitionKey.ACTION)

        raw_joint_positions = complementary_data.get("raw_joint_positions")
        if raw_joint_positions is None:
            return complementary_data

        current_gripper_pos = raw_joint_positions.get(GRIPPER_KEY, None)
        if current_gripper_pos is None:
            return complementary_data

        # Gripper action is a PolicyAction at this stage
        gripper_action = action[-1].item()
        gripper_action_normalized = gripper_action / self.max_gripper_pos

        # Normalize gripper state and action
        gripper_state_normalized = current_gripper_pos / self.max_gripper_pos

        # Calculate penalty boolean as in original
        gripper_penalty_bool = (gripper_state_normalized < 0.5 and gripper_action_normalized > 0.5) or (
            gripper_state_normalized > 0.75 and gripper_action_normalized < 0.5
        )

        gripper_penalty = self.penalty * int(gripper_penalty_bool)

        # Create new complementary data with penalty info
        new_complementary_data = dict(complementary_data)
        new_complementary_data[DISCRETE_PENALTY_KEY] = gripper_penalty

        return new_complementary_data

    def get_config(self) -> dict[str, Any]:
        """
        Returns the configuration of the step for serialization.

        Returns:
            A dictionary containing the penalty value and max gripper position.
        """
        return {
            "penalty": self.penalty,
            "max_gripper_pos": self.max_gripper_pos,
        }

    def reset(self) -> None:
        """Resets the processor's internal state."""
        pass

    def transform_features(
        self, features: dict[PipelineFeatureType, dict[str, PolicyFeature]]
    ) -> dict[PipelineFeatureType, dict[str, PolicyFeature]]:
        return features


@dataclass
@ProcessorStepRegistry.register("intervention_action_processor")
class InterventionActionProcessorStep(ProcessorStep):
    """
    Handles human intervention, overriding policy actions and managing episode termination.

    When an intervention is detected (via teleoperator events in the `info` dict),
    this step replaces the policy's action with the human's teleoperated action.
    It also processes signals to terminate the episode or flag success.

    Attributes:
        use_gripper: Whether to include the gripper in the teleoperated action.
        terminate_on_success: If True, automatically sets the `done` flag when a
                              `success` event is received.
    """

    use_gripper: bool = False
    terminate_on_success: bool = True

    def __call__(self, transition: EnvTransition) -> EnvTransition:
        """
        Processes the transition to handle interventions.

        Args:
            transition: The incoming environment transition.

        Returns:
            The modified transition, potentially with an overridden action, updated
            reward, and termination status.
        """
        action = transition.get(TransitionKey.ACTION)
        if not isinstance(action, PolicyAction):
            raise ValueError(f"Action should be a PolicyAction type got {type(action)}")

        # Get intervention signals from complementary data
        info = transition.get(TransitionKey.INFO, {})
        complementary_data = transition.get(TransitionKey.COMPLEMENTARY_DATA, {})
        teleop_action = complementary_data.get(TELEOP_ACTION_KEY, {})
        is_intervention = info.get(TeleopEvents.IS_INTERVENTION, False)
        terminate_episode = info.get(TeleopEvents.TERMINATE_EPISODE, False)
        success = info.get(TeleopEvents.SUCCESS, False)
        rerecord_episode = info.get(TeleopEvents.RERECORD_EPISODE, False)

        new_transition = transition.copy()

        # Override action if intervention is active
        if is_intervention and teleop_action is not None:
            if isinstance(teleop_action, dict):
                # Convert teleop_action dict to tensor format
                action_list = [
                    teleop_action.get("delta_x", 0.0),
                    teleop_action.get("delta_y", 0.0),
                    teleop_action.get("delta_z", 0.0),
                ]
                if self.use_gripper:
                    action_list.append(teleop_action.get(GRIPPER_KEY, 1.0))
            elif isinstance(teleop_action, np.ndarray):
                action_list = teleop_action.tolist()
            else:
                action_list = list(teleop_action) if not isinstance(teleop_action, list) else teleop_action
            # [ZELANDO_MOD] 补足到策略的“特征维数”（最后一维），避免 (1,6) 被误用 shape[0]=1 截成 1 维导致 delta_action_processor 报 index 1 out of bounds
            if hasattr(action, "shape") and action.dim() >= 1:
                target_len = int(action.shape[-1])
            else:
                target_len = max(6, len(action_list))
            while len(action_list) < target_len:
                action_list.append(0.0)
            if len(action_list) > target_len:
                action_list = action_list[:target_len]
            teleop_action_tensor = torch.tensor(action_list, dtype=action.dtype, device=action.device)
            new_transition[TransitionKey.ACTION] = teleop_action_tensor

        # Handle episode termination
        new_transition[TransitionKey.DONE] = bool(terminate_episode) or (
            self.terminate_on_success and success
        )
        new_transition[TransitionKey.REWARD] = float(success)

        # Update info with intervention metadata
        info = new_transition.get(TransitionKey.INFO, {})
        info[TeleopEvents.IS_INTERVENTION] = is_intervention
        info[TeleopEvents.RERECORD_EPISODE] = rerecord_episode
        info[TeleopEvents.SUCCESS] = success
        new_transition[TransitionKey.INFO] = info

        # Update complementary data with teleop action
        complementary_data = new_transition.get(TransitionKey.COMPLEMENTARY_DATA, {})
        complementary_data[TELEOP_ACTION_KEY] = new_transition.get(TransitionKey.ACTION)
        new_transition[TransitionKey.COMPLEMENTARY_DATA] = complementary_data

        return new_transition

    def get_config(self) -> dict[str, Any]:
        return {
            "use_gripper": self.use_gripper,
            "terminate_on_success": self.terminate_on_success,
        }

    def transform_features(
        self, features: dict[PipelineFeatureType, dict[str, PolicyFeature]]
    ) -> dict[PipelineFeatureType, dict[str, PolicyFeature]]:
        return features


@dataclass
@ProcessorStepRegistry.register("teleop_joint_override")
class TeleopJointOverrideStep(ProcessorStep):
    """
    [ZELANDO_MOD] 遥操作时用「主臂→从臂映射后的关节」覆盖 IK 输出，直接下发关节位置，保证关节一一对应。
    必须在 action pipeline 最后（RobotActionToPolicyActionProcessorStep 之后）执行。
    """

    motor_names: list[str]

    def __call__(self, transition: EnvTransition) -> EnvTransition:
        info = transition.get(TransitionKey.INFO, {})
        complementary_data = transition.get(TransitionKey.COMPLEMENTARY_DATA, {})
        if not info.get(TeleopEvents.IS_INTERVENTION, False):
            return transition
        teleop_joints = complementary_data.get(TELEOP_TARGET_JOINTS_KEY)
        if not isinstance(teleop_joints, dict):
            return transition
        try:
            action_tensor = torch.tensor(
                [float(teleop_joints[f"{n}.pos"]) for n in self.motor_names],
                dtype=torch.get_default_dtype(),
            )
        except (KeyError, TypeError):
            return transition
        new_transition = transition.copy()
        new_transition[TransitionKey.ACTION] = action_tensor
        return new_transition

    def get_config(self) -> dict[str, Any]:
        return {"motor_names": self.motor_names}

    def transform_features(
        self, features: dict[PipelineFeatureType, dict[str, PolicyFeature]]
    ) -> dict[PipelineFeatureType, dict[str, PolicyFeature]]:
        return features


@dataclass
@ProcessorStepRegistry.register("reward_classifier_processor")
class RewardClassifierProcessorStep(ProcessorStep):
    """
    Applies a pretrained reward classifier to image observations to predict success.

    This step uses a model to determine if the current state is successful, updating
    the reward and potentially terminating the episode.

    Attributes:
        pretrained_path: Path to the pretrained reward classifier model.
        device: The device to run the classifier on.
        success_threshold: The probability threshold to consider a prediction as successful.
        success_reward: The reward value to assign on success.
        terminate_on_success: If True, terminates the episode upon successful classification.
        reward_classifier: The loaded classifier model instance.
    """

    pretrained_path: str | None = None
    device: str = "cpu"
    success_threshold: float = 0.5
    success_reward: float = 1.0
    terminate_on_success: bool = True

    reward_classifier: Any = None

    def __post_init__(self):
        """Initializes the reward classifier model after the dataclass is created."""
        if self.pretrained_path is not None:
            from lerobot.policies.sac.reward_model.modeling_classifier import Classifier

            self.reward_classifier = Classifier.from_pretrained(self.pretrained_path)
            self.reward_classifier.to(self.device)
            self.reward_classifier.eval()

    def __call__(self, transition: EnvTransition) -> EnvTransition:
        """
        Processes a transition, applying the reward classifier to its image observations.

        Args:
            transition: The incoming environment transition.

        Returns:
            The modified transition with an updated reward and done flag based on the
            classifier's prediction.
        """
        new_transition = transition.copy()
        observation = new_transition.get(TransitionKey.OBSERVATION)
        if observation is None or self.reward_classifier is None:
            return new_transition

        # Extract images from observation
        images = {key: value for key, value in observation.items() if "image" in key}

        if not images:
            return new_transition

        # Move images to same device as classifier (model on cuda, input on cpu -> RuntimeError)
        device = next(self.reward_classifier.parameters()).device
        images = {
            k: v.to(device) if isinstance(v, torch.Tensor) else v
            for k, v in images.items()
        }

        # Run reward classifier
        start_time = time.perf_counter()
        with torch.inference_mode():
            success = self.reward_classifier.predict_reward(images, threshold=self.success_threshold)

        classifier_frequency = 1 / (time.perf_counter() - start_time)

        # Calculate reward and termination
        reward = new_transition.get(TransitionKey.REWARD, 0.0)
        terminated = new_transition.get(TransitionKey.DONE, False)

        if math.isclose(success, 1, abs_tol=1e-2):
            reward = self.success_reward
            if self.terminate_on_success:
                terminated = True

        # Update transition
        new_transition[TransitionKey.REWARD] = reward
        new_transition[TransitionKey.DONE] = terminated

        # Update info with classifier frequency
        info = new_transition.get(TransitionKey.INFO, {})
        info["reward_classifier_frequency"] = classifier_frequency
        new_transition[TransitionKey.INFO] = info

        return new_transition

    def get_config(self) -> dict[str, Any]:
        """
        Returns the configuration of the step for serialization.

        Returns:
            A dictionary containing the step's configuration attributes.
        """
        return {
            "device": self.device,
            "success_threshold": self.success_threshold,
            "success_reward": self.success_reward,
            "terminate_on_success": self.terminate_on_success,
        }

    def transform_features(
        self, features: dict[PipelineFeatureType, dict[str, PolicyFeature]]
    ) -> dict[PipelineFeatureType, dict[str, PolicyFeature]]:
        return features
