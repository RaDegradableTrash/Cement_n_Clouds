using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Voyage.Rendering.Clouds;

public static class CloudOcclusionValidation
{
    [MenuItem("Tools/Player Character/Validate Cloud Occlusion")]
    static void Run()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Run outside Play mode.");
        var data = AssetDatabase.LoadAssetAtPath<UniversalRendererData>("Assets/Settings/PC_Renderer.asset");
        var feature = data.rendererFeatures.OfType<VolumetricCloudFeature>().Single();
        string settings = JsonUtility.ToJson(feature.settings);
        var root = new GameObject("Cloud occlusion verification") { hideFlags = HideFlags.HideAndDontSave };
        var camera = root.AddComponent<Camera>();
        camera.enabled = false;
        camera.clearFlags = CameraClearFlags.SolidColor;
        camera.backgroundColor = new Color(.02f, .04f, .08f);
        camera.cullingMask = 1 << 30;
        camera.nearClipPlane = .1f; camera.farClipPlane = 120000;
        camera.fieldOfView = 60; camera.orthographicSize = 3;
        var additional = camera.GetUniversalAdditionalCameraData();
        additional.renderPostProcessing = false;
        additional.requiresDepthTexture = true;
        var target = new RenderTexture(512, 512, 24, RenderTextureFormat.ARGB32);
        var pixels = new Texture2D(512, 512, TextureFormat.RGBA32, false);
        var material = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
        material.SetColor("_BaseColor", new Color(.8f, .02f, .02f));
        var foreground = GameObject.CreatePrimitive(PrimitiveType.Cube);
        foreground.hideFlags = HideFlags.HideAndDontSave;
        foreground.layer = 30;
        foreground.GetComponent<Renderer>().sharedMaterial = material;
        camera.targetTexture = target;
        var previousTarget = RenderTexture.active;
        var report = new StringBuilder();
        bool pass = true;
        Color32[] Capture()
        {
            camera.Render();
            RenderTexture.active = target;
            pixels.ReadPixels(new Rect(0, 0, 512, 512), 0, 0); pixels.Apply();
            return pixels.GetPixels32();
        }
        try
        {
            feature.settings.coverage = .95f;
            feature.settings.density = 2f;
            feature.settings.extinction = .01f;
            feature.settings.bottomHeight = 900;
            feature.settings.topHeight = 1800;
            feature.settings.resolutionScale = .25f;
            Directory.CreateDirectory("Logs/CloudOcclusion");
            for (int pose = 0; pose < 6; pose++)
            {
                bool above = pose % 3 == 1;
                bool thin = pose % 3 == 2;
                camera.orthographic = pose >= 3;
                camera.transform.SetPositionAndRotation(new Vector3(10000, above ? 2600 : 100, 10000),
                    Quaternion.Euler(above ? 35 : -35, 35, thin ? 23 : 0));
                foreground.transform.SetPositionAndRotation(camera.transform.position + camera.transform.forward * 5, camera.transform.rotation);
                foreground.transform.localScale = new Vector3(thin ? .08f : 2f, 2f, .1f);
                feature.settings.renderClouds = false;
                var baseline = Capture();
                feature.settings.renderClouds = true;
                var cloudy = Capture();
                int covered = 0, contaminated = 0, changedSky = 0, maxError = 0;
                for (int i = 0; i < baseline.Length; i++)
                {
                    var a = baseline[i]; var b = cloudy[i];
                    int error = Math.Abs(a.r - b.r) + Math.Abs(a.g - b.g) + Math.Abs(a.b - b.b);
                    if (a.r > 120 && a.g < 80 && a.b < 80)
                    {
                        covered++; maxError = Math.Max(maxError, error);
                        if (error > 3) contaminated++;
                    }
                    else if (error > 12) changedSky++;
                }
                bool valid = covered > 20 && contaminated == 0 && changedSky > 500;
                pass &= valid;
                report.AppendLine($"pose {pose} ortho={camera.orthographic} above={above} thin={thin}: foreground={covered}, contaminated={contaminated}, maxError={maxError}, changedSky={changedSky}, pass={valid}");
                File.WriteAllBytes($"Logs/CloudOcclusion/pose-{pose}.png", pixels.EncodeToPNG());
            }
            report.AppendLine(pass ? "PASS: distant clouds preserve foreground including thin edges." : "FAIL: inspect per-pose evidence.");
            File.WriteAllText("Logs/CloudOcclusion/report.txt", report.ToString());
            Debug.Log(report.ToString());
        }
        finally
        {
            JsonUtility.FromJsonOverwrite(settings, feature.settings);
            RenderTexture.active = previousTarget;
            camera.targetTexture = null;
            UnityEngine.Object.DestroyImmediate(foreground);
            UnityEngine.Object.DestroyImmediate(root);
            UnityEngine.Object.DestroyImmediate(material);
            UnityEngine.Object.DestroyImmediate(pixels);
            target.Release(); UnityEngine.Object.DestroyImmediate(target);
        }
    }
}
