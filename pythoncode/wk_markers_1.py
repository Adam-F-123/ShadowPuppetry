"""Custom marker arrays exported by aruco_viewer.py."""
import numpy as np

marker1 = np.array(
    [
        [0, 0, 1, 0, 0],
        [0, 1, 0, 1, 0],
        [1, 0, 1, 0, 1],
        [1, 0, 1, 0, 1],
        [0, 1, 0, 1, 0],
    ],
    dtype=np.uint8,
)

marker2 = np.array(
    [
        [0, 0, 1, 1, 0],
        [0, 0, 1, 0, 0],
        [1, 1, 1, 1, 1],
        [0, 0, 1, 0, 0],
        [0, 1, 0, 1, 0],
    ],
    dtype=np.uint8,
)

marker3 = np.array(
    [
        [1, 0, 1, 0, 1],
        [0, 1, 1, 1, 0],
        [1, 1, 0, 1, 1],
        [0, 1, 1, 1, 0],
        [1, 0, 1, 0, 1],
    ],
    dtype=np.uint8,
)

marker4 = np.array(
    [
        [0, 1, 0, 1, 0],
        [1, 0, 0, 0, 1],
        [0, 0, 1, 0, 0],
        [1, 0, 0, 0, 1],
        [0, 1, 0, 1, 0],
    ],
    dtype=np.uint8,
)

custom_markers = {
    'marker1': marker1,
    'marker2': marker2,
    'marker3': marker3,
    'marker4': marker4,
}
