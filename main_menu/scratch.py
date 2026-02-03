import cv2
import numpy as np
import os
from scipy.stats import entropy
from typing import Tuple
import matplotlib.pyplot as plt

# img = cv2.imread('/home/checkit/camera_checker/media/logs/2026/01/21/144-15:12:24.jpg')

def check_for_corruption_in_image(image, num_rows_to_check=10, tolerance=80):
    height, width = image.shape[:2]
    checks = []

    if height >= 2 * num_rows_to_check:
        top = image[0:num_rows_to_check, :]
        below_top = image[num_rows_to_check:2 * num_rows_to_check, :]
        checks.append(np.all(np.abs(top.astype(int) - below_top.astype(int)) <= tolerance))
        # print(checks)
        bottom = image[height - num_rows_to_check:height, :]
        above_bottom = image[height - 2 * num_rows_to_check:height - num_rows_to_check, :]
        checks.append(np.all(np.abs(bottom.astype(int) - above_bottom.astype(int)) <= tolerance))
        # print(checks)

    # last_rows = image[height - num_rows_to_check:height, :]
    # rows_above = image[height - 2 * num_rows_to_check:height - num_rows_to_check, :]

    # # Calculate absolute difference between pixel values
    # diff = np.abs(last_rows.astype(int) - rows_above.astype(int))

    # return np.all(diff <= tolerance)
    # print(checks)
    return any(checks)


# print(check_for_corruption_in_image(img))


def detect_top_corruption(image_path: str, top_pct: float = 0.25, mid_pct: float = 0.35) -> Tuple[bool, float]:
    """
    Detects top-band corruption like blocky stripes in casino CCTV frames.
    
    Args:
        image_path: Path to JPEG frame
        top_pct: Fraction of image height to check as top band
        mid_pct: Fraction of image height for reference normal region
    
    Returns:
        (is_corrupted: bool, corrupt_height_pct: float)
    """
    # Load as grayscale
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return False, 0.0
    
    h, w = img.shape
    
    # Define regions
    top_h = int(h * top_pct)
    mid_start = int(h * (1 - mid_pct - top_pct / 2))
    mid_end = int(h * (1 - top_pct / 2))
    
    top_region = img[:top_h, :]
    mid_region = img[mid_start:mid_end, :]
    
    # Compute stats
    top_mean, top_std = np.mean(top_region), np.std(top_region)
    mid_mean, mid_std = np.mean(mid_region), np.std(mid_region)
    
    # Edge density (Canny edges)
    top_edges = cv2.Canny(top_region, 50, 150)
    mid_edges = cv2.Canny(mid_region, 50, 150)
    top_edge_density = np.mean(top_edges) / 255
    mid_edge_density = np.mean(mid_edges) / 255
    
    # Histogram divergence (simplified KL-like)
    top_hist = cv2.calcHist([top_region], [0], None, [256], [0, 256])
    mid_hist = cv2.calcHist([mid_region], [0], None, [256], [0, 256])
    top_hist_flat = top_hist.flatten() + 1e-10  # Avoid log(0)
    mid_hist_flat = mid_hist.flatten() + 1e-10
    hist_div = entropy(top_hist_flat, mid_hist_flat)
    
    # Thresholds (tune from your good/bad frames)
    mean_diff_thresh = 10
    std_diff_thresh = 18
    edge_ratio_thresh = 0.25
    hist_div_thresh = 0.25
    
    is_corrupt = (
        abs(top_mean - mid_mean) > mean_diff_thresh or
        abs(top_std - mid_std) > std_diff_thresh or
        (top_edge_density / max(mid_edge_density, 0.01)) < edge_ratio_thresh or
        hist_div > hist_div_thresh
    )
    
    corrupt_height = top_pct if is_corrupt else 0.0
    
    print(f"Top: μ={top_mean:.1f} σ={top_std:.1f} edges={top_edge_density:.3f} | "
          f"Mid: μ={mid_mean:.1f} σ={mid_std:.1f} edges={mid_edge_density:.3f} | "
          f"KL-div={hist_div:.3f}")
    
    return is_corrupt, corrupt_height

# Test
if __name__ == "__main__":
    files = os.listdir("/home/checkit/camera_checker/media/logs/2026/01/21/")
    for file in files:
        path = f"/home/checkit/camera_checker/media/logs/2026/01/21/{file}"
        # corrupt, height = detect_top_corruption(path)
        img = cv2.imread(path)
        width, height = img.shape[1], img.shape[0]
        corrupt = check_for_corruption_in_image(img, num_rows_to_check=20, tolerance=80)
        if corrupt:
            print(f"File: {file} | CORRUPTED: {corrupt}")
            cv2.imwrite(f"/home/checkit/camera_checker/media/corrupted_logs/{file}", cv2.imread(path))
            cv2.imshow("Corrupted Image", img)
            cv2.waitKey(0)
    # corrupt, height = detect_top_corruption("/home/checkit/camera_checker/media/logs/2026/01/21/144-15:12:24.jpg")
    # print(f"CORRUPTED: {corrupt} | Height: {height*100:.1f}%")