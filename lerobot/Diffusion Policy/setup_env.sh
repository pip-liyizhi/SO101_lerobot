#!/usr/bin/env bash
# 激活 Diffusion Policy 训练环境（与 ACT/Pi0.5 共用 lerobot_upstream_ws 的 venv_gpu）

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LEROBOT_WS="$(cd "${SCRIPT_DIR}/../../lerobot_upstream_ws" && pwd)"
VENV="${LEROBOT_WS}/venv_gpu/bin/activate"

if [[ ! -f "${VENV}" ]]; then
  echo "错误: 未找到虚拟环境 ${VENV}"
  echo "请先确保 lerobot_upstream_ws 下已创建 venv_gpu 并安装 lerobot。"
  exit 1
fi

echo "激活环境: ${VENV}"
source "${VENV}"
echo "当前 Python: $(which python)"
python -c "import lerobot; from lerobot.policies.factory import get_policy_class; c = get_policy_class('diffusion'); print('Diffusion Policy 可用:', c is not None)"
