using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

public static class UpdatedPlayerCharacterImport
{
    public const string ModelPath = "Assets/PlayerCharacter/PlayerCharacter.fbx";

    public static void ImportAndAudit()
    {
        AssetDatabase.ImportAsset(ModelPath, ImportAssetOptions.ForceSynchronousImport);
        var importer = (ModelImporter)AssetImporter.GetAtPath(ModelPath);
        if (importer == null) throw new InvalidOperationException("Player FBX missing");
        importer.animationType = ModelImporterAnimationType.Generic;
        importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
        importer.importAnimation = true;
        importer.importBlendShapes = true;
        importer.importCameras = false;
        importer.importLights = false;
        importer.optimizeGameObjects = false;
        importer.animationCompression = ModelImporterAnimationCompression.Off;
        var settings = importer.defaultClipAnimations;
        foreach (var clip in settings)
        {
            clip.name = clip.name.Split('|').Last();
            clip.loopTime = clip.name == "Idle" || clip.name == "Walk" || clip.name == "Run" ||
                clip.name.EndsWith("_Hold") || clip.name.EndsWith("Loop") || clip.name.Contains("Loop_Lead");
            clip.loopPose = clip.loopTime;
            clip.lockRootRotation = clip.lockRootPositionXZ = clip.lockRootHeightY = true;
            clip.keepOriginalOrientation = clip.keepOriginalPositionXZ = clip.keepOriginalPositionY = true;
        }
        importer.clipAnimations = settings;
        importer.SaveAndReimport();
        var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
        var transforms = model.GetComponentsInChildren<Transform>(true);
        var skins = model.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        var clips = AssetDatabase.LoadAllAssetsAtPath(ModelPath).OfType<AnimationClip>()
            .Where(c => !c.name.StartsWith("__preview__")).ToArray();
        string report = "Transforms\n" + string.Join("\n", transforms.Select(t =>
            $"{AnimationUtility.CalculateTransformPath(t, model.transform)} p={t.localPosition} r={t.localEulerAngles}")) +
            "\nMeshes\n" + string.Join("\n", skins.Select(s =>
                $"{s.name}: vertices={s.sharedMesh.vertexCount}, bones={s.bones.Length}, shapes=" +
                string.Join(",", Enumerable.Range(0, s.sharedMesh.blendShapeCount).Select(s.sharedMesh.GetBlendShapeName)))) +
            "\nClips\n" + string.Join("\n", clips.Select(c => $"{c.name}: {c.length:F3}s"));
        Directory.CreateDirectory("Library");
        File.WriteAllText("Library/UpdatedPlayerCharacterImportAudit.txt", report);
        foreach (string name in new[] { "EyeLeft", "EyeRight", "UpperLidLine", "Eyebrows" })
        {
            var skin = skins.Single(s => s.name == name);
            if (skin.sharedMesh.blendShapeCount == 0) throw new InvalidOperationException(name + " lost blink shape");
        }
        if (transforms.Any(t => t.name == "Rig.001")) throw new InvalidOperationException("Duplicate was exported");
        foreach (string name in new[] { "Idle", "Walk", "Run" })
            if (!clips.Any(c => c.name == name)) throw new InvalidOperationException("Missing " + name);
        Debug.Log("PLAYER_IMPORT_AUDIT_OK " + clips.Length + " clips; independent eye shapes retained");
    }
}
