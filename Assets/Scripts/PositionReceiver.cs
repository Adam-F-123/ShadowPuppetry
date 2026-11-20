/*
 * FILE OVERVIEW
 * This Unity component is intended to listen for UDP messages on port 5005,
 * interpret each message as three comma-separated position coordinates, and
 * apply the newest valid position to a Transform assigned in the Inspector.
 * A background thread waits for network packets so packet reception does not
 * block Unity's main thread. A lock protects the shared position value while
 * the receiver thread writes it and Unity's Update method reads it.
 * OnDestroy closes the UDP client to stop the blocking receive operation and
 * waits briefly for the background thread to finish.
 *
 * The comments explain the code as it is currently written. There are existing
 * C# compilation issues in this file (including missing semicolons, incorrect
 * member names, and Update/OnDestroy being outside the class); they are not
 * changed here because this request is for documentation.
 */

using UnityEngine;       // Provides Unity types such as MonoBehaviour, Transform, Vector3, and Debug.
using System;            // Provides general .NET types, including Exception.
using System.Net;        // Provides IPAddress and IPEndPoint for describing UDP endpoints.
using System.Net.Sockets; // Provides UdpClient for receiving UDP network datagrams.
using System.Text;       // Provides Encoding for turning received bytes into text.
using System.Threading;  // Provides Thread for receiving data in the background.

// Defines a Unity component that receives position values over UDP.
public class PositionReceiver : MonoBehaviour
{ // Begins the PositionReceiver class body.
    UdpClient client; // Holds the UDP socket that listens for incoming packets.
    Thread receiveThread; // Holds the background thread that waits for and processes packets.

    // Stores the most recently received position; the spelling is retained from the original code.
    Vector3 lastestPosition;

    // This lock coordinates access to lastestPosition between the receiver thread and Unity's main thread.
    readonly object positionLock = new object(); // Creates one lock object that cannot be reassigned.

    // Unity Inspector reference to the Transform whose world position should be updated.
    public Transform target;

    // Unity calls Start once when this component becomes active.
    void Start()
    { // Begins Start.
        client = new UdpClient(5005); // Binds a UDP client to local port 5005 so it can receive datagrams there.

        receiveThread = new Thread(ReceiveData); // Creates a thread whose work is the ReceiveData method.
        receiveThread.IsBackground = true; // Marks the thread as background so it will not keep the process alive by itself.
        receiveThread.Start(); // Starts the receiver thread; it begins running ReceiveData.
    } // Ends Start.

    
// Unity calls Update once per frame; this method is intended to copy the stored position to the target.
    void Update()
    { // Begins Update.
        if (target != null) // Checks that an Inspector reference was assigned before trying to use it.
        { // Begins the non-null target condition.
            lock (positionLock) // Obtains the same lock so the receiver cannot update the value during this read.
            { // Begins the protected read-and-apply section.
                target.position = lastestPosition; // Sets the target Transform's world position to the latest received coordinates.
            } // Releases positionLock after copying the position.
        } // Ends the non-null target condition.
    } // Ends Update.

    // Waits for UDP messages, decodes their coordinates, and saves valid positions for Update to use.
    void ReceiveData()
    { // Begins ReceiveData.
        IPEndPoint remoteEndPoint = new IPEndPoint(IPAddress.Any, 0); // Intended endpoint placeholder populated with the sender's address and port by Receive.

        // Repeatedly wait for and process datagrams until the client is disposed or an exit condition occurs.
        while(true)
        { // Begins the receive loop.
            try // Handles expected shutdown and other packet-processing errors without crashing the thread immediately.
            { // Begins the try block.
                byte[] data = client.ReceiveData(ref remoteEndPoint); // Intended to block until a UDP datagram arrives and store its bytes; the UdpClient API method is Receive.
                string message = Encoding.UTF8.GetString(data); // Decodes the datagram bytes into a UTF-8 string.

                string[] values = message.Split(','); // Splits the message at commas into coordinate text fields.

                if (values.length == 3) // Checks whether there are exactly three fields, one for each coordinate; C# arrays use Length.
                { // Begins the three-coordinate condition.
                    float x = float.Parse(values[0]); // Parses the first text field as the X coordinate.
                    float y = float.Parse(values[1]); // Parses the second text field as the Y coordinate.
                    float z = float.Parse(values[2]); // Parses the third text field as the Z coordinate.

                    lock (positionLock) // Obtains the shared-data lock while changing the latest position.
                    { // Begins the protected section.
                        lastestPosition = new Vector3(x, y, z); // Replaces the stored position with the parsed X, Y, and Z values.
                    } // Releases positionLock when execution leaves the lock block.
                } // Ends the check for exactly three coordinate fields.
            } // Ends the try block.
            catch (ObjectDisposedException) // Handles the socket being closed, typically during component shutdown.
            { // Begins the disposal handler.
                break; // Leaves the infinite loop because the receiver can no longer use the disposed client.
            } // Ends the disposal handler.
            catch (Exception e) // Handles other exceptions raised while receiving or parsing a datagram.
            { // Begins the general error handler.
                Debug.LogError(e.message); // Intended to write the exception text to Unity's error log; the C# property is Message.
            } // Ends the general error handler.
        } // Ends the receive loop.
    } // Ends ReceiveData.

    // Unity calls OnDestroy when this component is being removed or its GameObject is destroyed.
    void OnDestroy()
    { // Begins OnDestroy.
        if (client != null) // Avoids closing the UDP client if Start did not create it.
            client.Close(); // Closes the socket, which should unblock a pending receive on the receiver thread.

        if (receiveThread != null && receiveThread.IsAlive) // Confirms a thread exists and is still running before waiting for it.
            receiveThread.Join(100); // Waits up to 100 milliseconds for the background receiver thread to finish.
    } // Ends OnDestroy.
} // Ends the PositionReceiver class as currently written.

