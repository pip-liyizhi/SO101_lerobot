import torch
import sys
from transformers import PaliGemmaForConditionalGeneration

model_path = "/home/leaprobotics002/project/lerobot_upstream_ws/pi05/base"
try:
    model = PaliGemmaForConditionalGeneration.from_pretrained(
        model_path, 
        torch_dtype=torch.bfloat16, 
        device_map="cpu" # Load on CPU to check dtypes
    )
    print("Model loaded.")
    
    # Check vision tower dtypes
    vision = model.vision_tower.vision_model
    print(f"Vision Embeddings dtype: {vision.embeddings.patch_embedding.weight.dtype}")
    
    # Check encoder layer norm
    if hasattr(vision.encoder.layers[0], "layer_norm1"):
        ln1 = vision.encoder.layers[0].layer_norm1
        print(f"Encoder Layer 0 LN1 weight dtype: {ln1.weight.dtype}")
    else:
        print("Could not find layer_norm1 in encoder layer 0")
        
except Exception as e:
    print(f"Error loading model: {e}")
