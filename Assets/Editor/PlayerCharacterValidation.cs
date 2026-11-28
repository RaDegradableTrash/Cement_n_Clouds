using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class PlayerCharacterValidation
{
    [MenuItem("Tools/Player Character/Validate Player Only")]
    public static void Validate(){
        if(EditorApplication.isPlayingOrWillChangePlaymode)return;
        var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Prefabs/ExplorerPlayer.prefab");
        if(!prefab || !prefab.transform.Find("Player visual"))return;
        var root=UnityEngine.Object.Instantiate(prefab);root.hideFlags=HideFlags.HideAndDontSave;
        try {
            foreach(var b in root.GetComponents<MonoBehaviour>())b.enabled=false;
            var animator=root.GetComponentInChildren<Animator>();animator.enabled=false;
            var model=animator.gameObject;
            var clips=AssetDatabase.LoadAllAssetsAtPath(PlayerCharacterImport.ModelPath).OfType<AnimationClip>().Where(c=>!c.name.StartsWith("__preview__")).ToArray();
            var report=new StringBuilder();int missing=0,samples=0;
            foreach(var clip in clips){
                foreach(var binding in AnimationUtility.GetCurveBindings(clip))
                    if(binding.path.Length>0 && !model.transform.Find(binding.path)) {missing++;report.AppendLine("MISSING "+clip.name+" "+binding.path);}
                foreach(float fraction in new[]{0f,.25f,.5f,.75f,1f}) {
                    clip.SampleAnimation(model,clip.length*fraction);samples++;
                    foreach(var t in model.GetComponentsInChildren<Transform>())if(!float.IsFinite(t.position.sqrMagnitude))throw new InvalidOperationException("Nonfinite pose: "+clip.name);
                }
            }
            var skins=model.GetComponentsInChildren<SkinnedMeshRenderer>();
            foreach(var skin in skins){
                report.AppendLine($"{skin.name}: {skin.sharedMesh.vertexCount} vertices, {skin.sharedMesh.blendShapeCount} shape keys; weighted vertices={skin.sharedMesh.boneWeights.Count(w=>w.weight0+w.weight1+w.weight2+w.weight3>.99f)}");
            }
            report.AppendLine($"Clips={clips.Length}; sampled poses={samples}; missing binding paths={missing}; controller clips={animator.runtimeAnimatorController.animationClips.Distinct().Count()}");
            foreach(string name in new[]{"Idle","Walk","Run"}){
                var clip=clips.Single(c=>c.name==name);clip.SampleAnimation(model,clip.length*.25f);
                foreach(var skin in skins.Where(s=>s.name=="Clothes")) report.AppendLine(name+" clothing shape="+skin.GetBlendShapeWeight(0));
            }
            // Binding presence alone does not demonstrate that a tip actually moves.
            // Measure local motion (excluding inherited head motion) and its skin influence.
            foreach(var skin in skins.Where(s=>s.name.StartsWith("Hair"))) {
                var counts=skin.sharedMesh.GetBonesPerVertex();
                var weights=skin.sharedMesh.GetAllBoneWeights();
                var influenced=new int[skin.bones.Length];
                var strongest=new float[skin.bones.Length];
                int cursor=0,overFour=0;
                for(int v=0;v<counts.Length;v++) {
                    if(counts[v]>4)overFour++;
                    for(int j=0;j<counts[v];j++) {
                        var w=weights[cursor++];
                        if(w.weight>=.1f)influenced[w.boneIndex]++;
                        strongest[w.boneIndex]=Mathf.Max(strongest[w.boneIndex],w.weight);
                    }
                }
                report.AppendLine($"HAIR MESH {skin.name}: quality={skin.quality}, verticesOver4Influences={overFour}");
                for(int i=0;i<skin.bones.Length;i++) {
                    var bone=skin.bones[i];
                    if(!bone.name.StartsWith("Hair"))continue;
                    report.Append($"HAIR BONE {skin.name}/{bone.name}: verticesAtLeast10Percent={influenced[i]}, maxWeight={strongest[i]:F3}");
                    foreach(string action in new[]{"Idle","Walk","Run"}) {
                        var clip=clips.Single(c=>c.name==action);
                        clip.SampleAnimation(model,0);
                        var rotations=new System.Collections.Generic.List<Quaternion>();
                        int frames=Mathf.CeilToInt(clip.length*clip.frameRate);
                        float range=0;
                        for(int f=0;f<=frames;f++) {
                            clip.SampleAnimation(model,Mathf.Min(f/clip.frameRate,clip.length));
                            var rotation=bone.localRotation;
                            foreach(var previous in rotations)range=Mathf.Max(range,Quaternion.Angle(previous,rotation));
                            rotations.Add(rotation);
                        }
                        report.Append($", {action}LocalRange={range:F2}deg");
                    }
                    report.AppendLine();
                }
            }
            File.WriteAllText("Logs/PlayerCharacterValidation.txt",report.ToString());
            Debug.Log("Player validation: "+samples+" sampled poses; "+missing+" missing paths.");
        }finally{UnityEngine.Object.DestroyImmediate(root);}
    }
}
