import torch

def get_device():
    # CUDA (NVIDIA)
    if torch.cuda.is_available():
        return torch.device("cuda")

    # DirectML (AMD / Intel / Surface)
    try:
        import torch_directml
        return torch_directml.device()
    except Exception:
        pass

    # CPU fallback
    return torch.device("cpu")
