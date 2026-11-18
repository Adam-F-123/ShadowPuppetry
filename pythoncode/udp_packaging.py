"""
This is where all UDP Packaging software is handled


"""

import socket
import time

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