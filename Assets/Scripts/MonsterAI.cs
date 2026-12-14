using System.Collections.Generic;
using UnityEngine.AI;
using UnityEngine;

public class MonsterAI : MonoBehaviour
{
    public float WalkMps = 0.4167f;
    public float RunMps = 1.34f;
    public float TurnDegPerSec = 80f;
    public bool aiEnabled = true;

    private enum State { Wander, Chase, Search }
    private State currentState = State.Wander;
    private List<Vector3> path;
    private int pathIndex = 0;
    private float fear = 0f;
    private float attackCooldown = 0f;

    private Animator animator;
    private FirstPersonPlayer player;

    private void Awake()
    {
        animator = GetComponent<Animator>();
        player = FirstPersonPlayer.Instance;
    }

    private void Update()
    {
        if (player == null) player = FirstPersonPlayer.Instance;      // the player's Awake may run after ours
        if (!aiEnabled || player == null || player.Dead) return;

        fear = Mathf.Clamp01(1 - Vector3.Distance(transform.position, player.transform.position) / 18);

        switch (currentState)
        {
            case State.Wander:
                Wander();
                break;
            case State.Chase:
                Chase();
                break;
            case State.Search:
                Search();
                break;
        }

        animator.SetFloat("Speed", 1);
        animator.SetBool("Back", false);
        animator.SetTrigger("Roar");
        animator.SetTrigger("Hit");
        animator.SetBool("Dead", false);
    }

    private void Wander()
    {
        if (path == null || path.Count == 0)
        {
            Vector3 target = LevelGrid.Instance.RandomWalkable();
            path = NavPath(transform.position, target);
            if (path != null)
            {
                pathIndex = 1;
                currentState = State.Chase;
                animator.SetTrigger("Roar");
                Invoke("PickNewTarget", 2.5f + Random.Range(0f, 3f));
            }
        }
    }

    private void Chase()
    {
        if (path == null || path.Count == 0)
        {
            path = NavPath(transform.position, player.transform.position);
            if (path != null)
            {
                pathIndex = 1;
            }
        }

        if (path != null && path.Count > 0)
        {
            Vector3 target = path[pathIndex];
            float angle = Mathf.Atan2(target.x - transform.position.x, target.z - transform.position.z) * Mathf.Rad2Deg;
            float targetSpeed = Vector3.Distance(transform.position, target) < 1.8f ? 2.5f : 1f;
            float targetTurn = Mathf.Sign(angle) * TurnDegPerSec * Time.deltaTime;

            animator.SetFloat("Speed", targetSpeed);
            animator.SetFloat("Turn", targetTurn);
            animator.SetBool("Back", false);

            if (Vector3.Distance(transform.position, target) < 0.4f)
            {
                path.RemoveAt(pathIndex);
                if (path.Count == 0)
                {
                    currentState = State.Search;
                    Invoke("PickNewTarget", 3f);
                }
            }
        }
        else
        {
            currentState = State.Search;
            Invoke("PickNewTarget", 3f);
        }

        if (Vector3.Distance(transform.position, player.transform.position) < 1.8f && attackCooldown <= 0f)
        {
            animator.SetTrigger("Attack");
            attackCooldown = 2.5f;
        }
    }

    private void Search()
    {
        if (path == null || path.Count == 0)
        {
            path = NavPath(transform.position, player.transform.position);
            if (path != null)
            {
                pathIndex = 1;
            }
        }

        if (path != null && path.Count > 0)
        {
            Vector3 target = path[pathIndex];
            float angle = Mathf.Atan2(target.x - transform.position.x, target.z - transform.position.z) * Mathf.Rad2Deg;
            float targetSpeed = 1f;
            float targetTurn = Mathf.Sign(angle) * TurnDegPerSec * Time.deltaTime;

            animator.SetFloat("Speed", targetSpeed);
            animator.SetFloat("Turn", targetTurn);
            animator.SetBool("Back", false);

            if (Vector3.Distance(transform.position, target) < 0.4f)
            {
                path.RemoveAt(pathIndex);
                if (path.Count == 0)
                {
                    currentState = State.Wander;
                }
            }
        }
        else
        {
            currentState = State.Wander;
        }
    }

    private void PickNewTarget()
    {
        currentState = State.Wander;
        path = null;
    }

    // Path over the baked NavMesh (corners after the first = waypoints); null if there is none.
    static List<Vector3> NavPath(Vector3 from, Vector3 to)
    {
        NavMeshHit a, b;
        if (!NavMesh.SamplePosition(from, out a, 2f, NavMesh.AllAreas) || !NavMesh.SamplePosition(to, out b, 2f, NavMesh.AllAreas)) return null;
        var np = new NavMeshPath();
        if (!NavMesh.CalculatePath(a.position, b.position, NavMesh.AllAreas, np) || np.status == NavMeshPathStatus.PathInvalid) return null;
        var l = new List<Vector3>(); for (int i = 1; i < np.corners.Length; i++) l.Add(np.corners[i]); return l;
    }
}
