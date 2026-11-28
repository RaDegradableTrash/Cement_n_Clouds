using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Voyage.Exploration;
using Object = UnityEngine.Object;

public static class UpdatedPlayerCharacterInstaller
{
    const string Folder = "Assets/PlayerCharacter";
    const string PlayerPath = "Assets/Resources/Prefabs/ExplorerPlayer.prefab";
    const string NpcPath = "Assets/Resources/Prefabs/NpcCapsule.prefab";

    [MenuItem("Tools/Player Character/Install Updated Player And Validate")]
    public static void InstallAndValidate()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode");
        UpdatedPlayerCharacterImport.ImportAndAudit();
        Install();
        PlayerEyeValidation.Validate();
    }

    [MenuItem("Tools/Player Character/Apply Imported Player And Validate %#k")]
    public static void ApplyImportedAndValidate()
    {
        Install();
        PlayerEyeValidation.Validate();
    }

    public static void Install()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode");
        byte[] npcBefore = File.ReadAllBytes(NpcPath);
        var modelAsset = AssetDatabase.LoadAssetAtPath<GameObject>(UpdatedPlayerCharacterImport.ModelPath);
        var imported = AssetDatabase.LoadAllAssetsAtPath(UpdatedPlayerCharacterImport.ModelPath).OfType<AnimationClip>()
            .Where(c => !c.name.StartsWith("__preview__")).ToDictionary(c => c.name);
        var original = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>("Assets/VoyageLullaby/VoyageLocomotion.controller");
        var controller = new AnimatorOverrideController(original);
        var overrides = new List<KeyValuePair<AnimationClip, AnimationClip>>();
        controller.GetOverrides(overrides);
        if (!AssetDatabase.IsValidFolder(Folder + "/Animations")) AssetDatabase.CreateFolder(Folder, "Animations");
        AssetDatabase.StartAssetEditing();
        try
        {
        for (int i = 0; i < overrides.Count; i++)
        {
            var old = overrides[i].Key;
            string name = old.name.StartsWith("VOY_") ? old.name.Substring(4) : old.name;
            if (!imported.TryGetValue(name, out var source)) throw new InvalidOperationException("Missing replacement clip: " + name);
            var clip = Object.Instantiate(source);
            clip.name = name;
            foreach (var binding in AnimationUtility.GetCurveBindings(clip))
            {
                string leaf = binding.path.Split('/').Last();
                if (leaf == "EyeLeft" || leaf == "EyeRight" || leaf == "Eyebrows" || leaf == "UpperLidLine")
                    AnimationUtility.SetEditorCurve(clip, binding, null);
            }
            string path = Folder + "/Animations/" + name + ".anim";
            var saved = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
            if (saved == null) { AssetDatabase.CreateAsset(clip, path); saved = clip; }
            else { EditorUtility.CopySerialized(clip, saved); Object.DestroyImmediate(clip); }
            overrides[i] = new KeyValuePair<AnimationClip, AnimationClip>(old, saved);
        }
        }
        finally { AssetDatabase.StopAssetEditing(); }
        controller.ApplyOverrides(overrides);
        string controllerPath = Folder + "/PlayerLocomotion.overrideController";
        var savedController = AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(controllerPath);
        if (savedController == null) { AssetDatabase.CreateAsset(controller, controllerPath); savedController = controller; }
        else { EditorUtility.CopySerialized(controller, savedController); Object.DestroyImmediate(controller); }

        var root = PrefabUtility.LoadPrefabContents(PlayerPath);
        try
        {
            var previous = root.GetComponentInChildren<Animator>();
            var reviewedMaterials = previous.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                .GroupBy(r => r.name).ToDictionary(g => g.Key, g => g.First().sharedMaterials);
            if (previous != null) Object.DestroyImmediate(previous.gameObject);
            var model = (GameObject)PrefabUtility.InstantiatePrefab(modelAsset, root.transform);
            PrefabUtility.UnpackPrefabInstance(model, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            model.name = "Player visual";
            // FBX node defaults can contain the exporter's last sampled pose.
            // Restore bind transforms before attaching gaze pivots or fitting bounds.
            var bindWorld = new Dictionary<Transform, Matrix4x4>();
            foreach (var skin in model.GetComponentsInChildren<SkinnedMeshRenderer>())
                for (int i = 0; i < skin.bones.Length; i++)
                    if (!bindWorld.ContainsKey(skin.bones[i]))
                        bindWorld.Add(skin.bones[i], skin.transform.localToWorldMatrix * skin.sharedMesh.bindposes[i].inverse);
            int Depth(Transform t) { int depth = 0; while (t.parent != null) { depth++; t = t.parent; } return depth; }
            foreach (var pair in bindWorld.OrderBy(p => Depth(p.Key)))
            {
                var local = pair.Key.parent.worldToLocalMatrix * pair.Value;
                pair.Key.SetLocalPositionAndRotation(local.GetColumn(3), local.rotation);
                pair.Key.localScale = local.lossyScale;
            }
            var bones = model.GetComponentsInChildren<Transform>(true);
            var feet = bones.Single(t => t.name == "Foot.R");
            var toe = bones.Single(t => t.name == "Toe.R");
            var forward = Vector3.ProjectOnPlane(toe.position - feet.position, Vector3.up);
            if (forward.sqrMagnitude < .00001f) throw new InvalidOperationException("Invalid forward axis");
            model.transform.rotation = Quaternion.FromToRotation(forward.normalized, Vector3.forward) * model.transform.rotation;
            var renderers = model.GetComponentsInChildren<Renderer>();
            if (!AssetDatabase.IsValidFolder(Folder + "/Materials")) AssetDatabase.CreateFolder(Folder, "Materials");
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) throw new InvalidOperationException("URP Lit shader missing");
            var materials = new Dictionary<Material, Material>();
            foreach (var renderer in renderers)
                renderer.sharedMaterials = renderer.sharedMaterials.Select(source =>
                {
                    if (source == null) throw new InvalidOperationException("Missing material on " + renderer.name);
                    if (materials.TryGetValue(source, out var converted)) return converted;
                    string materialPath = Folder + "/Materials/" + source.name.Replace('/', '_') + ".mat";
                    converted = AssetDatabase.LoadAssetAtPath<Material>(materialPath);
                    if (converted == null) { converted = new Material(shader); AssetDatabase.CreateAsset(converted, materialPath); }
                    converted.shader = shader;
                    converted.SetColor("_BaseColor", source.HasProperty("_BaseColor") ? source.GetColor("_BaseColor") : source.color);
                    converted.SetFloat("_Smoothness", .25f);
                    converted.SetFloat("_Metallic", 0);
                    EditorUtility.SetDirty(converted);
                    materials.Add(source, converted);
                    return converted;
                }).ToArray();
            Bounds Bounds()
            {
                var bounds = new Bounds(); bool first = true;
                foreach (var renderer in renderers)
                {
                    Mesh mesh = renderer is SkinnedMeshRenderer skin ? skin.sharedMesh : renderer.GetComponent<MeshFilter>()?.sharedMesh;
                    if (mesh == null) continue;
                    foreach (var vertex in mesh.vertices)
                    {
                        Vector3 point = renderer.transform.TransformPoint(vertex);
                        if (first) { bounds = new Bounds(point, Vector3.zero); first = false; } else bounds.Encapsulate(point);
                    }
                }
                return bounds;
            }
            // Retain the main project's reviewed body/clothes/hair materials.
            foreach (var renderer in renderers)
                if (renderer.name != "EyeLeft" && renderer.name != "EyeRight" && reviewedMaterials.TryGetValue(renderer.name, out var reviewed))
                    renderer.sharedMaterials = reviewed;
            // Bake the gradient coordinate in the NEW hair's rest space;
            // never replace it with a mesh from the obsolete player export.
            var hair = model.GetComponentsInChildren<SkinnedMeshRenderer>()
                .Where(r => r.name.StartsWith("Hair", StringComparison.Ordinal)).ToArray();
            var hairHeights = hair.Select(r => r.sharedMesh.vertices.Select(v =>
                model.transform.InverseTransformPoint(r.transform.TransformPoint(v)).y).ToArray()).ToArray();
            float low = hairHeights.SelectMany(h => h).Min(), high = hairHeights.SelectMany(h => h).Max();
            for (int h = 0; h < hair.Length; h++)
            {
                var mesh = Object.Instantiate(hair[h].sharedMesh);
                mesh.SetUVs(3, hairHeights[h].Select(y => new Vector2(Mathf.InverseLerp(low, high, y), 1)).ToList());
                string path = Folder + "/" + hair[h].name + "RestGradient.asset";
                var saved = AssetDatabase.LoadAssetAtPath<Mesh>(path);
                if (saved == null) { AssetDatabase.CreateAsset(mesh, path); saved = mesh; }
                else { EditorUtility.CopySerialized(mesh, saved); Object.DestroyImmediate(mesh); }
                hair[h].sharedMesh = saved;
            }
            var bounds = Bounds();
            model.transform.localScale *= root.GetComponent<CharacterController>().height / bounds.size.y;
            bounds = Bounds();
            model.transform.position -= new Vector3(bounds.center.x, bounds.min.y, bounds.center.z);
            var animator = model.GetComponent<Animator>() ?? model.AddComponent<Animator>();
            animator.runtimeAnimatorController = savedController;
            animator.applyRootMotion = false;
            root.GetComponent<CharacterLocomotionAnimator>().animator = animator;
            var grounding = root.GetComponent<CharacterGrounding>();
            if (grounding != null) grounding.animator = animator;
            var eyeControl = root.GetComponent<PlayerEyeController>() ?? root.AddComponent<PlayerEyeController>();
            eyeControl.characterForward = root.transform;
            var headBone = bones.Single(t => t.name == "Head" && t.GetComponent<Renderer>() == null);
            var frame = new GameObject("Gaze frame").transform;
            frame.SetPositionAndRotation(headBone.position, root.transform.rotation);
            frame.SetParent(headBone, true);
            eyeControl.head = frame;
            var skins = model.GetComponentsInChildren<SkinnedMeshRenderer>();
            eyeControl.blinkTargets = new[] { "EyeLeft", "EyeRight", "UpperLidLine", "Eyebrows" }.Select(name =>
            {
                var skin = skins.Single(s => s.name == name);
                string shape = Enumerable.Range(0, skin.sharedMesh.blendShapeCount).Select(skin.sharedMesh.GetBlendShapeName)
                    .Single(n => n.EndsWith(name.StartsWith("Eye") && name != "Eyebrows" ? "BlinkSquash" : "BlinkBrow"));
                return new PlayerEyeController.BlinkTarget { renderer = skin, shapeName = shape, useSquareRoot = name != "Eyebrows" };
            }).ToArray();
            eyeControl.eyes = new[] { "EyeLeft", "EyeRight" }.Select(name =>
            {
                var skin = skins.Single(s => s.name == name);
                var eye = skin.transform;
                var pivot = new GameObject(name + " gaze").transform;
                pivot.SetPositionAndRotation(eye.TransformPoint(skin.sharedMesh.bounds.center), frame.rotation);
                pivot.SetParent(frame, true);
                var mesh = Object.Instantiate(skin.sharedMesh);
                mesh.name = name + " gaze mesh";
                mesh.bindposes = new[] { pivot.worldToLocalMatrix * eye.localToWorldMatrix };
                mesh.boneWeights = Enumerable.Repeat(new BoneWeight { boneIndex0 = 0, weight0 = 1 }, mesh.vertexCount).ToArray();
                string meshPath = Folder + "/" + name + "Gaze.asset";
                var savedMesh = AssetDatabase.LoadAssetAtPath<Mesh>(meshPath);
                if (savedMesh == null) { AssetDatabase.CreateAsset(mesh, meshPath); savedMesh = mesh; }
                else { EditorUtility.CopySerialized(mesh, savedMesh); Object.DestroyImmediate(mesh); }
                skin.sharedMesh = savedMesh;
                skin.bones = new[] { pivot };
                skin.rootBone = eye;
                var gazeBounds = savedMesh.bounds;
                gazeBounds.Expand(gazeBounds.size * .5f);
                skin.localBounds = gazeBounds;
                Vector3 radius = Vector3.zero;
                foreach (var vertex in savedMesh.vertices)
                {
                    Vector3 local = pivot.InverseTransformPoint(eye.TransformPoint(vertex));
                    radius = Vector3.Max(radius, new Vector3(Mathf.Abs(local.x), Mathf.Abs(local.y), Mathf.Abs(local.z)));
                }
                return new PlayerEyeController.EyeTarget { pivot = pivot, surfaceRadius = radius };
            }).ToArray();
            PlayerEyeTranslationSetup.Configure(root);
            PrefabUtility.SaveAsPrefabAsset(root, PlayerPath);
        }
        finally { PrefabUtility.UnloadPrefabContents(root); }
        AssetDatabase.SaveAssets();
        if (!npcBefore.SequenceEqual(File.ReadAllBytes(NpcPath))) throw new InvalidOperationException("NPC was modified");
        Debug.Log("PLAYER_INSTALL_OK: NPC unchanged; blink curves removed from locomotion clips");
    }
}
