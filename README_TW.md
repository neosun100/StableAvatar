[English](README.md) | [简体中文](README_CN.md) | [繁體中文](README_TW.md) | [日本語](README_JP.md)

# StableAvatar

[![Docker](https://img.shields.io/badge/Docker-Ready-blue?logo=docker)](https://hub.docker.com/r/neosun/stableavatar)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE.txt)
[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![CUDA](https://img.shields.io/badge/CUDA-12.4-green?logo=nvidia)](https://developer.nvidia.com/cuda-toolkit)

> 🎬 **無限長度音訊驅動數位人影片生成** - 僅需一張圖片和音訊即可生成高品質說話人影片。

基於 [StableAvatar](https://github.com/Francis-Rings/StableAvatar) 研究論文，本專案提供生產就緒的 Docker 部署方案，支援 Web UI、REST API 和 MCP 伺服器。

## ✨ 功能特性

- 🖼️ **單圖輸入** - 僅需一張參考圖片即可生成影片
- 🎵 **音訊驅動** - 任意音訊輸入驅動唇形同步動畫
- ♾️ **無限長度** - 生成任意時長影片，品質不衰減
- 🎯 **身份保持** - 全程保持面部身份一致性
- 🌐 **Web 介面** - 友善的使用者介面，即時 GPU 監控
- 🔌 **REST API** - 完整的 API 介面，Swagger 文件
- 🤖 **MCP 伺服器** - 支援 Claude Desktop 整合
- 🐳 **Docker 就緒** - 一鍵部署，依賴全包含

## 🚀 快速開始

### Docker 方式（推薦）

```bash
# 拉取並執行
docker run -d \
  --name stableavatar \
  --gpus all \
  -p 8400:8400 \
  -v ./checkpoints:/app/checkpoints:ro \
  -v ./outputs:/app/outputs \
  neosun/stableavatar:latest

# 存取 Web 介面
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

## 📦 安裝部署

### 前置條件

- NVIDIA GPU，顯存 18GB 以上（RTX 4090、L40S、A100 等）
- Docker 及 NVIDIA Container Toolkit
- 約 30GB 磁碟空間用於模型檔案

### 下載模型檔案

```bash
# 安裝 huggingface-cli
pip install "huggingface_hub[cli]"

# 下載所有模型
mkdir -p checkpoints
huggingface-cli download FrancisRing/StableAvatar --local-dir ./checkpoints
```

### 模型檔案結構

```
checkpoints/
├── Kim_Vocal_2.onnx              # 人聲分離模型
├── wav2vec2-base-960h/           # 音訊編碼器
├── Wan2.1-Fun-V1.1-1.3B-InP/     # 基礎擴散模型
└── StableAvatar-1.3B/            # StableAvatar 權重
    ├── transformer3d-square.pt   # 512x512 輸出
    └── transformer3d-rec-vec.pt  # 480x832/832x480 輸出
```

## ⚙️ 配置說明

### 環境變數

| 變數 | 預設值 | 說明 |
|------|--------|------|
| `PORT` | `8400` | 服務埠 |
| `GPU_MEMORY_MODE` | `model_cpu_offload` | 顯存優化模式 |
| `GPU_IDLE_TIMEOUT` | `300` | 閒置後自動釋放顯存（秒） |
| `NVIDIA_VISIBLE_DEVICES` | `all` | GPU 裝置選擇 |

### 顯存模式

| 模式 | 顯存佔用 | 速度 | 說明 |
|------|----------|------|------|
| `model_full_load` | ~18GB | 最快 | 全部載入到 GPU |
| `model_cpu_offload` | ~10GB | 快 | 閒置時卸載到 CPU |
| `sequential_cpu_offload` | ~3GB | 慢 | 最小顯存佔用 |
| `model_cpu_offload_and_qfloat8` | ~8GB | 中等 | FP8 量化 |

## 📖 使用方法

### Web 介面

存取 `http://localhost:8400` 使用 Web 介面：

1. 上傳參考圖片（人臉照片）
2. 上傳驅動音訊（語音/歌曲）
3. 設定參數（解析度、步數等）
4. 點擊「生成影片」

### REST API

```bash
# 生成影片
curl -X POST "http://localhost:8400/api/generate" \
  -F "image=@reference.jpg" \
  -F "audio=@speech.wav" \
  -F "prompt=一個人在說話" \
  -F "width=512" \
  -F "height=512" \
  -F "num_inference_steps=30"

# 查詢狀態
curl "http://localhost:8400/api/status/{task_id}"

# 下載結果
curl -O "http://localhost:8400/api/result/{task_id}"
```

### API 文件

Swagger UI 位址：`http://localhost:8400/apidocs/`

## 🔧 API 參考

### POST /api/generate

從圖片和音訊生成數位人影片。

**參數：**

| 名稱 | 類型 | 預設值 | 說明 |
|------|------|--------|------|
| `image` | file | 必填 | 參考人臉圖片 |
| `audio` | file | 必填 | 驅動音訊檔案 |
| `prompt` | string | "" | 文字提示詞 |
| `width` | int | 512 | 輸出寬度 (512/480/832) |
| `height` | int | 512 | 輸出高度 (512/832/480) |
| `num_inference_steps` | int | 50 | 去噪步數 (30-50) |
| `seed` | int | -1 | 隨機種子 (-1 為隨機) |
| `text_guide_scale` | float | 3.0 | 文字引導強度 |
| `audio_guide_scale` | float | 5.0 | 音訊引導強度 |

### GET /api/status/{task_id}

取得任務狀態和進度。

### GET /api/result/{task_id}

下載生成的影片。

## 🛠️ 技術棧

- **模型**: Wan2.1-1.3B DiT + StableAvatar 音訊適配器
- **框架**: PyTorch 2.6, Diffusers
- **音訊**: Wav2Vec2, Librosa
- **後端**: Flask, Gunicorn
- **前端**: Vanilla JS, TailwindCSS

## 📊 效能參考

| 解析度 | 時長 | 顯存 | 耗時 (RTX 4090) |
|--------|------|------|-----------------|
| 512x512 | 5秒 | ~18GB | ~3 分鐘 |
| 512x512 | 20秒 | ~20GB | ~10 分鐘 |
| 480x832 | 5秒 | ~20GB | ~4 分鐘 |

## 🤝 參與貢獻

歡迎貢獻程式碼！請隨時提交 Pull Request。

1. Fork 本倉庫
2. 建立特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 發起 Pull Request

## 📝 更新日誌

### v1.0.0 (2026-01-04)
- 首次發布，支援 Docker 部署
- Web 介面支援多語言
- REST API 及 Swagger 文件
- MCP 伺服器整合

## 📄 授權條款

本專案採用 Apache License 2.0 授權條款 - 詳見 [LICENSE](LICENSE.txt) 檔案。

## 🙏 致謝

- [StableAvatar](https://github.com/Francis-Rings/StableAvatar) - 原始研究和模型
- [Wan2.1](https://github.com/Wan-Video/Wan2.1) - 基礎影片擴散模型

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=neosun100/StableAvatar&type=Date)](https://star-history.com/#neosun100/StableAvatar)

## 📱 關注公眾號

![公眾號](https://img.aws.xin/uPic/扫码_搜索联合传播样式-标准色版.png)
