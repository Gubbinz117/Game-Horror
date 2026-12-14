using UnityEngine;

// Tile-grid description of a level ('#' wall; any other character walkable). Path-finding uses the baked NavMesh; this gives layout queries.
public class LevelGrid : MonoBehaviour
{
    public static LevelGrid Instance;
    public string[] rows;
    public float cell = 2f;

    void Awake() { Instance = this; }

    public Vector3 CellCenter(int x, int z) => transform.position + new Vector3((x + 0.5f) * cell, 0f, (z + 0.5f) * cell);
    public bool Walkable(int x, int z) => z >= 0 && z < rows.Length && x >= 0 && x < rows[z].Length && rows[z][x] != '#';

    public bool WorldToCell(Vector3 p, out int x, out int z)
    {
        var l = p - transform.position; x = Mathf.FloorToInt(l.x / cell); z = Mathf.FloorToInt(l.z / cell);
        return z >= 0 && z < rows.Length && x >= 0 && x < rows[z].Length;
    }

    public Vector3 Find(char c)
    {
        for (int z = 0; z < rows.Length; z++) { int x = rows[z].IndexOf(c); if (x >= 0) return CellCenter(x, z); }
        return Vector3.zero;
    }

    public Vector3 RandomWalkable()
    {
        for (int i = 0; i < 200; i++) { int z = Random.Range(0, rows.Length), x = Random.Range(0, rows[z].Length); if (Walkable(x, z)) return CellCenter(x, z); }
        return transform.position;
    }
}
