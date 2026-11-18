"""Custom marker arrays exported by aruco_viewer.py."""
import numpy as np
import cv2

# Tree of Life
marker0 = np.array(
    [
        [0, 0, 1, 0, 0],
        [0, 1, 0, 1, 0],
        [1, 0, 1, 0, 1],
        [1, 0, 1, 0, 1],
        [0, 1, 0, 1, 0],
    ],
    dtype=np.uint8,
)

# Player
marker1 = np.array(
    [
        [0, 0, 1, 1, 0],
        [0, 0, 1, 0, 0],
        [1, 1, 1, 1, 1],
        [0, 0, 1, 0, 0],
        [0, 1, 0, 1, 0],
    ],
    dtype=np.uint8,
)

# Top Left Frame
marker2 = np.array(
    [
        [1, 0, 1, 0, 1],
        [0, 1, 1, 1, 0],
        [1, 1, 0, 1, 1],
        [0, 1, 1, 1, 0],
        [1, 0, 1, 0, 1],
    ],
    dtype=np.uint8,
)

# Bottom Right Frame
marker3 = np.array( 
    [
        [0, 1, 0, 1, 0],
        [1, 0, 0, 0, 1],
        [0, 0, 1, 0, 0],
        [1, 0, 0, 0, 1],
        [0, 1, 0, 1, 0],
    ],
    dtype=np.uint8,
)

markers = [
    ("tree of life", marker0),   # OpenCV ID 0
    ("player", marker1),  # OpenCV ID 1
    ("frame top left", marker2),        # OpenCV ID 2
    ("frame bottom right", marker3),        # OpenCV ID 3
]

# Convert the marker bit grids into an OpenCV dictionary.

bytes_list = np.concatenate([
    cv2.aruco.Dictionary.getByteListFromBits(bits)
    for names, bits in markers
], axis=0)

marker_size = 5
wk_marker_dictionary = cv2.aruco.Dictionary(
    bytes_list,
    marker_size,
    0,  # Start with no bit-error correction.
)

# Builds a dictionary linking IDs to names 
id_to_name = {marker_id: name for marker_id, (name, bits) in enumerate(markers)}
