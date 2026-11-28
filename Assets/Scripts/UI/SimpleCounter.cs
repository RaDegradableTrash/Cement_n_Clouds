using UnityEngine;

/// <summary>
/// A small counter that can be called from other scripts or Unity UI buttons.
/// </summary>
public sealed class SimpleCounter : MonoBehaviour
{
    [SerializeField] int value;

    public int Value => value;

    public void Increment()
    {
        value++;
    }

    public void Decrement()
    {
        value--;
    }

    public void Add(int amount)
    {
        value += amount;
    }

    public void ResetCounter()
    {
        value = 0;
    }
}
