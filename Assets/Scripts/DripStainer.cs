using System.Collections.Generic;
using UnityEngine;

// Added at runtime by BloodDrips: leaves a splat on the floor wherever one of this emitter's drops lands.
[RequireComponent(typeof(ParticleSystem))]
public class DripStainer : MonoBehaviour
{
    ParticleSystem ps;
    readonly List<ParticleCollisionEvent> events = new List<ParticleCollisionEvent>();

    void Awake() => ps = GetComponent<ParticleSystem>();

    void OnParticleCollision(GameObject other)
    {
        int n = ps.GetCollisionEvents(other, events);
        for (int i = 0; i < n; i++)
            BloodStains.Stain(events[i].intersection, Random.Range(0.06f, 0.14f), Random.Range(0.6f, 0.9f), Random.Range(0f, 360f), Random.Range(0.8f, 1.3f));
    }
}
