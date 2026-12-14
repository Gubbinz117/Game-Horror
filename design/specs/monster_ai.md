File: Assets/Scripts/MonsterAI.cs
Purpose: simple horror monster brain for Bloodstrike. Depends on LevelGrid (FindObjectOfType via UnityEngine.Object.FindFirstObjectByType<LevelGrid>()) and FirstPersonPlayer.Instance, and an Animator on the same object with params: Speed(float) Turn(float) Back(bool) Attack(trigger) Roar(trigger) Hit(trigger) Dead(bool). Animator state names: Locomotion, WalkBack, TurnL, TurnR, Spawn, Attack, Roar, Hit, Death. [RequireComponent(typeof(Animator))].
Constants: WalkMps=0.4167f, RunMps=1.34f, TurnDegPerSec=80f. Speed param: 1 = walk, 2.5 = run (ease it with MoveTowards at 6/s). Movement only when the current state is Locomotion/WalkBack/TurnL/TurnR (not while Spawn/Attack/Roar/Hit/Death are playing).
Following a path (List<Vector3> from LevelGrid.FindPath): look at the first waypoint (ignore y). Angle = signed yaw to it. If |angle| > 35: Speed target 0 and rotate at TurnDegPerSec while setting Turn param to sign(angle) (MoveTowards 8/s); else rotate toward it at TurnDegPerSec, Turn param 0, set Speed target (1 walk / 2.5 run) and translate transform.forward at the matching ground speed (walk: speed*WalkMps; run: lerp WalkMps..RunMps). Remove waypoint when within 0.4 m.
States (enum): Wander, Chase, Search.
- Wander: pick LevelGrid.RandomWalkable() at least 8 m away, path to it at walk speed. On arrival idle 2-5 s (random), 25% chance trigger Roar during the idle. Then pick another.
- Sees player: distance < 14, angle between transform.forward and the player < 70, and no wall: Physics.Linecast from chest height (y+1.5) to player cam position finds nothing except the player (ignore the player collider and own colliders; the level walls have colliders). Also "hears" the player if FirstPersonPlayer.Sprinting and distance < 7.
- On first sight (from Wander/Search) trigger Roar, wait 2.5 s standing still, then Chase.
- Chase: run (Speed 2.5) along a path to the player, recompute path every 0.5 s. If within 1.8 m: stop, face the player, trigger Attack; at 0.9 s after the trigger, if still within 2.4 m call player.Hurt(34); cooldown 2.5 s. If lost sight for 6 s go to Search.
- Search: walk to the last known player position, idle 3 s looking around, then Wander.
- Public float fear output: set FirstPersonPlayer.Instance.fear each frame = Mathf.Clamp01(1 - distance/18) when state is Chase or Search, else Mathf.Clamp01(0.6 - distance/18).
- Pause the whole brain when the player is dead (health <= 0): stand idle.
- public bool aiEnabled = true.

UPDATE: path-finding uses the baked NavMesh: UnityEngine.AI.NavMesh.CalculatePath(from, to, NavMesh.AllAreas, path) (snap both ends with NavMesh.SamplePosition radius 2), then use path.corners (skip corner 0) as the waypoint list. LevelGrid is only used for RandomWalkable().
