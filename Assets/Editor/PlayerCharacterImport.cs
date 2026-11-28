using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class PlayerCharacterImport
{
    public const string ModelPath = "Assets/Characters/Player/PlayerCharacter.fbx";
    [MenuItem("Tools/Player Character/Inspect Import")]
    public static void Inspect()
    {
        if (EditorApplication.isCompiling || EditorApplication.isPlayingOrWillChangePlaymode) return;
        var importer = AssetImporter.GetAtPath(ModelPath) as ModelImporter;
        if (importer == null) return;
        if (importer.userData != "PlayerImport-v1")
        {
            importer.animationType = ModelImporterAnimationType.Generic;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.importAnimation = true;
            importer.importCameras = importer.importLights = false;
            importer.animationCompression = ModelImporterAnimationCompression.Off;
            importer.optimizeGameObjects = false;
            importer.isReadable = true;
            var clips = importer.defaultClipAnimations;
            foreach (var clip in clips)
            {
                clip.name = clip.name.Split('|').Last();
                clip.loopTime = new[]{"Idle","Walk","Run"}.Contains(clip.name) || clip.name.EndsWith("_Hold") || clip.name.EndsWith("Loop") || clip.name.Contains("Loop_Lead");
                clip.loopPose = clip.loopTime;
                clip.lockRootRotation = clip.lockRootPositionXZ = clip.lockRootHeightY = true;
                clip.keepOriginalOrientation = clip.keepOriginalPositionXZ = clip.keepOriginalPositionY = true;
            }
            importer.clipAnimations = clips;
            importer.userData = "PlayerImport-v1";
            importer.SaveAndReimport();
        }
        var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
        var report = new StringBuilder();
        foreach (var skin in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            report.AppendLine($"MESH {skin.name}: vertices={skin.sharedMesh.vertexCount} bones={skin.bones.Length} shapes={skin.sharedMesh.blendShapeCount} bounds={skin.sharedMesh.bounds} materials={string.Join(",",skin.sharedMaterials.Select(m=>m ? m.name : "null"))}");
        var actions = AssetDatabase.LoadAllAssetsAtPath(ModelPath).OfType<AnimationClip>().Where(c=>!c.name.StartsWith("__preview__")).ToArray();
        report.AppendLine("CLIPS " + actions.Length);
        foreach (var clip in actions) report.AppendLine($"{clip.name} seconds={clip.length} bindings={AnimationUtility.GetCurveBindings(clip).Length}");
        foreach (var clip in actions.Where(c=>new[]{"Idle","Walk","Run"}.Contains(c.name)))
            foreach (var binding in AnimationUtility.GetCurveBindings(clip).Where(b=>b.type==typeof(SkinnedMeshRenderer)))
            {
                var curve=AnimationUtility.GetEditorCurve(clip,binding);
                report.AppendLine($"SHAPE {clip.name} {binding.path} {binding.propertyName} min={curve.keys.Min(k=>k.value)} max={curve.keys.Max(k=>k.value)}");
            }
        Directory.CreateDirectory("Logs");
        File.WriteAllText("Logs/PlayerCharacterImport.txt",report.ToString());
        Debug.Log("Player character import inspected: " + actions.Length + " clips.");
    }
}
