using UnityEditor;
using UnityEngine;

[InitializeOnLoad]
public static class VehicleImpactRuntimeValidation
{
    const string Pending = "Player.ImpactValidation";
    static VehicleImpactRuntimeValidation() => EditorApplication.update += Poll;
    [MenuItem("Tools/Player Character/Validate Physical Impacts")]
    static void Run()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode) return;
        SessionState.SetBool(Pending, true);
        EditorApplication.isPlaying = true;
    }
    static void Poll()
    {
        if (!SessionState.GetBool(Pending, false) || !EditorApplication.isPlaying || EditorApplication.isCompiling) return;
        SessionState.SetBool(Pending, false);
        new GameObject("Physical impact verification").AddComponent<VehicleImpactRuntimeProbe>();
    }
}
