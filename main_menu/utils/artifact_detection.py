import cv2
import numpy as np
from scipy.stats import entropy
from typing import Dict, Any, Tuple

def detect_blur(image: np.ndarray) -> float:
    """
    Detects blur using the Variance of Laplacian method.
    Returns the variance value. Lower values indicate more blur.
    Typical threshold: < 100 is often considered blurry.
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    return cv2.Laplacian(gray, cv2.CV_64F).var()

def detect_noise(image: np.ndarray) -> float:
    """
    Estimates noise in the image.
    Uses the standard deviation of the difference between the image and its median-filtered version.
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    
    # Median blur to remove noise
    denoised = cv2.medianBlur(gray, 3)
    
    # Noise is the difference
    noise = cv2.absdiff(gray, denoised)
    return np.mean(noise)

def detect_blockiness(image: np.ndarray) -> float:
    """
    Detects macroblocking (compression artifacts) by looking for periodicity in gradients.
    This is a simplified version checking for excess gradients at 8x8 boundaries.
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    
    h, w = gray.shape
    if h < 16 or w < 16:
        return 0.0

    # Calculate horizontal and vertical gradients
    dx = cv2.Sobel(gray, cv2.CV_16S, 1, 0)
    dy = cv2.Sobel(gray, cv2.CV_16S, 0, 1)
    
    abs_dx = np.abs(dx)
    abs_dy = np.abs(dy)
    
    # Check horizontal boundaries every 8 pixels
    h_boundaries = abs_dx[:, 7::8]
    h_non_boundaries = abs_dx[:, 3::8]
    
    # Check vertical boundaries every 8 pixels
    v_boundaries = abs_dy[7::8, :]
    v_non_boundaries = abs_dy[3::8, :]
    
    blockiness_h = np.mean(h_boundaries) / (np.mean(h_non_boundaries) + 1e-6)
    blockiness_v = np.mean(v_boundaries) / (np.mean(v_non_boundaries) + 1e-6)
    
    return (blockiness_h + blockiness_v) / 2.0

def detect_corruption(image: np.ndarray) -> Dict[str, Any]:
    """
    Detects various forms of image corruption.
    - Stuck/Frozen lines (top/bottom)
    - Solid color bands
    - Low entropy regions
    """
    h, w = image.shape[:2]
    results = {
        "is_corrupted": False,
        "types": []
    }
    
    if h < 20:
        return results

    # 1. Check for stuck lines (top and bottom)
    num_rows = 10
    tolerance = 5
    
    top = image[0:num_rows, :].astype(np.int16)
    below_top = image[num_rows:2*num_rows, :].astype(np.int16)
    if np.all(np.abs(top - below_top) <= tolerance):
        results["is_corrupted"] = True
        results["types"].append("stuck_top_rows")
        
    bottom = image[h-num_rows:h, :].astype(np.int16)
    above_bottom = image[h-2*num_rows:h-num_rows, :].astype(np.int16)
    if np.all(np.abs(bottom - above_bottom) <= tolerance):
        results["is_corrupted"] = True
        results["types"].append("stuck_bottom_rows")

    # 2. Check for solid color blocks/bands (common in digital glitches)
    # We check if large chunks of the image have very low variance
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    
    # Divide into blocks and check variance
    grid_h, grid_w = 4, 4
    bh, bw = h // grid_h, w // grid_w
    
    low_var_count = 0
    for i in range(grid_h):
        for j in range(grid_w):
            block = gray[i*bh:(i+1)*bh, j*bw:(j+1)*bw]
            if np.std(block) < 0.5: # Extremely low variance
                low_var_count += 1
                
    if low_var_count >= 4: # If 25% of the image is perfectly flat
        results["is_corrupted"] = True
        results["types"].append("large_flat_areas")

    return results

def analyze_artifacts(image: np.ndarray) -> Dict[str, Any]:
    """
    Performs a full suite of artifact detection.
    """
    corruption = detect_corruption(image)
    
    return {
        "blur_score": detect_blur(image),
        "noise_level": detect_noise(image),
        "blockiness": detect_blockiness(image),
        "corruption": corruption
    }
