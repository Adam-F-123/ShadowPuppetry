import cv2
import pythoncode.parameters as param

dictionary = cv2.aruco.getPredefinedDictionary(
    param.DICTIONARY_ID
)

marker_23 = cv2.aruco.generateImageMarker(dictionary, 23, 600)
cv2.imwrite("marker_23.png", marker_23)