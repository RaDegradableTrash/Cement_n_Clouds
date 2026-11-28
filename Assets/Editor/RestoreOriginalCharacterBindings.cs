using System.IO;
using UnityEditor;

// One-shot repair of prefab bindings after restoring the original FBX backup.
public static class RestoreOriginalCharacterBindings
{
    [InitializeOnLoadMethod]
    static void PendingRestore()
    {
        if (!File.Exists("Logs/RestoreOriginalCharacter.request")) return;
        EditorApplication.delayCall += () =>
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) return;
            File.Delete("Logs/RestoreOriginalCharacter.request");
            EditorApplication.ExecuteMenuItem("Window/General/Scene");
            VoyageCharacterInstaller.RefreshPrefabs();
            File.WriteAllText("Logs/OriginalCharacterRestored.txt", "Original FBX restored; player and NPC prefab bindings refreshed.\n");
            EditorApplication.ExecuteMenuItem("Voyage/Validate Lullaby Character");
        };
    }
}
