import cv2
import numpy as np
import os

def find_squares(image_path):
    if not os.path.exists(image_path):
        print(f"Error: File {image_path} not found.")
        return

    # Read the image
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not read image {image_path}.")
        return

    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Apply Canny edge detection
    # Using some standard thresholds, can be adjusted if needed
    t_lower = 10
    t_upper = 5000
    aperture_size = 7 
    L2Gradient = True
    edges = cv2.Canny(gray, t_lower, t_upper,
                 apertureSize = aperture_size, 
                 L2gradient = L2Gradient)

    # Find contours
    contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    cv2.imwrite("/tmp/edges_output.jpg", edges)  # Save edges image for debugging
    cv2.imwrite("/tmp/contours_output.jpg", _)  # Save original image for debugging
    squares = []
    for cnt in contours:
        # Approximate the contour
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.04 * peri, True)

        # A square should have 4 vertices
        if len(approx) == 4:
            # Get bounding box
            x, y, w, h = cv2.boundingRect(approx)
            
            # Check if dimensions are close to 16x16
            # Allowing a small tolerance (e.g., +/- 2 pixels)
            if 14 <= w <= 18 and 14 <= h <= 18:
                # Calculate aspect ratio
                aspect_ratio = float(w) / h
                if 0.8 <= aspect_ratio <= 1.2:
                    squares.append((x, y, w, h))
    for square in squares:
        x, y, w, h = square
        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)  # Draw rectangle on original image
    cv2.imwrite("/tmp/squares_output.jpg", img)  # Save image with detected squares for debugging
    print(f"Found {len(squares)} squares of approximately 16x16 pixels.")
    for i, (x, y, w, h) in enumerate(squares):
        print(f"Square {i+1}: x={x}, y={y}, width={w}, height={h}")

if __name__ == "__main__":
    path = "/home/checkit/camera_checker/media/logs/2026/01/21/144-15:12:24.jpg"
    find_squares(path)
