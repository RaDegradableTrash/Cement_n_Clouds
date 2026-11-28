using UnityEngine;

// WheelCollider landings do not necessarily produce a chassis collision event.
// Listen to both contacts; merge events from the same physical impact.
[DisallowMultipleComponent]
public sealed class VehicleCameraImpact : MonoBehaviour
{
    public FollowCamera cameraFollow;
    Rigidbody body;
    WheelCollider[] wheels;
    float airborneTime, downwardSpeed, lastImpact = -10f, recentSpeed;
    bool initialized, wasGrounded;

    public static float Amplitude(float deltaSpeed) =>
        Mathf.Lerp(0f, .45f, Mathf.InverseLerp(1.5f, 16f, deltaSpeed));

    void Awake()
    {
        body = GetComponent<Rigidbody>();
        wheels = GetComponentsInChildren<WheelCollider>();
    }

    void FixedUpdate()
    {
        if (body == null || body.isKinematic) { initialized = false; airborneTime = downwardSpeed = 0f; return; }
        bool grounded = false;
        foreach (var wheel in wheels) if (wheel.enabled && wheel.isGrounded) { grounded = true; break; }
        if (!initialized) { initialized = true; wasGrounded = grounded; }
        if (!grounded)
        {
            airborneTime += Time.fixedDeltaTime;
            downwardSpeed = Mathf.Max(downwardSpeed, -Vector3.Dot(body.linearVelocity, Vector3.up));
        }
        else
        {
            if (!wasGrounded && airborneTime >= .1f) Report(downwardSpeed);
            airborneTime = downwardSpeed = 0f;
        }
        wasGrounded = grounded;
    }

    void OnCollisionEnter(Collision collision)
    {
        if (body == null || body.isKinematic) return;
        Report(collision.impulse.magnitude / Mathf.Max(.001f, body.mass));
    }

    void Report(float speed)
    {
        if (Amplitude(speed) <= 0f) return;
        if (Time.time - lastImpact < .12f && speed <= recentSpeed) return;
        recentSpeed = speed;
        lastImpact = Time.time;
        if (cameraFollow != null) cameraFollow.VehicleImpact(transform, speed);
    }
}
