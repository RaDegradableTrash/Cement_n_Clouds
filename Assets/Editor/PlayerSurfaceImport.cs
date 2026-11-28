using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

// The animated export keeps clothing morphs; this export supplies Blender's
// evaluated subdivision surfaces for meshes that have no morph targets.
public class PlayerSurfaceImport : AssetPostprocessor
{
    public override uint GetVersion() => 1;

    public const string SurfacePath = "Assets/Characters/Player/PlayerSurface.fbx";
    void OnPreprocessModel()
    {
        if (assetPath != SurfacePath) return;
        var importer = (ModelImporter)assetImporter;
        importer.animationType = ModelImporterAnimationType.Generic;
        importer.importAnimation = false;
        importer.importCameras = importer.importLights = false;
        importer.optimizeGameObjects = false;
        importer.isReadable = true;
    }

    // Store the common rest-height gradient in UV4. Skinning must move the
    // colour with the strand, rather than recomputing it from posed positions.
    void OnPostprocessModel(GameObject model)
    {
        if (assetPath != SurfacePath) return;
        var hair = model.GetComponentsInChildren<SkinnedMeshRenderer>(true)
            .Where(r => r.name.StartsWith("Hair", StringComparison.Ordinal)).ToArray();
        var heights = hair.Select(r => r.sharedMesh.vertices.Select(v =>
            model.transform.InverseTransformPoint(r.transform.TransformPoint(v)).y).ToArray()).ToArray();
        if (heights.Length == 0) return;
        float low = heights.SelectMany(h => h).Min(), high = heights.SelectMany(h => h).Max();
        for (int i = 0; i < hair.Length; i++)
            hair[i].sharedMesh.SetUVs(3, heights[i].Select(h =>
                new Vector2(Mathf.InverseLerp(low, high, h), 1f)).ToList());
        Debug.Log($"Player hair rest gradient: {hair.Length} meshes, common height {low:F4}..{high:F4}");
    }

    [MenuItem("Tools/Player Character/Reimport Hair Rest Gradient")]
    static void ReimportHairGradient()
    {
        AssetDatabase.ImportAsset(SurfacePath, ImportAssetOptions.ForceUpdate);
    }

    public static void Apply(GameObject model)
    {
        var source = AssetDatabase.LoadAssetAtPath<GameObject>(SurfacePath);
        if (!source) throw new InvalidOperationException("PlayerSurface.fbx is required.");
        var surfaces = source.GetComponentsInChildren<SkinnedMeshRenderer>(true).ToDictionary(s => s.name);
        var report = new StringBuilder();
        foreach (var target in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
        {
            if (target.name == "Clothes") continue;
            var surface = surfaces[target.name];
            var targetBones = target.bones.ToDictionary(b => b.name);
            var mapped = surface.bones.Select(b => targetBones[b.name]).ToArray();
            // Reject mismatched bind spaces instead of silently distorting the model.
            for (int i = 0; i < mapped.Length; i++)
            {
                int oldIndex = Array.IndexOf(target.bones, mapped[i]);
                var a = target.sharedMesh.bindposes[oldIndex];
                var b = surface.sharedMesh.bindposes[i];
                for (int j = 0; j < 16; j++)
                    if (Mathf.Abs(a[j] - b[j]) > .001f)
                        throw new InvalidOperationException($"Bind pose mismatch: {target.name}/{mapped[i].name}");
            }
            report.AppendLine($"{target.name}: {target.sharedMesh.vertexCount} -> {surface.sharedMesh.vertexCount} vertices; bind poses matched");
            target.sharedMesh = surface.sharedMesh;
            target.bones = mapped;
            target.localBounds = surface.localBounds;
            target.quality = SkinQuality.Bone4;
        }
        Directory.CreateDirectory("Logs");
        File.WriteAllText("Logs/PlayerSurface.txt", report.ToString());
    }

    [MenuItem("Tools/Player Character/Update Player Surfaces")]
    static void UpdateSurfaces()
    {
        const string path = "Assets/Resources/Prefabs/ExplorerPlayer.prefab";
        if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode first.");
        var root = PrefabUtility.LoadPrefabContents(path);
        try
        {
            Apply(root.GetComponentInChildren<Animator>().gameObject);
            PrefabUtility.SaveAsPrefabAsset(root, path);
            Debug.Log("Player subdivision surfaces updated; clothing morph and NPC unchanged.");
        }
        finally { PrefabUtility.UnloadPrefabContents(root); }
    }
}
