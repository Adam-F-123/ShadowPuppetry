from generate_dict import dictionary as dict

import cv2
import numpy as np
import parameters as param
import wk_markers_1 as mrk 
import udp_packaging as udp


# Choose the dictionary of marker patterns to search for.
# The camera detector and the printed markers must use the same dictionary.
# DICT_6X6_250 means 6-by-6-bit patterns, with up to 250 different IDs.
DICTIONARY_ID = param.DICTIONARY_ID

# Build the dictionary object used by OpenCV's detector.
dictionary = mrk.wk_marker_dictionary
# dictionary = cv2.aruco.getPredefinedDictionary(DICTIONARY_ID)
print(dictionary)

# Create the detector's settings object.
# The default settings are a good starting point; they can be tuned later.
detector_parameters = cv2.aruco.DetectorParameters()

# Specifc parameters (a few of many)
detector_parameters.adaptiveThreshWinSizeMin = 3
detector_parameters.adaptiveThreshWinSizeMax = 31
detector_parameters.adaptiveThreshWinSizeStep = 4

# Create the detector object. It will use the dictionary and settings above
# each time it searches a camera image for markers.
detector = cv2.aruco.ArucoDetector(dictionary, detector_parameters)


# Camera calibration data: REPLACE THESE PLACEHOLDERS with your results.
# TODO: automatically calibrate relative to screen tags?
# The camera matrix describes the camera's focal lengths and optical center.
# It must match the resolution of the frames received from the camera.
camera_matrix = np.array([
    [800.0,   0.0, 320.0],  # fx, 0, cx
    [  0.0, 800.0, 240.0],  # 0, fy, cy
    [  0.0,   0.0,   1.0]   # 0,  0,  1
], dtype=np.float64)

# Distortion coefficients describe lens distortion measured during
# calibration. Replace these zeros with your calibration results too.
# A zero vector is only appropriate if your calibration indicates that
# distortion is negligible.
distortion_coefficients = np.zeros((5, 1), dtype=np.float64)


# Set the marker's physical side length. Measure the black square from
# corner to corner, excluding the surrounding white paper or margin.
# Because this value is in meters, the estimated translations will be meters.
marker_length = 0.05  # 5 cm = 0.05 m


# Select a camera device. 0 is often the built-in camera; an external USB
# camera may be 1 or another number. The index depends on your computer.
camera_index = 0
camera = cv2.VideoCapture(camera_index)

# Stop with a clear error if OpenCV couldn't open that camera index.
if not camera.isOpened():
    raise RuntimeError(
        f"Could not open camera at index {camera_index}. "
        "Try a different index, such as 0 or 2."
    )


# Define the marker's four corners in its own 3D coordinate frame.
# All four points lie in the marker's flat z=0 plane, centered at the origin.
#
# This ordering corresponds to OpenCV's detected corner order:
# top-left, top-right, bottom-right, bottom-left in the marker's own frame.
half_marker_length = marker_length / 2.0
marker_object_points = np.array([
    [-half_marker_length,  half_marker_length, 0.0],
    [ half_marker_length,  half_marker_length, 0.0],
    [ half_marker_length, -half_marker_length, 0.0],
    [-half_marker_length, -half_marker_length, 0.0]
], dtype=np.float32)


try:
    # Keep processing camera frames until the user presses q or Esc.

    # Initialize Held Positions (Approximate positions)
    holdvalue_topleft = -500, 250, 0
    holdvalue_bottomright = 500, -250, 0
    holdvalue_player= 0, 0, 0

    while True:
        # Read one frame from the camera.
        # success is True if a frame was received; frame is the image itself.
        success, frame = camera.read()

        # Stop if the camera failed to provide a frame.
        if not success:
            print("Could not read a frame from the camera.")
            break

        # Detect markers in this frame.
        # corners contains four pixel coordinates per detected marker.
        # ids contains the matching dictionary ID for each marker.
        # rejected_candidates contains square shapes that didn't decode
        # as valid markers; we don't need it for the basic example.
        corners, ids, rejected_candidates = detector.detectMarkers(frame)

        print(f'corners: {corners}')

       
        # Draw over a copy so the original camera frame remains unchanged.
        display_frame = frame.copy()

        # if rejected_candidates:
        #     cv2.aruco.drawDetectedMarkers(
        #     display_frame, rejected_candidates, borderColor=(0, 0, 255))
        

        # If ids is None, no valid marker was detected in this frame.
        if ids is not None:
            print(f'Number of ids: {len(ids)}')

            # Draw green outlines and marker IDs on the displayed image.
            cv2.aruco.drawDetectedMarkers(display_frame, corners, ids)

            # Process each detected marker. corners and ids use the same order,
            # so marker_corners belongs to marker_id.
            for marker_corners, marker_id in zip(corners, ids.flatten()):
                # Reshape the four detected pixel coordinates to a 4-by-2
                # array: [[x0, y0], [x1, y1], [x2, y2], [x3, y3]].
                image_points = marker_corners.reshape(4, 2).astype(np.float32)

                # Estimate the marker's pose relative to the camera.
                # solvePnP matches the known 3D marker corners above to the
                # four 2D pixel corners found in this frame.
                #
                # found: whether a solution was found
                # rotation_vector: marker orientation relative to the camera
                # translation_vector: marker position relative to the camera
                found, rotation_vector, translation_vector = cv2.solvePnP(
                    marker_object_points,
                    image_points,
                    camera_matrix,
                    distortion_coefficients,
                    flags=cv2.SOLVEPNP_IPPE_SQUARE
                )

                # Only use the pose if solvePnP returned a solution.
                if found:
                    # Draw the marker's x, y, and z coordinate axes.
                    # Their displayed length is half the marker's side length.
                    cv2.drawFrameAxes(
                        display_frame,
                        camera_matrix,
                        distortion_coefficients,
                        rotation_vector,
                        translation_vector,
                        marker_length * 0.5
                    )

                    # Print the marker's 3D position in the camera coordinate
                    # frame. Since marker_length is in meters, these values
                    # are in meters too.
                    x, y, z = translation_vector.flatten()

                    # Extract Rotation
                    if marker_id == 1: # For player character
                        rot = udp.camera_plane_rotation(marker_corners)
                    else: # for any other marker
                        rot = None

                    # Location Remapping, includign using previous values if you can't see one.
                    if marker_id == 1: # Player
                        holdvalue_player = x, y, z
                    elif marker_id == 2: # top left
                        holdvalue_topleft = x, y, z
                    elif marker_id == 3: # bottom right
                        holdvalue_bottomright = x, y, z

                    x_percent, y_percent, z_player = udp.location_remapping(holdvalue_player, holdvalue_topleft, holdvalue_bottomright)

                    # send to Unity as fast as it can recognize new positions.
                    message = f"{x_percent},{y_percent},{z_player},{rot}"
                    udp.send_to_unity(message)

                    print(
                        f"ID {marker_id} | {mrk.id_to_name[int(marker_id)]}: "
                        f"x={x:.3f} m, y={y:.3f} m, z={z:.3f} m"
                        )

                    
        else: 
            # print('No ids found.')
            pass

        # Show the current frame, including any detected markers and axes.
        cv2.imshow("ArUco marker detection", display_frame)

        # Check for a key press. The 0xFF mask makes key handling work
        # consistently across common OpenCV setups.
        key = cv2.waitKey(1) & 0xFF

        # Quit if q or Esc was pressed.
        if key == ord("q") or key == 27:
            break

finally:
    # Release the camera even if the loop exits because of an error.
    camera.release()

    # Close the OpenCV display window.
    cv2.destroyAllWindows()

