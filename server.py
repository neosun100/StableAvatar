"""
StableAvatar Server - UI + API + MCP unified service
"""
import os
import sys
import uuid
import json
import shutil
import threading
from datetime import datetime
from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
from flasgger import Swagger
from werkzeug.utils import secure_filename

from gpu_manager import gpu_manager
from core import load_pipeline, generate_video

app = Flask(__name__, static_folder='static')
CORS(app)

# Swagger config
app.config['SWAGGER'] = {
    'title': 'StableAvatar API',
    'description': 'Audio-driven avatar video generation API',
    'version': '1.0.0',
    'uiversion': 3
}
swagger = Swagger(app)

UPLOAD_DIR = '/tmp/stableavatar/uploads'
OUTPUT_DIR = '/tmp/stableavatar/outputs'
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Task storage
tasks = {}

# Translations
TRANSLATIONS = {
    'en': {
        'title': 'StableAvatar',
        'subtitle': 'Infinite-Length Audio-Driven Avatar Video Generation',
        'upload_image': 'Upload Image',
        'upload_audio': 'Upload Audio',
        'prompt': 'Prompt',
        'negative_prompt': 'Negative Prompt',
        'generate': 'Generate Video',
        'parameters': 'Parameters',
        'advanced': 'Advanced Settings',
        'width': 'Width',
        'height': 'Height',
        'steps': 'Sampling Steps',
        'seed': 'Seed (-1 for random)',
        'text_scale': 'Text Guidance Scale',
        'audio_scale': 'Audio Guidance Scale',
        'fps': 'FPS',
        'frames': 'Clip Frames',
        'overlap': 'Overlap Window',
        'gpu_status': 'GPU Status',
        'offload': 'Release VRAM',
        'processing': 'Processing...',
        'result': 'Result',
        'download': 'Download',
        'memory_mode': 'Memory Mode',
        'teacache': 'TeaCache Threshold',
        'skip_steps': 'Skip Start Steps'
    },
    'zh-CN': {
        'title': 'StableAvatar',
        'subtitle': '无限长度音频驱动数字人视频生成',
        'upload_image': '上传图片',
        'upload_audio': '上传音频',
        'prompt': '提示词',
        'negative_prompt': '负面提示词',
        'generate': '生成视频',
        'parameters': '参数设置',
        'advanced': '高级设置',
        'width': '宽度',
        'height': '高度',
        'steps': '采样步数',
        'seed': '种子 (-1随机)',
        'text_scale': '文本引导强度',
        'audio_scale': '音频引导强度',
        'fps': '帧率',
        'frames': '片段帧数',
        'overlap': '重叠窗口',
        'gpu_status': 'GPU状态',
        'offload': '释放显存',
        'processing': '处理中...',
        'result': '生成结果',
        'download': '下载',
        'memory_mode': '显存模式',
        'teacache': 'TeaCache阈值',
        'skip_steps': '跳过起始步数'
    },
    'zh-TW': {
        'title': 'StableAvatar',
        'subtitle': '無限長度音頻驅動數字人視頻生成',
        'upload_image': '上傳圖片',
        'upload_audio': '上傳音頻',
        'prompt': '提示詞',
        'negative_prompt': '負面提示詞',
        'generate': '生成視頻',
        'parameters': '參數設置',
        'advanced': '高級設置',
        'width': '寬度',
        'height': '高度',
        'steps': '採樣步數',
        'seed': '種子 (-1隨機)',
        'text_scale': '文本引導強度',
        'audio_scale': '音頻引導強度',
        'fps': '幀率',
        'frames': '片段幀數',
        'overlap': '重疊窗口',
        'gpu_status': 'GPU狀態',
        'offload': '釋放顯存',
        'processing': '處理中...',
        'result': '生成結果',
        'download': '下載',
        'memory_mode': '顯存模式',
        'teacache': 'TeaCache閾值',
        'skip_steps': '跳過起始步數'
    },
    'ja': {
        'title': 'StableAvatar',
        'subtitle': '無限長音声駆動アバター動画生成',
        'upload_image': '画像をアップロード',
        'upload_audio': '音声をアップロード',
        'prompt': 'プロンプト',
        'negative_prompt': 'ネガティブプロンプト',
        'generate': '動画を生成',
        'parameters': 'パラメータ設定',
        'advanced': '詳細設定',
        'width': '幅',
        'height': '高さ',
        'steps': 'サンプリングステップ',
        'seed': 'シード (-1でランダム)',
        'text_scale': 'テキストガイダンス',
        'audio_scale': '音声ガイダンス',
        'fps': 'FPS',
        'frames': 'クリップフレーム',
        'overlap': 'オーバーラップ',
        'gpu_status': 'GPU状態',
        'offload': 'VRAM解放',
        'processing': '処理中...',
        'result': '結果',
        'download': 'ダウンロード',
        'memory_mode': 'メモリモード',
        'teacache': 'TeaCache閾値',
        'skip_steps': 'スキップステップ'
    }
}

@app.route('/health')
def health():
    """Health check endpoint
    ---
    tags: [System]
    responses:
      200:
        description: Service is healthy
    """
    return jsonify({'status': 'healthy', 'service': 'stableavatar'})

@app.route('/api/gpu/status')
def gpu_status():
    """Get GPU status
    ---
    tags: [GPU]
    responses:
      200:
        description: GPU status information
    """
    return jsonify(gpu_manager.get_status())

@app.route('/api/gpu/offload', methods=['POST'])
def gpu_offload():
    """Release GPU memory
    ---
    tags: [GPU]
    responses:
      200:
        description: GPU memory released
    """
    gpu_manager.force_offload()
    return jsonify({'status': 'success', 'message': 'GPU memory released'})

@app.route('/api/translations/<lang>')
def get_translations(lang):
    """Get UI translations
    ---
    tags: [System]
    parameters:
      - name: lang
        in: path
        type: string
        required: true
    responses:
      200:
        description: Translation strings
    """
    return jsonify(TRANSLATIONS.get(lang, TRANSLATIONS['en']))

@app.route('/api/generate', methods=['POST'])
def api_generate():
    """Generate avatar video
    ---
    tags: [Generation]
    consumes:
      - multipart/form-data
    parameters:
      - name: image
        in: formData
        type: file
        required: true
        description: Reference image
      - name: audio
        in: formData
        type: file
        required: true
        description: Driving audio
      - name: prompt
        in: formData
        type: string
        description: Text prompt
      - name: width
        in: formData
        type: integer
        default: 512
      - name: height
        in: formData
        type: integer
        default: 512
      - name: num_inference_steps
        in: formData
        type: integer
        default: 50
      - name: seed
        in: formData
        type: integer
        default: -1
      - name: text_guide_scale
        in: formData
        type: number
        default: 3.0
      - name: audio_guide_scale
        in: formData
        type: number
        default: 5.0
    responses:
      200:
        description: Task created
    """
    if 'image' not in request.files or 'audio' not in request.files:
        return jsonify({'error': 'image and audio files required'}), 400
    
    task_id = str(uuid.uuid4())
    task_dir = os.path.join(UPLOAD_DIR, task_id)
    os.makedirs(task_dir, exist_ok=True)
    
    image = request.files['image']
    audio = request.files['audio']
    image_path = os.path.join(task_dir, secure_filename(image.filename))
    audio_path = os.path.join(task_dir, secure_filename(audio.filename))
    image.save(image_path)
    audio.save(audio_path)
    
    params = {
        'prompt': request.form.get('prompt', ''),
        'negative_prompt': request.form.get('negative_prompt', ''),
        'width': int(request.form.get('width', 512)),
        'height': int(request.form.get('height', 512)),
        'num_inference_steps': int(request.form.get('num_inference_steps', 50)),
        'seed': int(request.form.get('seed', -1)),
        'text_guide_scale': float(request.form.get('text_guide_scale', 3.0)),
        'audio_guide_scale': float(request.form.get('audio_guide_scale', 5.0)),
        'guidance_scale': float(request.form.get('guidance_scale', 6.0)),
        'fps': int(request.form.get('fps', 25)),
        'clip_sample_n_frames': int(request.form.get('clip_sample_n_frames', 81)),
        'overlap_window_length': int(request.form.get('overlap_window_length', 5)),
        'teacache_threshold': float(request.form.get('teacache_threshold', 0)),
        'num_skip_start_steps': int(request.form.get('num_skip_start_steps', 5))
    }
    
    tasks[task_id] = {'status': 'processing', 'progress': 0, 'created': datetime.now().isoformat()}
    
    def run_task():
        try:
            pipeline = gpu_manager.get_pipeline(load_pipeline)
            output_dir = os.path.join(OUTPUT_DIR, task_id)
            video_path, seed = generate_video(
                pipeline, image_path, audio_path, output_dir=output_dir, **params
            )
            tasks[task_id].update({
                'status': 'completed',
                'progress': 100,
                'video_path': video_path,
                'seed': seed
            })
        except Exception as e:
            tasks[task_id].update({'status': 'failed', 'error': str(e)})
        finally:
            shutil.rmtree(task_dir, ignore_errors=True)
    
    threading.Thread(target=run_task, daemon=True).start()
    return jsonify({'task_id': task_id, 'status': 'processing'})

@app.route('/api/status/<task_id>')
def task_status(task_id):
    """Get task status
    ---
    tags: [Generation]
    parameters:
      - name: task_id
        in: path
        type: string
        required: true
    responses:
      200:
        description: Task status
    """
    if task_id not in tasks:
        return jsonify({'error': 'Task not found'}), 404
    return jsonify(tasks[task_id])

@app.route('/api/download/<task_id>')
def download_video(task_id):
    """Download generated video
    ---
    tags: [Generation]
    parameters:
      - name: task_id
        in: path
        type: string
        required: true
    responses:
      200:
        description: Video file
    """
    if task_id not in tasks or tasks[task_id].get('status') != 'completed':
        return jsonify({'error': 'Video not ready'}), 404
    return send_file(tasks[task_id]['video_path'], as_attachment=True)

@app.route('/docs')
def swagger_docs():
    return app.send_static_file('swagger.html') if os.path.exists('static/swagger.html') else ('', 302, {'Location': '/apidocs'})

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('static', path)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8400))
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)
