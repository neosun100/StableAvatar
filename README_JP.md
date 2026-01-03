[English](README.md) | [简体中文](README_CN.md) | [繁體中文](README_TW.md) | [日本語](README_JP.md)

# StableAvatar

[![Docker](https://img.shields.io/badge/Docker-Ready-blue?logo=docker)](https://hub.docker.com/r/neosun/stableavatar)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE.txt)
[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![CUDA](https://img.shields.io/badge/CUDA-12.4-green?logo=nvidia)](https://developer.nvidia.com/cuda-toolkit)

> 🎬 **無限長音声駆動アバター動画生成** - 1枚の画像と音声から高品質なトーキングヘッド動画を生成。

[StableAvatar](https://github.com/Francis-Rings/StableAvatar) 研究論文に基づき、本プロジェクトはWeb UI、REST API、MCPサーバーをサポートする本番環境対応のDockerデプロイメントを提供します。

## ✨ 機能

- 🖼️ **単一画像入力** - 1枚の参照画像から動画を生成
- 🎵 **音声駆動** - 任意の音声入力でリップシンクアニメーション
- ♾️ **無限長** - 品質劣化なしで任意の長さの動画を生成
- 🎯 **アイデンティティ保持** - 動画全体で顔のアイデンティティを維持
- 🌐 **Web UI** - リアルタイムGPU監視付きの使いやすいインターフェース
- 🔌 **REST API** - Swaggerドキュメント付きの完全なAPI
- 🤖 **MCPサーバー** - Claude Desktop統合サポート
- 🐳 **Docker対応** - ワンコマンドデプロイメント

## 🚀 クイックスタート

### Docker（推奨）

```bash
# プルして実行
docker run -d \
  --name stableavatar \
  --gpus all \
  -p 8400:8400 \
  -v ./checkpoints:/app/checkpoints:ro \
  -v ./outputs:/app/outputs \
  neosun/stableavatar:latest

# Web UIにアクセス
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

## 📦 インストール

### 前提条件

- NVIDIA GPU（VRAM 18GB以上：RTX 4090、L40S、A100など）
- Docker と NVIDIA Container Toolkit
- モデルチェックポイント用に約30GBのディスク容量

### モデルチェックポイントのダウンロード

```bash
# huggingface-cliをインストール
pip install "huggingface_hub[cli]"

# すべてのチェックポイントをダウンロード
mkdir -p checkpoints
huggingface-cli download FrancisRing/StableAvatar --local-dir ./checkpoints
```

### モデルファイル構造

```
checkpoints/
├── Kim_Vocal_2.onnx              # ボーカル分離モデル
├── wav2vec2-base-960h/           # 音声エンコーダー
├── Wan2.1-Fun-V1.1-1.3B-InP/     # ベース拡散モデル
└── StableAvatar-1.3B/            # StableAvatar重み
    ├── transformer3d-square.pt   # 512x512出力用
    └── transformer3d-rec-vec.pt  # 480x832/832x480出力用
```

## ⚙️ 設定

### 環境変数

| 変数 | デフォルト | 説明 |
|------|------------|------|
| `PORT` | `8400` | サービスポート |
| `GPU_MEMORY_MODE` | `model_cpu_offload` | メモリ最適化モード |
| `GPU_IDLE_TIMEOUT` | `300` | アイドル後にVRAMを自動解放（秒） |
| `NVIDIA_VISIBLE_DEVICES` | `all` | GPUデバイス選択 |

### GPUメモリモード

| モード | VRAM使用量 | 速度 | 説明 |
|--------|------------|------|------|
| `model_full_load` | ~18GB | 最速 | すべてのモデルをGPUにロード |
| `model_cpu_offload` | ~10GB | 高速 | アイドル時にCPUにオフロード |
| `sequential_cpu_offload` | ~3GB | 低速 | 最小VRAM使用量 |
| `model_cpu_offload_and_qfloat8` | ~8GB | 中速 | FP8量子化 |

## 📖 使用方法

### Web UI

`http://localhost:8400` にアクセスしてWebインターフェースを使用：

1. 参照画像をアップロード（顔写真）
2. 駆動音声をアップロード（音声/歌）
3. パラメータを設定（解像度、ステップ数など）
4. 「動画生成」をクリック

### REST API

```bash
# 動画を生成
curl -X POST "http://localhost:8400/api/generate" \
  -F "image=@reference.jpg" \
  -F "audio=@speech.wav" \
  -F "prompt=人が話している" \
  -F "width=512" \
  -F "height=512" \
  -F "num_inference_steps=30"

# ステータスを確認
curl "http://localhost:8400/api/status/{task_id}"

# 結果をダウンロード
curl -O "http://localhost:8400/api/result/{task_id}"
```

### APIドキュメント

Swagger UI: `http://localhost:8400/apidocs/`

## 🔧 APIリファレンス

### POST /api/generate

画像と音声からアバター動画を生成。

**パラメータ：**

| 名前 | 型 | デフォルト | 説明 |
|------|------|------------|------|
| `image` | file | 必須 | 参照顔画像 |
| `audio` | file | 必須 | 駆動音声ファイル |
| `prompt` | string | "" | テキストプロンプト |
| `width` | int | 512 | 出力幅 (512/480/832) |
| `height` | int | 512 | 出力高さ (512/832/480) |
| `num_inference_steps` | int | 50 | デノイズステップ数 (30-50) |
| `seed` | int | -1 | ランダムシード (-1でランダム) |
| `text_guide_scale` | float | 3.0 | テキストガイダンススケール |
| `audio_guide_scale` | float | 5.0 | 音声ガイダンススケール |

### GET /api/status/{task_id}

タスクのステータスと進捗を取得。

### GET /api/result/{task_id}

生成された動画をダウンロード。

## 🛠️ 技術スタック

- **モデル**: Wan2.1-1.3B DiT + StableAvatar音声アダプター
- **フレームワーク**: PyTorch 2.6, Diffusers
- **音声**: Wav2Vec2, Librosa
- **バックエンド**: Flask, Gunicorn
- **フロントエンド**: Vanilla JS, TailwindCSS

## 📊 パフォーマンス

| 解像度 | 長さ | VRAM | 時間 (RTX 4090) |
|--------|------|------|-----------------|
| 512x512 | 5秒 | ~18GB | ~3分 |
| 512x512 | 20秒 | ~20GB | ~10分 |
| 480x832 | 5秒 | ~20GB | ~4分 |

## 🤝 コントリビューション

コントリビューションを歓迎します！お気軽にPull Requestを送信してください。

1. リポジトリをフォーク
2. フィーチャーブランチを作成 (`git checkout -b feature/AmazingFeature`)
3. 変更をコミット (`git commit -m 'Add some AmazingFeature'`)
4. ブランチにプッシュ (`git push origin feature/AmazingFeature`)
5. Pull Requestを作成

## 📝 変更履歴

### v1.0.0 (2026-01-04)
- Docker対応の初回リリース
- 多言語対応Web UI
- REST API と Swaggerドキュメント
- MCPサーバー統合

## 📄 ライセンス

このプロジェクトはApache License 2.0の下でライセンスされています - 詳細は[LICENSE](LICENSE.txt)ファイルを参照してください。

## 🙏 謝辞

- [StableAvatar](https://github.com/Francis-Rings/StableAvatar) - オリジナルの研究とモデル
- [Wan2.1](https://github.com/Wan-Video/Wan2.1) - ベース動画拡散モデル

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=neosun100/StableAvatar&type=Date)](https://star-history.com/#neosun100/StableAvatar)

## 📱 フォローする

![WeChat](https://img.aws.xin/uPic/扫码_搜索联合传播样式-标准色版.png)
