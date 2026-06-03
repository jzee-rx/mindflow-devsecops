# MindFlow DevSecOps — Master Index
**One doc per case study question. Follow in order Q1 → Q6, then do the Capstone.**

---

## Quick Status

| Doc | Case Study Q | Topic | Status |
|---|---|---|---|
| [q1-sdlc-pipeline.md](q1-sdlc-pipeline.md) | Q1 | Secure SDLC, CI Pipeline, Supply Chain | IN PROGRESS |
| [q2-kubernetes-runtime.md](q2-kubernetes-runtime.md) | Q2 | Kubernetes Security, Falco, Kyverno | IN PROGRESS |
| [q3-network-security.md](q3-network-security.md) | Q3 | NetworkPolicy, PII Logging, Rate Limiting | PENDING |
| [q4-mobile-security.md](q4-mobile-security.md) | Q4 | MobSF, Signing Keys, Play Integrity | CONCEPTUAL |
| [q5-identity-access.md](q5-identity-access.md) | Q5 | IAM, RBAC, Workload Identity, JML | PARTIALLY DONE |
| [q6-security-culture.md](q6-security-culture.md) | Q6 | DefectDojo, Scorecard, Metrics | PENDING |

---

## Capstone — Full Attack Simulation
**Do this after all 6 docs are complete.**

| Step | Action | Expected result | Control | Q |
|---|---|---|---|---|
| 1 | Push a commit with a hardcoded API key in a .py file | Pipeline fails — blocked | GitLeaks | Q1 |
| 2 | `kubectl apply` pod with `privileged: true` | Admission webhook denied | Kyverno | Q2 |
| 3 | `kubectl exec -it pod -- /bin/bash` | Falco alert fires | Falco | Q2 |
| 4 | `curl` wellness → inference (no allow rule) | Connection timed out | NetworkPolicy | Q3 |
| 5 | `kubectl auth can-i delete pods --as=...mindflow-api` | `no` | RBAC | Q5 |
| 6 | Check DefectDojo after SQL injection fix | Critical count drops | Trend dashboard | Q6 |

---

## Quick Reference Commands

```bash
source venv/bin/activate && uvicorn app.main:app --reload
```

```bash
kubectl get pods -n wellness && kubectl logs -n wellness deployment/mindflow-api --tail=20
```

```bash
kubectl logs -n falco -l app.kubernetes.io/name=falco -f 2>&1 | grep -v "^$"
```

```bash
export VAULT_ADDR="http://127.0.0.1:8200" && export VAULT_TOKEN="root" && vault kv get secret/llm/openai
```

```bash
minikube stop
```
