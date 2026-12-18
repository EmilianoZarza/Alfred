#!/usr/bin/env python3
"""Download and setup Voice ID model (WeSpeaker ResNet34)."""
import argparse
import os
import shutil
import sys
from pathlib import Path
from urllib.request import urlretrieve

try:
    from huggingface_hub import hf_hub_download
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False


MODEL_REPO = "Wespeaker/wespeaker-voxceleb-resnet34-LM"
MODEL_FILENAME = "voxceleb_resnet34_LM.onnx"
MODEL_URL = f"https://huggingface.co/{MODEL_REPO}/resolve/main/{MODEL_FILENAME}"


def get_model_dir() -> Path:
    """Get the models directory for Alfred."""
    # Check for ALFRED_DATA_DIR env var
    data_dir = os.environ.get("ALFRED_DATA_DIR")
    if data_dir:
        return Path(data_dir) / "models" / "wespeaker"
    
    # Default to ~/.alfred/models/wespeaker
    home = Path.home()
    return home / ".alfred" / "models" / "wespeaker"


def download_with_hf_hub(model_dir: Path) -> Path:
    """Download using huggingface_hub (preferred)."""
    print(f"Descargando modelo desde Hugging Face Hub: {MODEL_REPO}")
    model_path = hf_hub_download(
        repo_id=MODEL_REPO,
        filename=MODEL_FILENAME,
        local_dir=str(model_dir),
        local_dir_use_symlinks=False,
    )
    return Path(model_path)


def download_with_urllib(model_dir: Path) -> Path:
    """Download using urllib (fallback)."""
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / MODEL_FILENAME
    
    if model_path.exists():
        print(f"Modelo ya existe en {model_path}")
        return model_path
    
    print(f"Descargando modelo desde: {MODEL_URL}")
    print(f"Destino: {model_path}")
    
    def progress_hook(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            percent = min(100, downloaded * 100 // total_size)
            mb_downloaded = downloaded / (1024 * 1024)
            mb_total = total_size / (1024 * 1024)
            print(f"\rProgreso: {percent}% ({mb_downloaded:.1f}/{mb_total:.1f} MB)", end="", flush=True)
    
    try:
        urlretrieve(MODEL_URL, str(model_path), reporthook=progress_hook)
        print()  # New line after progress
        print(f"[OK] Modelo descargado: {model_path}")
        return model_path
    except Exception as e:
        if model_path.exists():
            model_path.unlink()
        raise RuntimeError(f"Error descargando modelo: {e}")


def verify_model(model_path: Path) -> bool:
    """Verify the model file is valid."""
    if not model_path.exists():
        return False
    
    # Check file size (should be ~50MB for ResNet34 ONNX)
    size_mb = model_path.stat().st_size / (1024 * 1024)
    if size_mb < 10:
        print(f"[WARN] Archivo demasiado pequeño ({size_mb:.1f} MB), posible descarga incompleta")
        return False
    
    print(f"[OK] Modelo verificado: {size_mb:.1f} MB")
    return True


def main():
    parser = argparse.ArgumentParser(description="Descargar modelo Voice ID (WeSpeaker ResNet34) para Alfred")
    parser.add_argument("--dir", type=Path, help="Directorio de destino (default: ~/.alfred/models/wespeaker)")
    parser.add_argument("--force", action="store_true", help="Forzar re-descarga aunque exista")
    args = parser.parse_args()
    
    model_dir = (args.dir or get_model_dir()).expanduser()
    model_path = model_dir / MODEL_FILENAME
    
    if model_path.exists() and not args.force:
        print(f"Modelo ya existe en {model_path}")
        if verify_model(model_path):
            print("[OK] Modelo valido, no se requiere descarga")
            return 0
        else:
            print("[WARN] Modelo existente invalido, re-descargando...")
    
    print(f"Directorio de modelos: {model_dir}")
    model_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        if HF_AVAILABLE:
            download_with_hf_hub(model_dir)
        else:
            print("huggingface_hub no disponible, usando descarga directa...")
            download_with_urllib(model_dir)
        
        if verify_model(model_path):
            print("\n[OK] Voice ID model listo para usar")
            print(f"   Ruta: {model_path}")
            print(f"\nAnade a tu .env:")
            print(f"   VOICE_ID_MODEL_PATH={model_path}")
            return 0
        else:
            print("\n[ERROR] Modelo descargado pero verificacion fallo")
            return 1
            
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())