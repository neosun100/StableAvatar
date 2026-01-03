"""
StableAvatar GPU Manager - Shared GPU resource management
"""
import torch
import threading
import time
import gc
import os

class GPUManager:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._model = None
        self._pipeline = None
        self._last_used = 0
        self._idle_timeout = int(os.environ.get('GPU_IDLE_TIMEOUT', 300))
        self._model_lock = threading.Lock()
        self._loading = False
        
        # Start idle checker
        self._checker_thread = threading.Thread(target=self._idle_checker, daemon=True)
        self._checker_thread.start()
    
    def _idle_checker(self):
        while True:
            time.sleep(60)
            with self._model_lock:
                if self._pipeline and (time.time() - self._last_used > self._idle_timeout):
                    print(f"[GPUManager] Idle timeout ({self._idle_timeout}s), offloading...")
                    self._offload_internal()
    
    def _offload_internal(self):
        if self._pipeline:
            del self._pipeline
            self._pipeline = None
        if self._model:
            del self._model
            self._model = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
    
    def get_pipeline(self, load_func):
        with self._model_lock:
            self._last_used = time.time()
            if self._pipeline is None:
                self._loading = True
                try:
                    self._pipeline = load_func()
                finally:
                    self._loading = False
            return self._pipeline
    
    def force_offload(self):
        with self._model_lock:
            self._offload_internal()
            return True
    
    def get_status(self):
        gpu_info = {}
        if torch.cuda.is_available():
            gpu_info = {
                'device': torch.cuda.get_device_name(0),
                'memory_allocated': f"{torch.cuda.memory_allocated(0) / 1024**3:.2f} GB",
                'memory_reserved': f"{torch.cuda.memory_reserved(0) / 1024**3:.2f} GB",
                'memory_total': f"{torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB"
            }
        return {
            'model_loaded': self._pipeline is not None,
            'loading': self._loading,
            'last_used': self._last_used,
            'idle_timeout': self._idle_timeout,
            'gpu': gpu_info
        }

gpu_manager = GPUManager()
