# HIL-SERL 离线预训练资源需求说明

## 当前配置摘要

- **数据集**: `hil_all_rounds`，约 **62,368 帧**，63 个 chunk，磁盘约 **1.5 GB**
- **offline_buffer_capacity**: **70,000**
- **storage_device**: **cpu**（buffer 在 CPU 内存）
- **batch_size**: **256**
- **num_workers**: **4**（默认，用于 dataset 等）

---

## 一、Chunk 加载阶段

**已改为流式**：`from_lerobot_dataset` 不再先构建 62k 条 transition 的 list，而是逐条从 dataset 取 → 直接 `buffer.add(...)`，同一时刻内存里只有一条 transition + 已预分配的 buffer。

### 内存占用估算（流式后）

1. **ReplayBuffer 预分配**（capacity=70,000，图像 uint8 存 CPU）
   - 3 个 image key × 70,000 × 3×128×128 × 1 byte ≈ **3.4 GB**
   - 再加 state/action/reward/done 等，合计约 **3.5–4 GB**

2. **单条 transition 临时**（构建后立即 add，不保留）
   - 约 **几十 MB** 量级

3. **其他**
   - 模型、HuggingFace dataset（可能 memory-mapped）、Python/系统：约 **1–3 GB**

### Chunk 加载阶段合计（流式后）

- **RAM 峰值约 5–8 GB**（之前未流式时约 25–55 GB，容易卡爆）

---

## 二、加载完成后的训练阶段

- **CPU 内存**：主要就是 **ReplayBuffer 常驻**，约 **3.5–4 GB**
- **GPU**：
  - 模型 ~2M 参数 + 优化器/梯度：约 **0.5–1 GB**
  - 每步 batch=256 的 state/action/next_state 等：约 **0.3–0.5 GB**
  - 合计通常 **2–4 GB** 显存即可

训练阶段比 chunk 加载阶段轻很多，卡爆多半发生在**加载 chunk 并构建 `list_transition`** 时。

---

## 三、建议与已做优化

1. **已做优化（流式加载）**
   - 已在 `lerobot/rl/buffer.py` 中改为**流式填充**：`from_lerobot_dataset` 不再先构建 62k 条 transition 的 list，而是逐条从 dataset 取 → 直接 `buffer.add(...)`。
   - **加载阶段 RAM 峰值** 从约 25–55 GB 降到约 **5–8 GB**（buffer 预分配 ~4 GB + 单条 transition 临时数据 + 模型/系统）。
   - 若机器 **≥16 GB RAM**、**≥6 GB 显存**，一般可以跑完预训练；若仍卡，可关闭其它大程序或把 `num_workers` 调小（如 0 或 1）。

2. **硬件建议**
   - 建议 **≥16 GB RAM**（流式后），**≥6 GB 显存**（如 3060/4060 及以上）。

3. **软件/配置**
   - 预训练时尽量**关闭浏览器、其它大内存程序**。
   - 若仍 OOM，在配置里把 **`num_workers` 调小（如 0 或 1）**。

4. **加载速度与断点续传（已实现，目标约 2 小时内完成）**
   - **加载时间**：62k 条、**12 进程 + chunksize=128**，目标约 **8–10 it/s**，整库约 **1.5–2 小时**（视 CPU/磁盘而定）。
   - **分块落盘**：按 `offline_buffer_cache_chunk_size`（默认 20000）分块加载，**每块结束后立即写入** `output_dir/offline_buffer_cache`；电脑意外关机/进程被杀后，最多损失**一块**（约 15–25 分钟），数据不重复、不缺失。
   - **离线 buffer 缓存**：`dataset.offline_buffer_cache: true` 时，首次加载完成后会把 buffer 写到 `output_dir/offline_buffer_cache`；**下次启动直接读该目录**，几分钟内即可开始训练。
   - **配置**：`policy.num_workers_for_loading`（默认 12）、`dataset.offline_buffer_cache`（默认 true）、`dataset.offline_buffer_cache_chunk_size`（默认 20000）。

---

## 四、总结表

| 阶段           | RAM（约）   | GPU（约） | 说明                         |
|----------------|------------|----------|------------------------------|
| Chunk 加载（流式） | **5–8 GB**   | 低       | 已改为流式，不再攒 62k 条 list |
| 训练运行       | **4–6 GB**   | **2–4 GB** | buffer 常驻 + 模型与 batch   |

**之前“电脑卡爆”是因为加载阶段会把约 6 万条带图像的 transition 先全部放进一个 list（25–55 GB）。现已改为流式写入 buffer，峰值降到约 5–8 GB。**

---

## 五、为什么数据加载这么慢？

加载阶段要**顺序**做 **62,368 次** `dataset[i]`，每次都会触发：

1. **3 路视频解码**（front / side / top 三个摄像头）
   - 每路都要：打开 mp4 文件 → seek 到时间戳 → 逐帧读到目标帧
   - 使用 **pyav** 时是 CPU 解码、且 **keyframes_only=True**，经常要从上一个关键帧一路读到当前帧，单次解码就可能读很多帧

2. **同一视频被反复打开**
   - 同一 episode 里每一帧都会重新 `decode_video_frames(video_path, ...)`，**没有按 episode 缓存**视频句柄或已解码帧
   - 例如一个 episode 500 帧 → 同一 mp4 会被打开并 seek/解码 **500 次**，3 个摄像头就是 **1500 次** 打开/解码

3. **完全串行、无预取**
   - 当前是 `for i in range(1, num_frames): transition = get_single(dataset, i); add(transition)`
   - 没有用 `DataLoader` 的 `num_workers` 做多进程预取，所以只有单进程在跑，无法利用多核

**粗略量级**：6 万帧 × 3 路视频 × 每次解码若干帧 → 几十万次视频读/解码，全部串行，所以会感觉“数据加载很慢”。加载是一次性成本，**训练循环开始后就正常了**。

### 可做的加速（可选）

1. **换视频后端**（若环境支持）：在配置里把 `dataset.video_backend` 从 `"pyav"` 改为 `"video_reader"` 或 `"torchcodec"`，有时会更快（需安装对应依赖）。
2. **多进程预取**：在 `from_lerobot_dataset` 里用 `torch.utils.data.DataLoader`（`num_workers=4` 等）预取 transition，主进程只负责往 buffer 里 add；需要改 `buffer.py` 支持“乱序收到、按 index 顺序 add”。
3. **接受首次加载时间**：若只跑一次预训练，加载慢一次可以接受；或先用小数据集/少量 episode 试跑。
