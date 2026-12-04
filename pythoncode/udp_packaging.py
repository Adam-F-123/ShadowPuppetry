"""
This is where all UDP Packaging software is handled


"""

import socket
import time
import numpy as np

# local host address
UNITY_IP = "127.0.0.1"

# Port opened for Unity to lsiten through
UNITY_PORT = 5005

# Initialize socket (mechanism by which things are sent)
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

def send_to_unity(message, ip_address = UNITY_IP, port = UNITY_PORT):
    '''Takes in a message and sends it to the IP address and Port.
    
    params:
    message: any kind of message
    ip_address: any ip address. Defaults to local: 127.0.0.1
    port: any port. Defaults to: 5005
    
    '''
    sock.sendto(
        message.encode("utf-8"),
        (UNITY_IP, UNITY_PORT)
    )

def camera_plane_rotation(marker_corners):
    points = marker_corners.reshape(4, 2)
    top_edge = points[1] - points[0]
    return float(np.degrees(np.arctan2(top_edge[1], top_edge[0])))

def location_remapping(player = None, frame_topleft = None, frame_bottomright = None): 
    ''' 
    This code takes in values for player, topleft, and bottomright markers
    And returns a percentage distance in x and y, assuming x origina is at left marker and y origin is at bottom marker
    
    player: x, y, z
    frame_topleft: x, y, z
    frame_bottomright: x, y, z 
    Takes in xyz of any recognized tags

    Calculates percentage distance in x and y

    Returns x_percent, y_percent, z distance
    (Only returns these values for the player)
    '''
    ### EXTRACT VALUES ###
    # Player Values
    if player != None:
        player_isvisible = True
        x_player, y_player, z_player = player
    else:
        player_isvisible = False
        print('Player not visible')

    # Top Left
    if frame_topleft != None:
        frame_topleft_isvisible = True
        x_topleft, y_topleft, z_topleft = frame_topleft
    else:
        frame_topleft_isvisible = False
        print('Frame Top Left not visible')

    # Bottom Right
    if frame_bottomright != None:
        frame_bottomright_isvisible = True
        x_bottomright, y_bottomright, z_bottomright = frame_bottomright
    else:
        frame_bottomright_isvisible = False
        print('Frame Bottom Right not visible')

    ### Simple Remapping ###

    # Control for divisoin by zero
    if x_bottomright - x_topleft == 0:
        x_topleft += 1
    if y_bottomright - y_topleft == 0:
        y_topleft += 1

    # Calculate Percentages
    # Assuming x origina is at left and y origin is at bottom
    x_percent = (x_player - x_topleft) / (x_bottomright - x_topleft)
    y_percent = (y_player - y_bottomright) / (y_topleft - y_bottomright)

    return x_percent, y_percent, z_player

    ### REMAPPING ### Complicated version that doesn't work below:

    # # lengths/heights
    # corners_list = [0,0,0,0]
    # for marker_corners, id in zip(corners, ids.flatten()):            
    #     corners_list[id] = marker_corners

    # # Tag Lengths
    # if frame_topleft_isvisible and frame_bottomright_isvisible: # average the two
    #         corners_tl = corners_list[2]
    #         corners_br = corners_list[3]
    #         tag_length_tl = abs(corners_tl[0][0] - corners_tl[0][1])
    #         tag_length_br = abs(corners_br[0][0] - corners_br[0][1])
    #         tag_length = (tag_length_tl + tag_length_br) / 2

    # # if only one is vivisble, just use that
    # elif frame_topleft_isvisible:
    #     corners_tl = corners_list[2]
    #     tag_length_tl = abs(corners_tl[0][0] - corners_tl[0][1])
    #     tag_length = 10 
    # elif frame_bottomright_isvisible:
    #     corners_br = corners_list[3]
    #     tag_length_br = abs(corners_br[0][0] - corners_br[0][1])
    #     tag_length = 10
    # else:
    #     print('Neither frames are visible')

    # # Tag Heights - copy above
    # tag_height = 10
        

    # # Calculate Screen Lengths
    # x_screen_factor = 6
    # y_screen_factor = 4
    # x_screen = tag_length * x_screen_factor
    # y_screen = tag_height * y_screen_factor

    # # Calculate Percentages
    # # Camera Parameters
    # origin = (0,0)# Set origin at game bottom left
    # x_percent = (x_player/2) / x_screen # Reset origin to bottom left.
    # y_percent = (y_player/2) / y_screen


  

