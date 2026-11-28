using System;
using UnityEngine;

namespace Voyage.Exploration
{
    // Runs after the body Animator; locomotion state changes never reset this clock.
    [DefaultExecutionOrder(500)]
    [DisallowMultipleComponent]
    public sealed class PlayerEyeController : MonoBehaviour
    {
        [Serializable]
        public sealed class BlinkTarget
        {
            public SkinnedMeshRenderer renderer;
            public string shapeName;
            public bool useSquareRoot;
            [NonSerialized] public int index = -1;
        }

        [Serializable]
        public sealed class EyeTarget
        {
            public Transform pivot;
            public Vector3 surfaceRadius;
            public SkinnedMeshRenderer renderer;
            public Vector2 socketCenter;
            public Vector2 socketRadius;
            [NonSerialized] public int[] gazeShapes;
            [NonSerialized] public Quaternion restRotation;
            [NonSerialized] public Vector3 restPosition;
        }

        public Transform characterForward;
        public Transform head;
        public Camera targetCamera;
        public BlinkTarget[] blinkTargets = Array.Empty<BlinkTarget>();
        public EyeTarget[] eyes = Array.Empty<EyeTarget>();
        [Tooltip("Full angle of the front cone (60 means 30 degrees on each side).")]
        [Range(0, 180)] public float frontConeAngle = 60;
        public Vector2 yawLimits = new Vector2(-18, 18);
        public Vector2 pitchLimits = new Vector2(-12, 12);
        public Vector2 blinkInterval = new Vector2(2.8f, 4.4f);
        [Min(.01f)] public float closeSeconds = .09f;
        [Min(0)] public float closedSeconds = .035f;
        [Min(.01f)] public float openSeconds = .14f;
        [Min(.01f)] public float gazeSmoothSeconds = .12f;
        public bool IsTracking { get; private set; }
        public bool PendingTracking { get; private set; }
        public int CompletedBlinks { get; private set; }
        public float BlinkWeight { get; private set; }

        float untilBlink, blinkTime;
        bool blinking;
        Vector2 gaze, gazeVelocity;

        void Awake()
        {
            if (characterForward == null) characterForward = transform;
            foreach (var target in blinkTargets)
                if (target.renderer != null && target.renderer.sharedMesh != null)
                    target.index = target.renderer.sharedMesh.GetBlendShapeIndex(target.shapeName);
            foreach (var eye in eyes)
                if (eye.pivot != null)
                {
                    eye.restRotation = eye.pivot.localRotation;
                    eye.restPosition = eye.pivot.localPosition;
                    if (eye.renderer != null)
                        eye.gazeShapes = Array.ConvertAll(new[] { "GazeRight", "GazeLeft", "GazeUp", "GazeDown" },
                            name => eye.renderer.sharedMesh.GetBlendShapeIndex(name));
                }
            ScheduleBlink();
        }

        void ScheduleBlink()
        {
            untilBlink = UnityEngine.Random.Range(Mathf.Max(.1f, blinkInterval.x),
                Mathf.Max(Mathf.Max(.1f, blinkInterval.x), blinkInterval.y));
        }

        void LateUpdate() => Advance(Time.deltaTime);

        void Advance(float dt)
        {
            if (targetCamera == null) targetCamera = Camera.main;
            if (dt <= 0) return;
            Vector3 origin = head != null ? head.position : transform.position;
            Vector3 direction = targetCamera != null ? targetCamera.transform.position - origin : Vector3.zero;
            PendingTracking = targetCamera != null && direction.sqrMagnitude > .0001f &&
                Vector3.Angle(characterForward.forward, direction) <= frontConeAngle * .5f;

            if (!blinking)
            {
                untilBlink -= dt;
                if (untilBlink <= 0) { blinking = true; blinkTime = -untilBlink; }
            }
            else blinkTime += dt;

            float close = Mathf.Max(.01f, closeSeconds);
            float hold = Mathf.Max(0, closedSeconds);
            float open = Mathf.Max(.01f, openSeconds);
            BlinkWeight = !blinking ? 0 : blinkTime < close ? Mathf.SmoothStep(0, 1, blinkTime / close)
                : blinkTime < close + hold ? 1 : 1 - Mathf.SmoothStep(0, 1, (blinkTime - close - hold) / open);
            if (blinking && blinkTime >= close + hold + open)
            {
                blinking = false;
                BlinkWeight = 0;
                CompletedBlinks++;
                IsTracking = PendingTracking;
                ScheduleBlink();
            }
            foreach (var target in blinkTargets)
                if (target.renderer != null && target.index >= 0)
                    target.renderer.SetBlendShapeWeight(target.index,
                        100 * (target.useSquareRoot ? Mathf.Sqrt(BlinkWeight) : BlinkWeight));

            Vector2 desired = Vector2.zero;
            if (IsTracking && targetCamera != null && head != null)
            {
                Vector3 local = head.InverseTransformDirection(direction.normalized);
                desired.x = Mathf.Clamp(Mathf.Atan2(local.x, local.z) * Mathf.Rad2Deg, yawLimits.x, yawLimits.y);
                desired.y = Mathf.Clamp(-Mathf.Atan2(local.y, new Vector2(local.x, local.z).magnitude) * Mathf.Rad2Deg,
                    pitchLimits.x, pitchLimits.y);
            }
            gaze = Vector2.SmoothDamp(gaze, desired, ref gazeVelocity, Mathf.Max(.01f, gazeSmoothSeconds), Mathf.Infinity, dt);
            foreach (var eye in eyes)
                if (eye.pivot != null)
                {
                    eye.pivot.localRotation = eye.restRotation;
                    eye.pivot.localPosition = eye.restPosition;
                    if (eye.renderer == null || eye.gazeShapes == null) continue;
                    Vector2 shift = new Vector2(
                        gaze.x / Mathf.Max(.01f, gaze.x >= 0 ? yawLimits.y : -yawLimits.x),
                        -gaze.y / Mathf.Max(.01f, gaze.y >= 0 ? pitchLimits.y : -pitchLimits.x));
                    shift = Vector2.ClampMagnitude(shift, 1);
                    // The authored blink compresses the visible eye; taper its gaze
                    // displacement too, so the iris cannot escape the closed outline.
                    shift *= 1 - Mathf.Sqrt(BlinkWeight);
                    for (int i = 0; i < 4; i++)
                    {
                        float weight = i == 0 ? shift.x : i == 1 ? -shift.x : i == 2 ? shift.y : -shift.y;
                        if (eye.gazeShapes[i] >= 0) eye.renderer.SetBlendShapeWeight(eye.gazeShapes[i], Mathf.Max(0, weight) * 100);
                    }
                }
        }
    }
}
