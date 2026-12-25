"""Downloads the search, listening and speaking models. Runs once, while the Docker image is built."""

import os
from pathlib import Path
from urllib.request import urlretrieve

from fastembed import TextEmbedding
from huggingface_hub import snapshot_download

folder = Path(os.environ["MODEL_DIR"])
folder.mkdir(parents=True, exist_ok=True)

TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir=str(folder))
snapshot_download("Systran/faster-whisper-small.en", local_dir=folder / "whisper")

voice = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx"
urlretrieve(voice, folder / "en_US-ljspeech-medium.onnx")
urlretrieve(voice + ".json", folder / "en_US-ljspeech-medium.onnx.json")
