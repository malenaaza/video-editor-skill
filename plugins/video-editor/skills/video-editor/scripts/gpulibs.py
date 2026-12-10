"""Make Whisper (faster-whisper / CTranslate2) find NVIDIA's CUDA libraries, and tell whether it can really use the GPU.

setup.md installs the CUDA 12 and cuDNN 9 libraries with pip (nvidia-cublas-cu12, nvidia-cudnn-cu12), into
site-packages/nvidia/<name>/bin (Windows) or lib (Linux). Neither system looks there by itself, so CTranslate2 saw the
card but failed on the first transcription with "Library cublas64_12.dll is not found or cannot be loaded" (found on
an RTX 5060 Ti on Windows 11). prepare() puts those folders on the search path and loads the two libraries, before
faster_whisper is imported; cuda_ready() says whether that worked, so a transcription that would fail on the GPU runs
on the CPU instead.

  python -I gpulibs.py      prints "devices <n> libraries <ok|missing: ...>" (detect_setup.py --speech-python runs it)
"""
import ctypes
import glob
import os
import sys

WINDOWS = sys.platform == "win32"
NEEDED = (["cublas64_12.dll", "cudnn64_9.dll"] if WINDOWS
          else ["libcublas.so.12", "libcudnn.so.9"] if sys.platform.startswith("linux") else [])
_state = {}


def _pip_folders():
    """The bin (Windows) or lib (Linux) folders of the nvidia-* pip packages, if they are installed."""
    try:
        import nvidia  # a namespace package, made by nvidia-cublas-cu12 and nvidia-cudnn-cu12
    except ImportError:
        return []
    found = []
    for root in getattr(nvidia, "__path__", []):
        found += [d for d in glob.glob(os.path.join(root, "*", "bin" if WINDOWS else "lib")) if os.path.isdir(d)]
    return found


def prepare():
    """Put the pip CUDA folders on the search path and load the libraries Whisper needs. Returns the missing ones."""
    if "missing" in _state:
        return _state["missing"]
    folders = _pip_folders()
    if WINDOWS and folders:
        # cuDNN loads its parts by name later, so the folders go on PATH too, not only add_dll_directory
        os.environ["PATH"] = os.pathsep.join(folders + [os.environ.get("PATH", "")])
        for d in folders:
            os.add_dll_directory(d)
    missing = []
    for name in NEEDED:
        paths = [os.path.join(d, name) for d in folders if os.path.exists(os.path.join(d, name))]
        for target in paths + [name]:          # the pip copy first, then one already on the system's path
            try:
                ctypes.CDLL(target)
                break
            except OSError:
                continue
        else:
            missing.append(name)
    _state["missing"] = missing
    return missing


def devices():
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count()
    except Exception:
        return 0


def cuda_ready():
    """True when there is an NVIDIA GPU and the CUDA libraries load: then Whisper can run on it."""
    return devices() > 0 and not prepare()


if __name__ == "__main__":
    missing = prepare()
    print(f"devices {devices()} libraries {'ok' if not missing else 'missing: ' + ', '.join(missing)}")
