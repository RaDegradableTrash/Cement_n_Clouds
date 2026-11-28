#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Reflection;
using System.Text;
using UnityEngine;
using UnityEngine.SceneManagement;

// Runs real contacts in an isolated physics scene; never moves the player's car.
public sealed class VehicleImpactRuntimeProbe : MonoBehaviour
{
    Scene isolated;
    PhysicsScene physics;
    readonly StringBuilder report = new StringBuilder();
    static readonly FieldInfo Strength = typeof(FollowCamera).GetField("shakeStrength", BindingFlags.Instance | BindingFlags.NonPublic);
    float measured;
    bool cameraMotionValid = true;
    Rigidbody runtimeVehicle;
    IEnumerator Start()
    {
        // Wait for the normal scene bootstrap, then use its bound wheel/chassis
        // geometry as well as the small diagnostic fixture below.
        for (int i = 0; i < 300 && runtimeVehicle == null; i++)
        {
            var car = DrivingCore.Instance != null ? DrivingCore.Instance.Player : null;
            if (car != null) runtimeVehicle = car.GetComponent<Rigidbody>();
            if (runtimeVehicle == null) yield return null;
        }
        yield return new WaitForFixedUpdate();
        var runtimeImpact = runtimeVehicle != null ? runtimeVehicle.GetComponent<VehicleCameraImpact>() : null;
        bool runtimeBinding = runtimeImpact != null && runtimeImpact.cameraFollow != null
            && runtimeImpact.cameraFollow.target == runtimeVehicle.transform;
        report.AppendLine("Live vehicle impact binding=" + runtimeBinding);
        isolated = SceneManager.CreateScene("Impact verification", new CreateSceneParameters(LocalPhysicsMode.Physics3D));
        physics = isolated.GetPhysicsScene();
        yield return Case("wall 4 m/s", 4, 0, false);
        float lightWall = measured;
        yield return Case("wall 12 m/s", 12, 0, false);
        float heavyWall = measured;
        yield return Case("wheel landing 0.4 m", 0, .4f, true);
        float lightLanding = measured;
        yield return Case("wheel landing 3 m", 0, 3, true);
        float heavyLanding = measured;
        bool pass = lightWall > 0 && heavyWall > lightWall && lightLanding > 0 && heavyLanding > lightLanding && cameraMotionValid && runtimeBinding;
        if (runtimeVehicle != null)
        {
            yield return Case("runtime RV wall 4 m/s", 4, 0, false, true);
            float rvLightWall = measured;
            yield return Case("runtime RV wall 12 m/s", 12, 0, false, true);
            float rvHeavyWall = measured;
            yield return Case("runtime RV landing 0.4 m", 0, .4f, true, true);
            float rvLightLanding = measured;
            yield return Case("runtime RV landing 3 m", 0, 3, true, true);
            pass &= rvLightWall > 0 && rvHeavyWall > rvLightWall && rvLightLanding > 0 && measured > rvLightLanding && cameraMotionValid;
        }
        report.AppendLine(pass ? "PASS: stronger physical impacts produce stronger camera impulses." : "FAIL: missing or non-monotonic physical response.");
        Directory.CreateDirectory("Logs");
        File.WriteAllText("Logs/VehicleImpactRuntime.txt", report.ToString());
        Debug.Log(report.ToString());
        yield return SceneManager.UnloadSceneAsync(isolated);
        UnityEditor.EditorApplication.isPlaying = false;
    }

    GameObject Create(string name)
    {
        var obj = new GameObject(name);
        SceneManager.MoveGameObjectToScene(obj, isolated);
        return obj;
    }

    IEnumerator Case(string label, float speed, float drop, bool wheels, bool useRuntimeVehicle = false)
    {
        var obstacle = Create("Contact surface");
        var obstacleShape = obstacle.AddComponent<BoxCollider>();
        obstacleShape.size = wheels ? new Vector3(40, 1, 40) : new Vector3(40, 20, 1);
        obstacle.transform.position = wheels ? new Vector3(0, -.5f, 0) : new Vector3(0, 0, 5);
        var vehicle = Create("Physics vehicle");
        var body = vehicle.AddComponent<Rigidbody>();
        body.mass = 25000;
        body.useGravity = wheels;
        body.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
        body.constraints = RigidbodyConstraints.FreezeRotation;
        var chassis = vehicle.AddComponent<BoxCollider>();
        chassis.size = new Vector3(2, 1, 4);
        chassis.center = new Vector3(0, 1.2f, 0);
        if (wheels)
            foreach (float x in new[] { -.85f, .85f })
                foreach (float z in new[] { -1.4f, 1.4f })
                {
                    var obj = Create("Contact wheel");
                    obj.transform.SetParent(vehicle.transform, false);
                    obj.transform.localPosition = new Vector3(x, .7f, z);
                    var wheel = obj.AddComponent<WheelCollider>();
                    wheel.radius = .4f;
                    wheel.suspensionDistance = .3f;
                    wheel.sprungMass = body.mass / 4;
                    var spring = wheel.suspensionSpring;
                    spring.spring = 600000;
                    spring.damper = 50000;
                    spring.targetPosition = .5f;
                    wheel.suspensionSpring = spring;
                }
        if (useRuntimeVehicle)
        {
            // Copy only physical components, never the driving scripts or
            // singleton services. The actual player vehicle stays untouched.
            DestroyImmediate(chassis);
            body.mass = runtimeVehicle.mass;
            body.linearDamping = runtimeVehicle.linearDamping;
            body.angularDamping = runtimeVehicle.angularDamping;
            var root = runtimeVehicle.transform;
            var controls = runtimeVehicle.GetComponent<CarControl>();
            Vector3 forward = controls != null ? controls.DriveForward : root.forward;
            forward = Vector3.ProjectOnPlane(forward, Vector3.up).normalized;
            if (forward.sqrMagnitude < .5f) throw new System.InvalidOperationException("Runtime vehicle has no valid forward axis.");
            Quaternion toFixture = Quaternion.Inverse(Quaternion.LookRotation(forward, Vector3.up));
            body.centerOfMass = toFixture * (root.TransformPoint(runtimeVehicle.centerOfMass) - root.position);
            body.constraints = runtimeVehicle.constraints;
            body.inertiaTensor = runtimeVehicle.inertiaTensor;
            body.inertiaTensorRotation = toFixture * root.rotation * runtimeVehicle.inertiaTensorRotation;
            body.solverIterations = runtimeVehicle.solverIterations;
            body.solverVelocityIterations = runtimeVehicle.solverVelocityIterations;
            foreach (var child in vehicle.GetComponentsInChildren<WheelCollider>()) DestroyImmediate(child.gameObject);
            float bottom = float.PositiveInfinity, front = float.NegativeInfinity;
            int wheelCount = 0, shapeCount = 0;
            foreach (var source in runtimeVehicle.GetComponentsInChildren<Collider>())
            {
                if (!source.enabled || source.isTrigger || source.attachedRigidbody != runtimeVehicle) continue;
                var part = Create("Runtime contact " + source.name);
                part.transform.SetParent(vehicle.transform, false);
                part.transform.localPosition = toFixture * (source.transform.position - root.position);
                part.transform.localRotation = toFixture * source.transform.rotation;
                part.transform.localScale = source.transform.lossyScale;
                var copy = (Collider)part.AddComponent(source.GetType());
                UnityEditor.EditorUtility.CopySerialized(source, copy);
                if (copy is WheelCollider wheel)
                {
                    wheel.motorTorque = wheel.brakeTorque = wheel.steerAngle = 0;
                    float scale = Mathf.Abs(part.transform.lossyScale.y);
                    bottom = Mathf.Min(bottom, part.transform.TransformPoint(wheel.center).y - (wheel.radius + wheel.suspensionDistance) * scale);
                    wheelCount++;
                }
                else
                {
                    bottom = Mathf.Min(bottom, source.bounds.min.y - root.position.y);
                    shapeCount++;
                }
                front = Mathf.Max(front, part.transform.localPosition.z + source.bounds.extents.magnitude);
            }
            report.AppendLine(label + " fixture: wheels=" + wheelCount + ", chassis shapes=" + shapeCount + ", mass=" + body.mass + ", source forward=" + forward);
            if (wheelCount == 0 || shapeCount == 0 || float.IsInfinity(bottom)) cameraMotionValid = false;
            vehicle.transform.position = Vector3.up * (drop - (float.IsInfinity(bottom) ? 0 : bottom) + .02f);
            if (!wheels) obstacle.transform.position = new Vector3(0, 0, front + 2);
        }
        else vehicle.transform.position = Vector3.up * drop;
        body.linearVelocity = Vector3.forward * speed;
        var cameraObject = Create("Impact camera");
        cameraObject.AddComponent<Camera>().enabled = false;
        var follow = cameraObject.AddComponent<FollowCamera>();
        follow.enabled = false;
        follow.target = vehicle.transform;
        follow.cameraCollisionLayers = 0;
        var baselineObject = Create("Unshaken camera");
        baselineObject.AddComponent<Camera>().enabled = false;
        var baseline = baselineObject.AddComponent<FollowCamera>();
        baseline.enabled = false;
        baseline.target = vehicle.transform;
        baseline.cameraCollisionLayers = 0;
        const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic;
        var hadFocus = typeof(FollowCamera).GetField("hadFocus", flags);
        hadFocus.SetValue(follow, false); hadFocus.SetValue(baseline, false);
        var lateUpdate = typeof(FollowCamera).GetMethod("LateUpdate", flags);
        var listener = vehicle.AddComponent<VehicleCameraImpact>();
        listener.cameraFollow = follow;
        // FixedUpdate still samples wheel states normally; only physics simulation
        // for this isolated scene is stepped here after each fixed update.
        measured = 0;
        float peakDisplacement = 0, remainingDisplacement = 0;
        for (int step = 0; step < 160; step++)
        {
            yield return new WaitForFixedUpdate();
            physics.Simulate(Time.fixedDeltaTime);
            measured = Mathf.Max(measured, (float)Strength.GetValue(follow));
            lateUpdate.Invoke(follow, null); lateUpdate.Invoke(baseline, null);
            remainingDisplacement = Vector3.Distance(cameraObject.transform.position, baselineObject.transform.position);
            peakDisplacement = Mathf.Max(peakDisplacement, remainingDisplacement);
        }
        cameraMotionValid &= peakDisplacement > .001f && remainingDisplacement < .001f;
        report.AppendLine(label + ": camera impulse=" + measured.ToString("F4") + ", peak movement=" + peakDisplacement.ToString("F4") + ", residual=" + remainingDisplacement.ToString("F4"));
        Destroy(vehicle); Destroy(cameraObject); Destroy(baselineObject); Destroy(obstacle);
        yield return null;
    }
}
#endif
