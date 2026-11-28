using System.Linq;
using UnityEditor;
using UnityEngine;
using Voyage.Exploration;

public sealed class PlayerGazePreview : EditorWindow
{
    PreviewRenderUtility preview;
    GameObject root;
    PlayerEyeController controller;
    Vector2 shift;
    float blink;
    bool showSocket=false;
    bool showHair=true;
    float viewAngle;
    [MenuItem("Tools/Player Character/Review Iris Translation")]
    static void Open()
    {
        PlayerEyeValidation.Validate();
        GetWindow<PlayerGazePreview>("Iris Translation").Show();
    }
    void OnDisable() { preview?.Cleanup(); preview=null; }
    void OnGUI()
    {
        if(preview==null)
        {
            preview=new PreviewRenderUtility();
            root=Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Prefabs/ExplorerPlayer.prefab"));
            controller=root.GetComponent<PlayerEyeController>();
            foreach(var behaviour in root.GetComponentsInChildren<MonoBehaviour>()) behaviour.enabled=false;
            root.GetComponentInChildren<Animator>().enabled=false;
            // Isolate the eyes for inspection; this affects only the preview clone.
            foreach(var renderer in root.GetComponentsInChildren<Renderer>())
                if(renderer.name.StartsWith("Hair")) renderer.enabled=false;
            preview.AddSingleGO(root);
            preview.camera.orthographic=true;
            preview.camera.orthographicSize=.65f;
            preview.camera.nearClipPlane=.01f;
            preview.camera.farClipPlane=50;
            Vector3 center=(controller.eyes[0].pivot.position+controller.eyes[1].pivot.position)*.5f;
            preview.camera.transform.position=center+root.transform.forward*4;
            preview.camera.transform.LookAt(center,root.transform.up);
            preview.lights[0].intensity=1.5f;
            preview.lights[0].transform.rotation=Quaternion.Euler(25,180,0);
            preview.lights[1].intensity=1;
            preview.ambientColor=Color.gray;
        }
        GUILayout.Label("All blue eye layers translate together; eyelids retain their authored shape.");
        using(new EditorGUILayout.HorizontalScope())
        {
            if(GUILayout.Button("Center")) shift=Vector2.zero;
            if(GUILayout.Button("Left")) shift=Vector2.left;
            if(GUILayout.Button("Right")) shift=Vector2.right;
            if(GUILayout.Button("Up")) shift=Vector2.up;
            if(GUILayout.Button("Down")) shift=Vector2.down;
        }
        blink=EditorGUILayout.Slider("Blink",blink,0,1);
        showSocket=EditorGUILayout.Toggle("Show eyelid socket",showSocket);
        showHair=EditorGUILayout.Toggle("Show hair",showHair);
        viewAngle=EditorGUILayout.Slider("View angle",viewAngle,-60,60);
        foreach(var renderer in root.GetComponentsInChildren<Renderer>())
            if(renderer.name.StartsWith("Hair")) renderer.enabled=showHair;
        Vector3 viewCenter=(controller.eyes[0].pivot.position+controller.eyes[1].pivot.position)*.5f;
        preview.camera.transform.position=viewCenter+Quaternion.AngleAxis(viewAngle,root.transform.up)*root.transform.forward*4;
        preview.camera.transform.LookAt(viewCenter,root.transform.up);
        foreach(var target in controller.blinkTargets)
            target.renderer.SetBlendShapeWeight(target.renderer.sharedMesh.GetBlendShapeIndex(target.shapeName),
                100*(target.useSquareRoot?Mathf.Sqrt(blink):blink));
        foreach(var eye in controller.eyes)
        {
            var mesh=eye.renderer.sharedMesh;
            var names=new[]{"GazeRight","GazeLeft","GazeUp","GazeDown"};
            float[] values={shift.x,-shift.x,shift.y,-shift.y};
            for(int i=0;i<4;i++) eye.renderer.SetBlendShapeWeight(mesh.GetBlendShapeIndex(names[i]),
                Mathf.Max(0,values[i])*100*(1-Mathf.Sqrt(blink)));
        }
        if(Event.current.type!=EventType.Repaint)return;
        var rect=new Rect(0,144,position.width,Mathf.Max(1,position.height-144));
        preview.BeginPreview(rect,GUIStyle.none);
        preview.Render(true);
        GUI.DrawTexture(rect,preview.EndPreview(),ScaleMode.StretchToFill,false);
        if(showSocket)
        {
            Handles.BeginGUI();
            Handles.color=Color.cyan;
            foreach(var eye in controller.eyes)
            {
                var line=new Vector3[97];
                for(int i=0;i<line.Length;i++)
                {
                    float angle=i*Mathf.PI*2/(line.Length-1);
                    var p=eye.socketCenter+Vector2.Scale(eye.socketRadius,new Vector2(Mathf.Cos(angle),Mathf.Sin(angle)));
                    var screen=preview.camera.WorldToViewportPoint(eye.pivot.TransformPoint(new Vector3(p.x,p.y,0)));
                    line[i]=new Vector3(rect.x+screen.x*rect.width,rect.y+(1-screen.y)*rect.height,0);
                }
                Handles.DrawAAPolyLine(2,line);
            }
            Handles.EndGUI();
        }
        Repaint();
    }
}
