#!/bin/bash
# Chạy Ollama với cấu hình tiết kiệm RAM cho máy 8GB.
# Dùng: chmod +x start_ollama_8gb.sh && ./start_ollama_8gb.sh  (để cửa sổ Terminal này mở)
brew services stop ollama >/dev/null 2>&1
pkill -f "ollama serve" >/dev/null 2>&1
sleep 1
export OLLAMA_FLASH_ATTENTION=1      # giảm RAM cho ngữ cảnh
export OLLAMA_KV_CACHE_TYPE=q8_0     # nén bộ nhớ đệm còn khoảng một nửa
export OLLAMA_MAX_LOADED_MODELS=1    # chỉ giữ 1 model trong RAM
export OLLAMA_NUM_PARALLEL=1         # không xử lý song song
echo "🚀 Ollama chế độ 8GB đang chạy. Mở Terminal khác để chạy python main.py run"
exec ollama serve
