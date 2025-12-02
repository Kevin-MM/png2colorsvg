from typing import Tuple
import numpy as np
import cv2


def quantize(
    image: np.ndarray, qty_output_colors: int
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Reduce the number of colors in an image using k-means clustering.

    Args:
        image: Input image as a NumPy array in BGR format.
        qty_output_colors: Number of colors to reduce the image to.

    Returns:
        A tuple containing:
            - quantized: The reconstructed image with reduced colors.
            - labels: Flattened array of cluster labels for each pixel.
            - centers: Array of color centers (representative colors) in BGR format.
    """
    z = image.reshape((-1, 3))
    z = np.float32(z)

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 1.0)
    _, labels, centers = cv2.kmeans(
        z, qty_output_colors, None, criteria, 100, cv2.KMEANS_PP_CENTERS
    )

    centers = np.uint8(centers)
    labels = labels.flatten()

    quantized = centers[labels].reshape(image.shape)

    return quantized, labels, centers
