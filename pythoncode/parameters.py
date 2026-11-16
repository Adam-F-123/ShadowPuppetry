import cv2
import numpy as np

DICTIONARY_ID = cv2.aruco.DICT_6X6_250


# CUSTOM MARKERS
marker1 = np.array([
    [1, 0, 1, 1, 1],
    [0, 0, 0, 1, 0],
    [1, 1, 0, 0, 1],
    [1, 0, 0, 0, 0],
    [0, 1, 0, 1, 1],
], dtype=np.uint8)

marker2 = np.array([
    [1, 1, 0, 0, 1],
    [0, 1, 1, 0, 0],
    [1, 0, 1, 0, 1],
    [0, 1, 1, 0, 0],
    [0, 0, 1, 1, 0],
], dtype=np.uint8)

marker3 = np.array([
    [0, 0, 0, 0, 0],
    [0, 1, 0, 1, 0],
    [0, 0, 0, 0, 1],
    [0, 0, 1, 0, 0],
    [0, 0, 0, 1, 1],
], dtype=np.uint8)

# These names map to OpenCV IDs in insertion order:
# marker1 -> ID 0, marker2 -> ID 1, marker3 -> ID 2.
custom_markers = {
    "marker1": marker1,
    "marker2": marker2,
    "marker3": marker3,
}

# Convert each 5x5 bit grid into OpenCV's dictionary encoding.
encoded_rows = [
    cv2.aruco.Dictionary.getByteListFromBits(bits)
    for bits in custom_markers.values()
]
bytes_list = np.concatenate(encoded_rows, axis=0)

# This set has a minimum rotational Hamming distance of 8,
# so it can correct up to 3 bit errors.
marker_size = 5
max_correction_bits = 3

custom_dictionary = cv2.aruco.Dictionary(
    bytes_list,
    marker_size,
    max_correction_bits
)

# Generate the image for marker1 (ID 0).
tag_image = cv2.aruco.generateImageMarker(
    custom_dictionary,
    0,
    840
)

# Use this detector in your camera loop.
detector = cv2.aruco.ArucoDetector(
    custom_dictionary,
    cv2.aruco.DetectorParameters()
)

# For each camera frame:
# corners, ids, rejected = detector.detectMarkers(frame)