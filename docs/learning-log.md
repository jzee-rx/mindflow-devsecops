# MindFlow DevSecOps — Learning Log
**Your personal record of what you did, what you saw, and what it means**

Fill this in as you go. This becomes your evidence base for the interview.

---

## Week 1 — CI Pipeline & SAST

### What I set up
- [ ] GitLab account created
- [ ] Project: `mindflow-devsecops` created
- [ ] gitlab-runner installed and registered
- [ ] First pipeline run (build stage only)
- [ ] All scan stages added (advisory mode)

### What I observed

**Semgrep findings (paste output here):**
```
(paste your semgrep output)
```

What did Semgrep catch?
- [ ] SQL injection f-string in `journal.py` line ___
- [ ] PII logging in `analyze.py` line ___
- [ ] Other: ___

**GitLeaks findings:**
```
(paste your gitleaks output)
```

What did GitLeaks catch?
- [ ] Hardcoded API key in `analyze.py`: `sk-test-mindflow-...`
- [ ] Other: ___

**pip-audit findings:**
```
(paste your pip-audit output)
```

What CVEs were found in `requests==2.28.0`?
- CVE: ___, Severity: ___, Fixed in: ___

**Checkov findings:**
```
(paste checkov output)
```

IaC issues found in `terraform/main.tf`:
- [ ] CKV_GCP_62 — bucket encryption missing
- [ ] CKV_GCP_28 — public bucket access
- [ ] CKV_GCP_77 — SSH open to 0.0.0.0/0
- [ ] Other: ___

**SBOM output:**
How many packages in the mindflow-api image? ___
Did you find anything unexpected? ___

---

## Week 1-2 — Vault OIDC & Supply Chain

### What I set up
- [ ] Vault installed and running in dev mode
- [ ] JWT auth method enabled in Vault
- [ ] Policy `mindflow-ci` created
- [ ] GitLab CI role configured in Vault
- [ ] Vault job added to pipeline
- [ ] Cosign key pair generated
- [ ] Image signed with Cosign

### What I observed

**Vault OIDC working — what the pipeline log shows:**
```
(paste pipeline output showing "Successfully retrieved secret from Vault")
```

**Before Vault OIDC:** Where was the API key? ___
**After Vault OIDC:** How is the CI job getting the key now? ___

**Cosign signing — what does the signature look like?**
```
(paste cosign sign output)
```

**Phase 2 flip:** Which scanner did you flip to `allow_failure: false` first? ___
What happened when you pushed the commit with the fake key? ___

---

## Week 2 — Kubernetes & Runtime Security

### What I set up
- [ ] minikube installed and started
- [ ] wellness and inference namespaces created
- [ ] mindflow-api deployed to wellness namespace
- [ ] Kyverno installed
- [ ] restrict-privileged ClusterPolicy applied
- [ ] Falco installed with custom mindflow rules
- [ ] External Secrets Operator installed
- [ ] ESO connected to local Vault

### Kyverno exercise

**I tried to deploy a privileged pod. What happened?**
```
(paste kubectl apply output — you should see: Error from server: admission webhook denied)
```

What was the exact error message? ___

**The ClusterPolicy I applied:** In Audit or Enforce mode? ___
What does Audit mode mean vs Enforce mode? ___

### Falco exercise

**I ran `kubectl exec -it <pod> -- /bin/bash`. What appeared in Falco logs?**
```
(paste kubectl logs -n falco output)
```

Which custom rule fired? ___
What information did the alert include? ___

**I ran `curl google.com` inside the pod. Did Falco fire?**
Which rule? ___

### kube-bench results

What critical findings did kube-bench find on YOUR minikube cluster?
```
(paste kube-bench output)
```

Which ones did you fix? ___

### External Secrets Operator

**Before ESO:** How would you have put the secret into Kubernetes? ___
**After ESO:** What command did you NOT have to run? ___
How long does ESO take to sync a new secret value from Vault? ___

---

## Week 3 — Network Security

### NetworkPolicy exercise

**Default deny applied. I tried to curl from wellness → inference. What happened?**
```
(paste curl output — should be: connection refused or timeout)
```

**I added the explicit allow rule. What happened?**
```
(paste curl output — should succeed)
```

**The prompt logging finding — I added `logger.debug(f"content={entry.content}")`**
What appeared in the pod logs? ___
Why is this a GDPR Article 9 issue specifically? ___
How did you fix it? ___

**Rate limiting exercise:**
What command did you use to generate load? ___
At what request rate did you start seeing 429s? ___

---

## Week 3-4 — Identity & RBAC

### RBAC exercise

**I tried to use the mindflow-api ServiceAccount to list pods:**
```
kubectl auth can-i list pods --as=system:serviceaccount:wellness:mindflow-api
(paste output — should be: no)
```

**I tried to read a secret it is bound to:**
```
kubectl auth can-i get secrets --as=system:serviceaccount:wellness:mindflow-api
(paste output — should be: yes)
```

### Drift detection

**I manually ran `kubectl create rolebinding test-drift ...` outside of YAML.**
What did your diff script output? ___
What is the equivalent of this in the Codeway case study context? ___

---

## Week 4 — DefectDojo Dashboard

### What I see in DefectDojo

**Semgrep findings imported:**
- Total findings: ___
- Critical: ___, High: ___, Medium: ___, Low: ___

**After fixing the SQL injection vulnerability:**
- Findings went from ___ to ___
- Trend chart shows: ___

**Security scorecard script output:**
```
(paste your scorecard script output)
```

---

## Capstone: Full Attack Simulation

Run these in order. Record what you see.

| Step | Action | What happened | Which control stopped it |
|---|---|---|---|
| 1 | `git add fake_key.py && git push` | | GitLeaks blocked pipeline |
| 2 | `kubectl apply -f bad-pod.yaml` | | Kyverno rejected the pod |
| 3 | `kubectl exec -it pod -- /bin/bash` | | Falco fired rule: ___ |
| 4 | `curl` from wellness → inference (pre-allow rule) | | NetworkPolicy blocked |
| 5 | `kubectl auth can-i delete pods --as=...` | | RBAC denied |
| 6 | Check DefectDojo | | Findings visible as trend |

---

## Key Concepts — In Your Own Words

After completing each section, write what each tool does **in one sentence**:

| Tool | What it does (your words) |
|---|---|
| Semgrep | |
| GitLeaks | |
| pip-audit | |
| Checkov | |
| Syft (SBOM) | |
| Cosign | |
| Vault OIDC | |
| Kyverno | |
| Falco | |
| External Secrets Operator | |
| NetworkPolicy | |
| kube-bench | |
| DefectDojo | |

---

*This log is your evidence. If the interviewer asks "have you actually used Falco?" — you can describe exactly what you saw when the rule fired.*
