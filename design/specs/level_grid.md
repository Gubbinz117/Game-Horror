File: Assets/Scripts/LevelGrid.cs
Purpose: tile-grid description of the test level plus A* path-finding (no NavMesh package available).
MonoBehaviour LevelGrid:
- public string[] rows; public float cell = 2f. Cell (x,z): x = column index, z = row index. Cell centre world pos = transform.position + new Vector3((x+0.5f)*cell, 0, (z+0.5f)*cell).
- Characters: '#' wall (not walkable); every other character is walkable ('.', 'S','W','C','M','P','B').
- public Vector3 CellCenter(int x,int z); public bool WorldToCell(Vector3 p, out int x, out int z) (false if outside grid);
  public bool Walkable(int x,int z) (false outside grid); public Vector3 Find(char c) -> centre of first cell containing c (Vector3.zero if none).
- public List<Vector3> FindPath(Vector3 from, Vector3 to): A* over cells, 8 directions, diagonal moves only if both side cells are walkable (no corner cutting), cost 1 / 1.414, octile heuristic. Returns cell centres from the first step to the goal (do not include the start cell), y = from.y. Returns null if no path or either point is outside the grid.
- public Vector3 RandomWalkable(): centre of a random walkable cell.
Use System.Collections.Generic only. Plain C# 7, no external packages.
