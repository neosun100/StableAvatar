[English](README.md) | [简体中文](README_CN.md) | [繁體中文](README_TW.md) | [日本語](README_JP.md)

# StableAvatar

[![Docker](https://img.shields.io/badge/Docker-Ready-blue?logo=docker)](https://hub.docker.com/r/neosun/stableavatar)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE.txt)
[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![CUDA](https://img.shields.io/badge/CUDA-12.4-green?logo=nvidia)](https://developer.nvidia.com/cuda-toolkit)

> 🎬 **无限长度音频驱动数字人视频生成** - 仅需一张图片和音频即可生成高质量说话人视频。

基于 [StableAvatar](https://github.com/Francis-Rings/StableAvatar) 研究论文，本项目提供生产就绪的 Docker 部署方案，支持 Web UI、REST API 和 MCP 服务器。

## ✨ 功能特性

- 🖼️ **单图输入** - 仅需一张参考图片即可生成视频
- 🎵 **音频驱动** - 任意音频输入驱动唇形同步动画
- ♾️ **无限长度** - 生成任意时长视频，质量不衰减
- 🎯 **身份保持** - 全程保持面部身份一致性
- 🌐 **Web 界面** - 友好的用户界面，实时 GPU 监控
- 🔌 **REST API** - 完整的 API 接口，Swagger 文档
- 🤖 **MCP 服务器** - 支持 Claude Desktop 集成
- 🐳 **Docker 就绪** - 一键部署，依赖全包含

## 🚀 快速开始

### Docker 方式（推荐）

```bash
# 拉取并运行
docker run -d \
  --name stableavatar \
  --gpus all \
  -p 8400:8400 \
  -v ./checkpoints:/app/checkpoints:ro \
  -v ./outputs:/app/outputs \
  neosun/stableavatar:latest

# 访问 Web 界面
open http://localhost:8400
```

### Docker Compose

```yaml
version: '3.8'
services:
  stableavatar:
    image: neosun/stableavatar:latest
    container_name: stableavatar
    ports:
      - "8400:8400"
    volumes:
      - ./checkpoints:/app/checkpoints:ro
      - ./outputs:/app/outputs
    environment:
      - GPU_MEMORY_MODE=model_cpu_offload
      - GPU_IDLE_TIMEOUT=300
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    restart: unless-stopped
```

```bash
docker-compose up -d
```

## 📦 安装部署

### 前置条件

- NVIDIA GPU，显存 18GB 以上（RTX 4090、L40S、A100 等）
- Docker 及 NVIDIA Container Toolkit
- 约 30GB 磁盘空间用于模型文件

### 下载模型文件

```bash
# 安装 huggingface-cli
pip install "huggingface_hub[cli]"

# 下载所有模型
mkdir -p checkpoints
huggingface-cli download FrancisRing/StableAvatar --local-dir ./checkpoints
```

### 模型文件结构

```
checkpoints/
├── Kim_Vocal_2.onnx              # 人声分离模型
├── wav2vec2-base-960h/           # 音频编码器
├── Wan2.1-Fun-V1.1-1.3B-InP/     # 基础扩散模型
└── StableAvatar-1.3B/            # StableAvatar 权重
    ├── transformer3d-square.pt   # 512x512 输出
    └── transformer3d-rec-vec.pt  # 480x832/832x480 输出
```

## ⚙️ 配置说明

### 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `PORT` | `8400` | 服务端口 |
| `GPU_MEMORY_MODE` | `model_cpu_offload` | 显存优化模式 |
| `GPU_IDLE_TIMEOUT` | `300` | 空闲后自动释放显存（秒） |
| `NVIDIA_VISIBLE_DEVICES` | `all` | GPU 设备选择 |

### 显存模式

| 模式 | 显存占用 | 速度 | 说明 |
|------|----------|------|------|
| `model_full_load` | ~18GB | 最快 | 全部加载到 GPU |
| `model_cpu_offload` | ~10GB | 快 | 空闲时卸载到 CPU |
| `sequential_cpu_offload` | ~3GB | 慢 | 最小显存占用 |
| `model_cpu_offload_and_qfloat8` | ~8GB | 中等 | FP8 量化 |

## 📖 使用方法

### Web 界面

访问 `http://localhost:8400` 使用 Web 界面：

1. 上传参考图片（人脸照片）
2. 上传驱动音频（语音/歌曲）
3. 设置参数（分辨率、步数等）
4. 点击"生成视频"

### REST API

```bash
# 生成视频
curl -X POST "http://localhost:8400/api/generate" \
  -F "image=@reference.jpg" \
  -F "audio=@speech.wav" \
  -F "prompt=一个人在说话" \
  -F "width=512" \
  -F "height=512" \
  -F "num_inference_steps=30"

# 查询状态
curl "http://localhost:8400/api/status/{task_id}"

# 下载结果
curl -O "http://localhost:8400/api/result/{task_id}"
```

### API 文档

Swagger UI 地址：`http://localhost:8400/apidocs/`

## 🔧 API 参考

### POST /api/generate

从图片和音频生成数字人视频。

**参数：**

| 名称 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `image` | file | 必填 | 参考人脸图片 |
| `audio` | file | 必填 | 驱动音频文件 |
| `prompt` | string | "" | 文本提示词 |
| `width` | int | 512 | 输出宽度 (512/480/832) |
| `height` | int | 512 | 输出高度 (512/832/480) |
| `num_inference_steps` | int | 50 | 去噪步数 (30-50) |
| `seed` | int | -1 | 随机种子 (-1 为随机) |
| `text_guide_scale` | float | 3.0 | 文本引导强度 |
| `audio_guide_scale` | float | 5.0 | 音频引导强度 |

### GET /api/status/{task_id}

获取任务状态和进度。

### GET /api/result/{task_id}

下载生成的视频。

## 🛠️ 技术栈

- **模型**: Wan2.1-1.3B DiT + StableAvatar 音频适配器
- **框架**: PyTorch 2.6, Diffusers
- **音频**: Wav2Vec2, Librosa
- **后端**: Flask, Gunicorn
- **前端**: Vanilla JS, TailwindCSS

## 📊 性能参考

| 分辨率 | 时长 | 显存 | 耗时 (RTX 4090) |
|--------|------|------|-----------------|
| 512x512 | 5秒 | ~18GB | ~3 分钟 |
| 512x512 | 20秒 | ~20GB | ~10 分钟 |
| 480x832 | 5秒 | ~20GB | ~4 分钟 |

## 🤝 参与贡献

欢迎贡献代码！请随时提交 Pull Request。

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 发起 Pull Request

## 📝 更新日志

### v1.0.0 (2026-01-04)
- 首次发布，支持 Docker 部署
- Web 界面支持多语言
- REST API 及 Swagger 文档
- MCP 服务器集成

## 📄 许可证

本项目采用 Apache License 2.0 许可证 - 详见 [LICENSE](LICENSE.txt) 文件。

## 🙏 致谢

- [StableAvatar](https://github.com/Francis-Rings/StableAvatar) - 原始研究和模型
- [Wan2.1](https://github.com/Wan-Video/Wan2.1) - 基础视频扩散模型

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=neosun100/StableAvatar&type=Date)](https://star-history.com/#neosun100/StableAvatar)

## 📱 关注公众号

![公众号](https://img.aws.xin/uPic/扫码_搜索联合传播样式-标准色版.png)
