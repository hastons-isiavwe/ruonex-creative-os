from pathlib import Path
import urllib.request

MDX_URL = "https://huggingface.co/onnx-community/uvr-mdx/resolve/main/mdx_vocals.th"
MODEL_PATH = Path("models/mdx_vocals.th")

def download_mdx_model() -> Path:
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

    # If file exists and is >10MB, assume valid
    if MODEL_PATH.exists() and MODEL_PATH.stat().st_size > 10_000_000:
        print(f"MDX model already exists: {MODEL_PATH}")
        return MODEL_PATH

    print("Downloading MDX model...")
    urllib.request.urlretrieve(MDX_URL, MODEL_PATH)

    # Validate download
    if not MODEL_PATH.exists() or MODEL_PATH.stat().st_size < 10_000_000:
        raise RuntimeError("MDX model download failed or file is too small.")

    print(f"Downloaded MDX model to: {MODEL_PATH}")
    return MODEL_PATH
