using System;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;

public class PlayerCameraGeometryTests
{
    [UnityEditor.MenuItem("Tools/Player Character/Validate Camera Geometry %&v")]
    static void RunChecks()
    {
        var test = new PlayerCameraGeometryTests();
        test.ImpactStrengthRejectsRoadNoiseAndGrowsWithSeverity();
        test.PlayerCameraOrbitsRootFocusAcrossAnimatedPoses();
        test.VehicleImpactOnlyShakesCurrentVehicleAndClearsOnExit();
        System.IO.Directory.CreateDirectory("Logs");
        System.IO.File.WriteAllText("Logs/PlayerCameraGeometry.txt", "PASS: adjustable root focus and final camera aim across Idle/Walk/Run; impact threshold, monotonic response and amplitude cap; impact source filtering and clearing on dismount/target change.\n");
        Debug.Log("Player camera geometry checks passed.");
    }
    static Type Find(string name) => AppDomain.CurrentDomain.GetAssemblies()
        .Select(a => a.GetType(name)).First(t => t != null);

    [Test]
    public void VehicleImpactOnlyShakesCurrentVehicleAndClearsOnExit()
    {
        var container = new GameObject("Impact verification");
        container.SetActive(false);
        try
        {
            var cameraObject = new GameObject("Verification camera");
            cameraObject.transform.SetParent(container.transform);
            cameraObject.AddComponent<Camera>();
            var type = Find("FollowCamera");
            var follow = cameraObject.AddComponent(type);
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic;
            type.GetField("hadFocus", flags).SetValue(follow, false);
            var vehicle = new GameObject("Current vehicle");
            vehicle.transform.SetParent(container.transform);
            var other = new GameObject("Other vehicle");
            other.transform.SetParent(container.transform);
            void Target(Transform target) => type.GetMethod("SetTarget").Invoke(follow, new object[] { target });
            void Impact(Transform source, float speed) => type.GetMethod("VehicleImpact").Invoke(follow, new object[] { source, speed });
            float Strength() => (float)type.GetField("shakeStrength", flags).GetValue(follow);
            Target(vehicle.transform);
            Impact(other.transform, 16f);
            Assert.That(Strength(), Is.Zero, "Unoccupied vehicles must not shake this camera");
            Impact(vehicle.transform, 4f);
            float lightImpact = Strength();
            Assert.That(lightImpact, Is.GreaterThan(0f));
            Impact(vehicle.transform, 12f);
            Assert.That(Strength(), Is.GreaterThan(lightImpact));
            type.GetMethod("SetOnFoot").Invoke(follow, new object[] { true });
            Assert.That(Strength(), Is.Zero, "Dismount clears an in-progress vehicle impact");
            Impact(vehicle.transform, 16f);
            Assert.That(Strength(), Is.Zero, "Walking must ignore vehicle impact callbacks");
            type.GetMethod("SetOnFoot").Invoke(follow, new object[] { false });
            Impact(vehicle.transform, 12f);
            Target(other.transform);
            Assert.That(Strength(), Is.Zero, "Changing vehicles must not carry the old impact");
            Impact(vehicle.transform, 16f);
            Assert.That(Strength(), Is.Zero);
        }
        finally { UnityEngine.Object.DestroyImmediate(container); }
    }

    [Test]
    public void PlayerCameraOrbitsRootFocusAcrossAnimatedPoses()
    {
        var container = new GameObject("Camera verification");
        container.SetActive(false);
        try
        {
            var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Prefabs/ExplorerPlayer.prefab");
            Assert.That(prefab, Is.Not.Null);
            var player = UnityEngine.Object.Instantiate(prefab, container.transform);
            var animator = player.GetComponentInChildren<Animator>(true);
            var focus = player.transform.Find("CameraFocus");
            Assert.That(focus, Is.Not.Null);
            Assert.That(focus.localPosition.z, Is.GreaterThan(0));
            var cameraObject = new GameObject("Verification camera");
            cameraObject.transform.SetParent(container.transform);
            cameraObject.AddComponent<Camera>();
            var type = Find("FollowCamera");
            var follow = cameraObject.AddComponent(type);
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic;
            type.GetField("hadFocus", flags).SetValue(follow, false);
            type.GetField("cameraCollisionLayers").SetValue(follow, (LayerMask)0);
            type.GetMethod("SetOnFoot").Invoke(follow, new object[] { true });
            type.GetMethod("SetTarget").Invoke(follow, new object[] { player.transform });
            var clips = UnityEditor.AssetDatabase.LoadAllAssetsAtPath("Assets/Characters/Player/PlayerCharacter.fbx")
                .OfType<AnimationClip>().Where(c => new[] { "Idle", "Walk", "Run" }.Contains(c.name)).ToArray();
            Assert.That(clips.Length, Is.EqualTo(3));
            foreach (var clip in clips)
                for (int frame = 0; frame <= Mathf.CeilToInt(clip.length * clip.frameRate); frame++)
                {
                    float time = Mathf.Min(frame / clip.frameRate, clip.length);
                    float phase = time / clip.length;
                    player.transform.localScale = Vector3.one * Mathf.Lerp(.6f, 1.7f, phase);
                    player.transform.SetPositionAndRotation(new Vector3(20, 7, -9), Quaternion.Euler(20, phase * 240, 12));
                    clip.SampleAnimation(animator.gameObject, time);
                    // Moving the marker in the inspector should also change the live orbit.
                    focus.localPosition += Vector3.right * .001f;
                    string context = clip.name + " phase=" + phase;
                    type.GetField("currentYaw", flags).SetValue(follow, phase * 720f - 180f);
                    type.GetField("currentPitch", flags).SetValue(follow, Mathf.Lerp(10f, 80f, phase));
                    type.GetMethod("LateUpdate", flags).Invoke(follow, null);
                    var aim = focus.position - cameraObject.transform.position;
                    Assert.That(Vector3.Angle(cameraObject.transform.forward, aim), Is.LessThan(.05f), context);
                    Assert.That(aim.magnitude, Is.EqualTo(6.5f).Within(.01f), context);
                }
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(container);
        }
    }

    [Test]
    public void ImpactStrengthRejectsRoadNoiseAndGrowsWithSeverity()
    {
        var amplitude = Find("VehicleCameraImpact").GetMethod("Amplitude");
        float Value(float speed) => (float)amplitude.Invoke(null, new object[] { speed });
        Assert.That(Value(.5f), Is.Zero);
        Assert.That(Value(1.5f), Is.Zero);
        Assert.That(Value(4f), Is.GreaterThan(0f));
        Assert.That(Value(10f), Is.GreaterThan(Value(4f)));
        Assert.That(Value(100f), Is.EqualTo(.45f).Within(.00001f));
    }
}
