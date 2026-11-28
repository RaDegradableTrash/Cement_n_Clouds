using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class PlayerShadowReview
{
    [MenuItem("Tools/Player Character/Review Moving Sun Shadows")]
    static void Run() => Review(false);

    [MenuItem("Tools/Player Character/Review Skin Lighting")]
    static void ReviewSkin() => Review(true);

    [MenuItem("Tools/Player Character/Review Hair Shadow Source")]
    static void ReviewHair() => Review(false, true);

    static void Review(bool compareSkin, bool compareHair = false)
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode) return;
        var lights = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Include);
        var enabled = lights.Select(l => l.enabled).ToArray();
        var oldSun = RenderSettings.sun;
        var oldMode = RenderSettings.ambientMode;
        var oldAmbient = RenderSettings.ambientLight;
        var oldSky = RenderSettings.ambientSkyColor;
        var oldEquator = RenderSettings.ambientEquatorColor;
        var oldGround = RenderSettings.ambientGroundColor;
        var oldProbe = RenderSettings.ambientProbe;
        var oldShape = Shader.GetGlobalVector("_VoyageLookShape");
        var oldShadow = Shader.GetGlobalColor("_VoyageLookShadow");
        var skinCopies = new System.Collections.Generic.List<Material>();
        var root = new GameObject("Shadow verification") { hideFlags = HideFlags.HideAndDontSave };
        root.SetActive(false);
        var player = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Prefabs/ExplorerPlayer.prefab"), root.transform);
        foreach (var behaviour in player.GetComponentsInChildren<MonoBehaviour>(true)) behaviour.enabled = false;
        foreach (var collider in player.GetComponentsInChildren<Collider>(true)) collider.enabled = false;
        var animator = player.GetComponentInChildren<Animator>(true);
        animator.enabled = false;
        foreach (var t in player.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 30;
        var idle = AssetDatabase.LoadAllAssetsAtPath("Assets/Characters/Player/PlayerCharacter.fbx").OfType<AnimationClip>().First(c => c.name == "Idle");
        idle.SampleAnimation(animator.gameObject, 0);
        var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
        floor.transform.SetParent(root.transform);
        floor.transform.localPosition = new Vector3(0, -.08f, 0);
        floor.transform.localScale = new Vector3(20, .1f, 20);
        floor.layer = 30;
        var material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
        material.SetColor("_BaseColor", new Color(.5f, .5f, .5f));
        floor.GetComponent<Renderer>().sharedMaterial = material;
        var cameraObject = new GameObject("Shadow camera"); cameraObject.transform.SetParent(root.transform);
        var camera = cameraObject.AddComponent<Camera>(); camera.enabled = false;
        camera.clearFlags = CameraClearFlags.SolidColor; camera.backgroundColor = Color.black;
        camera.cullingMask = 1 << 30; camera.nearClipPlane = .1f; camera.farClipPlane = 1000;
        camera.fieldOfView = 45;
        camera.transform.position = new Vector3(3, 3.7f, 6);
        camera.transform.LookAt(new Vector3(0, 1.5f, 0));
        if (compareHair)
        {
            camera.fieldOfView = 32;
            camera.transform.position = new Vector3(0, 2.9f, 4);
            camera.transform.LookAt(new Vector3(0, 2.3f, 0));
        }
        camera.GetUniversalAdditionalCameraData().renderPostProcessing = false;
        var sunObject = new GameObject("Verification sun"); sunObject.transform.SetParent(root.transform);
        var sun = sunObject.AddComponent<Light>(); sun.type = LightType.Directional;
        sun.intensity = 1; sun.color = Color.white; sun.shadows = LightShadows.Soft;
        sun.GetUniversalAdditionalLightData().usePipelineSettings = false;
        sun.shadowBias = .5f; sun.shadowNormalBias = .7f; sun.shadowStrength = .9f;
        sun.cullingMask = 1 << 30;
        var target = new RenderTexture(512, 512, 24, RenderTextureFormat.ARGB32);
        var texture = new Texture2D(512, 512, TextureFormat.RGBA32, false);
        var savedTarget = RenderTexture.active;
        camera.targetTexture = target;
        Color32[] Capture()
        {
            camera.Render(); RenderTexture.active = target;
            texture.ReadPixels(new Rect(0, 0, 512, 512), 0, 0); texture.Apply();
            return texture.GetPixels32();
        }
        void Save(Color32[] pixels, string path)
        {
            texture.SetPixels32(pixels); texture.Apply(); File.WriteAllBytes(path, texture.EncodeToPNG());
        }
        try
        {
            foreach (var light in lights) light.enabled = false;
            RenderSettings.sun = sun; RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(.25f, .25f, .25f);
            root.SetActive(true);
            Directory.CreateDirectory("Logs/PlayerShadows");
            if (compareSkin || compareHair)
            {
                // Match the daylight environment authored by DayNightSystem.
                // Camera.Render is synchronous: explicitly publish SH instead of
                // accidentally retaining the editor scene's previous night probe.
                RenderSettings.ambientMode = AmbientMode.Trilight;
                Color tint = Color.Lerp(Color.white, new Color(.82f, .86f, .94f), .22f) * .95f;
                RenderSettings.ambientSkyColor = new Color(.30f, .34f, .38f) * tint;
                RenderSettings.ambientEquatorColor = new Color(.25f, .28f, .30f) * tint;
                RenderSettings.ambientGroundColor = new Color(.16f, .17f, .15f) * tint;
                var probe = new SphericalHarmonicsL2();
                probe.AddAmbientLight(RenderSettings.ambientEquatorColor.linear);
                probe.AddDirectionalLight(Vector3.up, RenderSettings.ambientSkyColor.linear, .5f);
                probe.AddDirectionalLight(Vector3.down, RenderSettings.ambientGroundColor.linear, .5f);
                RenderSettings.ambientProbe = probe;
                if (compareHair)
                {
                    Shader.SetGlobalVector("_VoyageLookShape", new Vector4(.35f, .24f, .12f, 1));
                    Shader.SetGlobalColor("_VoyageLookShadow", new Color(.82f, .86f, .94f));
                    foreach (float hour in new[] { 8f, 12f, 16f })
                    {
                        float angle = (hour - 6) * Mathf.PI / 12;
                        sun.transform.rotation = Quaternion.LookRotation(-new Vector3(Mathf.Cos(angle), Mathf.Sin(angle), .18f).normalized, Vector3.up);
                        foreach (bool shadows in new[] { true, false })
                        {
                            sun.shadows = shadows ? LightShadows.Soft : LightShadows.None;
                            for (int warmup = 0; warmup < 3; warmup++) Capture();
                            Save(Capture(), $"Logs/PlayerShadows/hair-{hour}-{(shadows ? "shadow" : "no-shadow")}.png");
                        }
                    }
                    Debug.Log("Hair shadow comparison rendered with the runtime sun bias. Player assets unchanged.");
                    return;
                }
                var skins = player.GetComponentsInChildren<SkinnedMeshRenderer>()
                    .Where(r => r.name == "Head" || r.name == "Body").ToArray();
                var original = skins.Select(r => r.sharedMaterials).ToArray();
                foreach (var source in original.SelectMany(m => m).Distinct())
                {
                    var copy = new Material(source);
                    copy.shader = Shader.Find("Voyage/Character/Layered");
                    copy.SetColor("_BaseColor", new Color(.98f, .92f, .89f));
                    copy.SetFloat("_PlayerSkinLighting", 1);
                    copy.EnableKeyword("_PLAYER_SKIN_LIGHTING");
                    skinCopies.Add(copy);
                }
                Shader.SetGlobalVector("_VoyageLookShape", new Vector4(.35f, .24f, .12f, 1));
                Shader.SetGlobalColor("_VoyageLookShadow", new Color(.82f, .86f, .94f));
                foreach (float hour in new[] { 8f, 12f, 16f })
                {
                    float angle = (hour - 6) * Mathf.PI / 12;
                    sun.transform.rotation = Quaternion.LookRotation(-new Vector3(Mathf.Cos(angle), Mathf.Sin(angle), .18f).normalized, Vector3.up);
                    for (int variant = 0; variant < 2; variant++)
                    {
                        for (int i = 0; i < skins.Length; i++)
                            skins[i].sharedMaterials = variant == 0 ? original[i] : original[i].Select(_ => skinCopies[0]).ToArray();
                        for (int warmup = 0; warmup < 3; warmup++) Capture();
                        Save(Capture(), $"Logs/PlayerShadows/skin-{hour}-{variant}.png");
                    }
                }
                Debug.Log("Skin lighting comparison rendered: original 0, candidate 1. Player assets unchanged.");
                return;
            }
            var report = new StringBuilder("512x512; real player prefab; 48 frames at 60 Hz equivalent on a 240-second sun cycle.\n");
            foreach (float start in new[] { 8f, 12f, 16f, 17.5f })
            {
                Color32[] previous = null, worstBefore = null, worstAfter = null;
                int worst = -1, worstFrame = -1;
                var csv = new StringBuilder("frame,changedOver15,maxChannelDelta,meanChannelDelta\n");
                for (int frame = 0; frame < 48; frame++)
                {
                    float hour = start + frame * 24f / (240 * 60);
                    float angle = (hour - 6) * Mathf.PI / 12;
                    Vector3 direction = new Vector3(Mathf.Cos(angle), Mathf.Sin(angle), .18f).normalized;
                    sun.transform.rotation = Quaternion.LookRotation(-direction, Vector3.up);
                    // Newly enabled skinned renderers need a render before their bounds and
                    // geometry are ready. Do not measure initialization as shadow motion.
                    if (frame == 0)
                        for (int warmup = 0; warmup < 3; warmup++) Capture();
                    var current = Capture();
                    if (previous != null)
                    {
                        int changed = 0, maximum = 0; long total = 0;
                        for (int i = 0; i < current.Length; i++)
                        {
                            int delta = Math.Max(Math.Abs(current[i].r - previous[i].r), Math.Max(Math.Abs(current[i].g - previous[i].g), Math.Abs(current[i].b - previous[i].b)));
                            if (delta > 15) changed++;
                            maximum = Math.Max(maximum, delta); total += delta;
                        }
                        csv.AppendLine($"{frame},{changed},{maximum},{(double)total/current.Length:F6}");
                        if (changed > worst) { worst = changed; worstFrame = frame; worstBefore = previous; worstAfter = current; }
                    }
                    previous = current;
                }
                string prefix = "Logs/PlayerShadows/hour-" + start.ToString(System.Globalization.CultureInfo.InvariantCulture);
                Save(worstBefore, prefix + "-before.png"); Save(worstAfter, prefix + "-after.png");
                File.WriteAllText(prefix + ".csv", csv.ToString());
                report.AppendLine($"hour={start}: worst frame={worstFrame}, pixels changing >15/255={worst}/{512*512}");
            }
            File.WriteAllText("Logs/PlayerShadows/report.txt", report.ToString()); Debug.Log(report.ToString());
        }
        finally
        {
            RenderSettings.sun = oldSun; RenderSettings.ambientMode = oldMode; RenderSettings.ambientLight = oldAmbient;
            RenderSettings.ambientSkyColor = oldSky;
            RenderSettings.ambientEquatorColor = oldEquator;
            RenderSettings.ambientGroundColor = oldGround;
            RenderSettings.ambientProbe = oldProbe;
            Shader.SetGlobalVector("_VoyageLookShape", oldShape);
            Shader.SetGlobalColor("_VoyageLookShadow", oldShadow);
            for (int i = 0; i < lights.Length; i++) if (lights[i] != null) lights[i].enabled = enabled[i];
            RenderTexture.active = savedTarget; camera.targetTexture = null;
            UnityEngine.Object.DestroyImmediate(root); UnityEngine.Object.DestroyImmediate(material);
            foreach (var copy in skinCopies) UnityEngine.Object.DestroyImmediate(copy);
            UnityEngine.Object.DestroyImmediate(texture); target.Release(); UnityEngine.Object.DestroyImmediate(target);
        }
    }
}
