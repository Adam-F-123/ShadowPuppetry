using UnityEngine;
using System.Collections;
using System.Collections.Generic;

public class UpDown : MonoBehaviour
{
    [SerializeField] ParticleSystem TopCloud, Rod, BottomCloud;
    private float shapeZ = 0;
    [SerializeField] Transform cameraPos;
    private Queue<float> valueDelay;
    private Vector3 targetPos, originalPos, targetCam, origCam;
    [SerializeField] float timeToMove = 1f;
    private float pos1,pos2,pos3,pos4;
    [SerializeField] int HowManyInQueue;
    // Start is called once before the first execution of Update after the MonoBehaviour is created
    void Start()
    {
        valueDelay = new Queue<float>();
        originalPos = new Vector3(11f,0f,0f);
        origCam = new Vector3(0f,0f,-10f);
        pos1 = pos2 = pos3 = pos4 = 0f;
        //valueDelay.Enqueue(0);
        for(int i = 0; i<HowManyInQueue; i++)
        {
            valueDelay.Enqueue(0);
        }
        StartCoroutine(MoveToPosition(3f));
    }

    // Update is called once per frame
    // private void FixedUpdate()
    // {
    //     MoveToPosition(3f);
    // }

    private IEnumerator MoveToPosition(float modZ)
    {
        var tShape = TopCloud.shape;
        var rShape = Rod.shape;
        var bShape = BottomCloud.shape;
        var rRotate = Rod.main;
        while(true){
            float elapsedTime = 0;
            targetPos = new Vector3(11f,0f,originalPos.z+modZ);
            Vector3 mover;
            Quaternion rotater;
            Quaternion targetRotate = Quaternion.Euler(0f,0f,-9*modZ);
            while(elapsedTime < timeToMove)
            {
                float t = elapsedTime/timeToMove;
                //float t = Mathf.Clamp01(elapsedTime/timeToMove);
                float smoothT = Mathf.SmoothStep(0f,1f,t);
                float rotationT = Mathf.Sin(t * Mathf.PI);

                mover = Vector3.Lerp(originalPos,targetPos,smoothT);
                rotater = Quaternion.Slerp(Quaternion.identity, targetRotate, rotationT);
                rRotate.startRotation = rotater.eulerAngles.z * Mathf.Deg2Rad;
                tShape.position = mover;
                rShape.position = mover;
                bShape.position = mover;
                elapsedTime += Time.deltaTime;
                Rod.Emit(1);
                yield return null;
            }
            rRotate.startRotation = 0f;
            tShape.position = targetPos;
            rShape.position = targetPos;
            bShape.position = targetPos;
            originalPos = targetPos;
            modZ = Random.Range(-5,6);
            Debug.Log(modZ);
            //pos5 = pos4;
            pos4 = pos3;
            pos3 = pos2;
            pos2 = pos1;
            pos1 = modZ;
            if (timeToMove > 0.6f)
            {
                timeToMove -= 0.01f;
            }
            StartCoroutine(CamMove());
    }

    IEnumerator CamMove()
    {
        Debug.Log("here");
        
            valueDelay.Enqueue((pos4+pos3+pos2+pos1)/4f);
            float elapsedTimeCam = 0f;
            targetCam = new Vector3(0,origCam.y+valueDelay.Dequeue(),-10);
            while (elapsedTimeCam < timeToMove)
            {
                cameraPos.position = Vector3.Lerp(origCam,targetCam,elapsedTimeCam/timeToMove);
                elapsedTimeCam += Time.deltaTime;
                yield return null;
            }
            cameraPos.position = targetCam;
            origCam = targetCam;
        }
    }
}
