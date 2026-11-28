using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Voyage.Exploration;
using Object = UnityEngine.Object;

public static class PlayerEyeTranslationSetup
{
    static void FitSocket(PlayerEyeController controller, PlayerEyeController.EyeTarget eye,
        SkinnedMeshRenderer lid, Vector3[] iris)
    {
        // Fit the middle of the actual upper-lid ribbon, not the circular eye disk.
        // Each ribbon is assigned to its closest eye before measuring its arc.
        var vertices=lid.sharedMesh.vertices.Select(lid.transform.TransformPoint)
            .Where(p=>controller.eyes.OrderBy(e=>(e.pivot.position-p).sqrMagnitude).First()==eye)
            .Select(eye.pivot.InverseTransformPoint).ToArray();
        float left=vertices.Min(p=>p.x), right=vertices.Max(p=>p.x);
        float cx=(left+right)*.5f, half=(right-left)*.5f;
        var samples=Enumerable.Range(1,15).Select(bin=>
        {
            float x=left+(right-left)*bin/16f;
            var near=vertices.OrderBy(p=>Mathf.Abs(p.x-x)).Take(12).ToArray();
            return new Vector2(near.Average(p=>p.x),(near.Min(p=>p.y)+near.Max(p=>p.y))*.5f);
        }).ToArray();
        System.IO.File.WriteAllLines("Library/EyeSocketMeasurements.txt",
            samples.Select(p=>$"lid {p.x:R} {p.y:R}").Concat(iris.Select(p=>$"eye {p.x:R} {p.y:R} {p.z:R}")));
        float best=float.PositiveInfinity;
        for(int iy=0;iy<=80;iy++)
        for(int ix=0;ix<=30;ix++)
        {
            float cy=Mathf.Lerp(-half*.65f,half*.1f,iy/80f);
            float rx=half*Mathf.Lerp(1,1.35f,ix/30f);
            float sum=0, denom=0;
            foreach(var p in samples)
            {
                float f=Mathf.Sqrt(Mathf.Max(0,1-Mathf.Pow((p.x-cx)/rx,2)));
                sum+=f*(p.y-cy); denom+=f*f;
            }
            float ry=sum/denom;
            if(ry<=0 || rx/ry<1.25f) continue;
            if(iris.Any(p=>Mathf.Pow((p.x-cx)/rx,2)+Mathf.Pow((p.y-cy)/ry,2)>.955f*.955f)) continue;
            float error=samples.Sum(p=>Mathf.Pow(cy+ry*Mathf.Sqrt(Mathf.Max(0,1-Mathf.Pow((p.x-cx)/rx,2)))-p.y,2));
            if(error>=best) continue;
            best=error; eye.socketCenter=new Vector2(cx,cy); eye.socketRadius=new Vector2(rx,ry);
        }
        if(float.IsInfinity(best)) throw new InvalidOperationException("Cannot fit upper eyelid.");
    }
    [MenuItem("Tools/Player Character/Use Iris Translation And Validate")]
    public static void Upgrade()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode first.");
        const string path = "Assets/Resources/Prefabs/ExplorerPlayer.prefab";
        var root = PrefabUtility.LoadPrefabContents(path);
        try { Configure(root); PrefabUtility.SaveAsPrefabAsset(root, path); }
        finally { PrefabUtility.UnloadPrefabContents(root); }
        AssetDatabase.SaveAssets();
        PlayerEyeValidation.Validate();
        Debug.Log("IRIS_TRANSLATION_OK: fixed sockets; bounded pupil/iris translation; blink preserved.");
    }

    public static void Configure(GameObject root)
    {
        var controller = root.GetComponent<PlayerEyeController>();
        var skins = root.GetComponentsInChildren<SkinnedMeshRenderer>();
        var lid=skins.Single(s=>s.name=="UpperLidLine");
        foreach (var target in controller.eyes)
        {
            string name = target.pivot.name.Replace(" gaze", "");
            var skin = skins.Single(s => s.name == name);
            // Always start from the untouched blink mesh, making the upgrade idempotent.
            var source = AssetDatabase.LoadAssetAtPath<Mesh>("Assets/PlayerCharacter/" + name + "Gaze.asset");
            var mesh = Object.Instantiate(source);
            mesh.name = name + "Translation";
            if(mesh.subMeshCount != skin.sharedMaterials.Length)
                throw new InvalidOperationException("Eye material slots do not match mesh: " + name);
            var moving = Enumerable.Range(0, mesh.vertexCount).ToArray();
            var toSocket = target.pivot.worldToLocalMatrix * skin.transform.localToWorldMatrix;
            var fromSocket = toSocket.inverse;
            var points = mesh.vertices.Select(v => toSocket.MultiplyPoint3x4(v)).ToArray();
            FitSocket(controller,target,lid,points);
            // Preserve every authored layer and blink. All blue rings move together.
            var pLeft=points.OrderBy(p=>p.x).First();
            var pRight=points.OrderByDescending(p=>p.x).First();
            var pTop=points.OrderByDescending(p=>p.y).First();
            var normal=Vector3.Cross(pRight-pLeft,pTop-pLeft);
            if(Mathf.Abs(normal.z)<1e-8f) throw new InvalidOperationException("Eye plane is degenerate");
            float Depth(Vector2 p)=>pLeft.z-(normal.x*(p.x-pLeft.x)+normal.y*(p.y-pLeft.y))/normal.z;
            var directions = new[] { Vector2.right, Vector2.left, Vector2.up, Vector2.down };
            var names = new[] { "GazeRight", "GazeLeft", "GazeUp", "GazeDown" };
            for (int d=0; d<4; d++)
            {
                var delta = new Vector3[mesh.vertexCount];
                bool Inside(float distance)=>moving.All(i=>
                {
                    var p=(Vector2)points[i]+directions[d]*distance-target.socketCenter;
                    return p.x*p.x/(target.socketRadius.x*target.socketRadius.x)+
                        p.y*p.y/(target.socketRadius.y*target.socketRadius.y)<.97f*.97f;
                });
                if(!Inside(0)) throw new InvalidOperationException("Authored iris exceeds the fitted eyelid socket: "+name);
                float low=0,high=target.socketRadius.magnitude;
                for(int iteration=0;iteration<24;iteration++)
                { float mid=(low+high)*.5f; if(Inside(mid)) low=mid; else high=mid; }
                // 0.7 leaves diagonal combinations inside the convex socket too.
                Vector2 offset=directions[d]*low*.7f;
                foreach (int i in moving)
                {
                    Vector2 before = points[i];
                    Vector3 shift = new Vector3(offset.x, offset.y, Depth(before+offset)-Depth(before));
                    delta[i] = fromSocket.MultiplyVector(shift);
                }
                mesh.AddBlendShapeFrame(names[d], 100, delta, null, null);
            }
            mesh.RecalculateBounds();
            string path = "Assets/PlayerCharacter/" + mesh.name + ".asset";
            var saved = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (saved == null) { AssetDatabase.CreateAsset(mesh,path); saved=mesh; }
            else { EditorUtility.CopySerialized(mesh,saved); Object.DestroyImmediate(mesh); }
            skin.sharedMesh=saved;
            target.renderer=skin;
            foreach (var blink in controller.blinkTargets)
                if (blink.renderer == skin) skin.SetBlendShapeWeight(saved.GetBlendShapeIndex(blink.shapeName),0);
            Debug.Log($"EYELID_SOCKET {name}: center={target.socketCenter:F4}, radius={target.socketRadius:F4}; iris shape unchanged.");
        }
        foreach (var blink in controller.blinkTargets)
            blink.renderer.SetBlendShapeWeight(blink.renderer.sharedMesh.GetBlendShapeIndex(blink.shapeName), 0);
    }
}
