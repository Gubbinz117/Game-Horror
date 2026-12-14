# HeartbeatAudio (spec for code_draft)
Unity C#, file Assets/Scripts/HeartbeatAudio.cs, class HeartbeatAudio : MonoBehaviour, attached to the player (FirstPersonPlayer, camera `cam`).
Clip: Assets/Resources/Heartbeat/heartbeat.wav = ONE lub-dub (~0.6 s). Script schedules it itself with AudioSource.PlayOneShot so tempo can change. 2D (spatialBlend 0).
Monsters: all MonsterAI in scene (cache list, refresh every 2 s).
- "Sees": monster within 25 m, its position (+1.2 m up) inside camera frustum (viewport x,y 0..1, z>0) and Physics.Linecast from cam to it is not blocked (ignore triggers, ignore the monster's own colliders).
- Armed = false at start: total silence. First sight => armed = true, lastSeenAt = Time.time.
- While armed: nearest monster distance d (any monster, seen or not). intensity = 1 - Mathf.InverseLerp(2f, 22f, d) (so close = loud). volume = Mathf.Lerp(0.12f, 1f, intensity) * master. bpm = Mathf.Lerp(55f, 150f, intensity). Smooth both with Mathf.SmoothDamp/MoveTowards (volume change ~0.6/s).
- Each time a monster is seen: lastSeenAt = Time.time.
- Reset: if Time.time - lastSeenAt > forgetAfter (public, 25 s), start a fade-out over fadeOut (public, 4 s) to volume 0, then armed = false (silent again, bpm back to 55). Seeing a monster during the fade cancels it (armed stays, volume rises again).
- Dead player (FirstPersonPlayer.Dead): fade out and stop.
Public fields: AudioClip clip, float master=0.9, forgetAfter=25, fadeOut=4. If clip is null, try Resources.Load<AudioClip>("Heartbeat/heartbeat"). Beats: timer += Time.deltaTime; when timer >= 60/bpm, PlayOneShot(clip, volume), timer = 0. No allocations per frame.
