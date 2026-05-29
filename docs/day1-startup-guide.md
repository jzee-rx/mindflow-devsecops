# MindFlow DevSecOps — Complete Learning Path
**Full step-by-step manual. Follow in order. Tick each section as you complete it.**

---

## Where You Are Now

| Section | Status |
|---|---|
| GCP project created (`mindflow-devsecops-lab`) | DONE |
| APIs enabled (Secret Manager, GKE, IAM) | DONE |
| Secret Manager — created `llm-openai-key` | DONE |
| GCP Service Accounts — `mindflow-api-sa`, `no-access-test` | DONE |
| GKE cluster — Workload Identity configured | DONE |
| K8s namespace `wellness`, ServiceAccount `mindflow-api` | DONE |
| KSA annotated + GSA bound (Workload Identity) | DONE |
| IAM drift detection exercise | DONE |
| FastAPI app local run | NOT YET |
| GitLab CI pipeline | NOT YET |
| minikube (local K8s) | NOT YET |
| Kyverno | NOT YET |
| Falco | NOT YET |
| Vault + ESO | NOT YET |
| NetworkPolicy | NOT YET |
| RBAC | NOT YET |
| DefectDojo | NOT YET |

---

## PHASE 1 — Local App + CI Pipeline
**Goal: Get the app running locally and see all 5 scanners find real issues in the pipeline**

---

### Step 1 — Run the App Locally (5 min)

```bash
cd /home/jzeerx/Documents/MindFlow-DevSecOps
python3 -m venv venv
source venv/bin/activate
pip install -r app/requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open a second terminal and test the 3 endpoints:

```bash
curl http://localhost:8000/health
```

```bash
curl -X POST http://localhost:8000/journal/ -H "Content-Type: application/json" -d '{"user_id": "user-123", "content": "Feeling anxious about the interview tomorrow."}'
```

```bash
curl http://localhost:8000/journal/1
```

```bash
curl -X POST http://localhost:8000/journal/1/analyze
```

**What to notice in the uvicorn terminal:**
- `DEBUG Journal entry created: user=user-123 content=Feeling anxious...` → PII in logs (GDPR Article 9 violation)
- `INFO Analyzing journal for user user-123: 'Feeling anxious...'` → same issue in analyze

Stop uvicorn with Ctrl+C.

---

### Step 2 — Build the Docker Image (5 min)

```bash
docker build -t mindflow-api:local .
```

```bash
docker run -p 8000:8000 mindflow-api:local
```

```bash
curl http://localhost:8000/health
```

```bash
docker images mindflow-api:local
```

Multi-stage build should show ~200MB. Stop with Ctrl+C.

---

### Step 3 — Install Tools (15 min)

```bash
sudo pacman -S minikube kubectl helm vault gitlab-runner
```

```bash
minikube version && kubectl version --client && helm version --short && vault version && gitlab-runner --version
```

Install cosign (not in pacman):

```bash
curl -Lo /tmp/cosign "https://github.com/sigstore/cosign/releases/latest/download/cosign-linux-amd64" && chmod +x /tmp/cosign && sudo mv /tmp/cosign /usr/local/bin/cosign && cosign version
```

---

### Step 4 — Create GitLab Project (10 min)

1. Go to `gitlab.com` → **New project** → **Create blank project**
   - Name: `mindflow-devsecops`
   - Visibility: **Private**
   - Uncheck "Initialize repository with a README"

2. Push your local project:

```bash
cd /home/jzeerx/Documents/MindFlow-DevSecOps && git init && git add . && git commit -m "Initial commit: MindFlow DevSecOps learning project"
```

```bash
git remote add origin https://gitlab.com/YOUR_USERNAME/mindflow-devsecops.git && git push -u origin main
```

> The hardcoded `sk-test-mindflow-abc123fakekey` in `analyze.py` will be flagged by GitLeaks. Do NOT fix it yet — that's the Week 1 exercise.

---

### Step 5 — Register Self-Hosted GitLab Runner (10 min)

In GitLab: **Settings → CI/CD → Runners → New project runner**
- Tags: `local`
- Copy the registration token shown

```bash
sudo gitlab-runner register
```

When prompted:
```
GitLab instance URL: https://gitlab.com
Registration token: [paste token]
Description: mindflow-local
Tags: local
Executor: shell
```

```bash
sudo systemctl enable --now gitlab-runner && sudo systemctl status gitlab-runner
```

```bash
sudo usermod -aG docker gitlab-runner && sudo systemctl restart gitlab-runner
```

---

### Step 6 — Trigger First Pipeline (2 min)

```bash
cd /home/jzeerx/Documents/MindFlow-DevSecOps && git commit --allow-empty -m "trigger: first pipeline run" && git push
```

GitLab → **CI/CD → Pipelines** — watch each job:

| Job | What it finds |
|---|---|
| `sast` (Semgrep) | SQL injection f-string in `journal.py`, PII logging in both routers |
| `secret-detection` (GitLeaks) | Hardcoded `sk-test-mindflow-abc123fakekey` in `analyze.py` |
| `dependency-scan` (pip-audit) | CVEs in `requests==2.28.0` |
| `iac-scan` (Checkov) | 5 misconfigs in `terraform/main.tf` |
| `container-scan` (Trivy) | OS + package CVEs in the Docker image |

All jobs have `allow_failure: true` — pipeline shows yellow (advisory), not red. That is Phase 1 intent.

**Copy each job's output into `docs/learning-log.md`.** This is your evidence for the interview.

---

## PHASE 2 — Local Kubernetes (minikube)
**Goal: Deploy MindFlow to a local cluster. Install Kyverno and Falco. Break things.**

---

### Step 7 — Start minikube (10 min)

```bash
minikube start --driver=docker --cpus=4 --memory=8g
```

```bash
kubectl get nodes
```

```bash
kubectl apply -f k8s/namespaces/wellness.yaml && kubectl apply -f k8s/namespaces/inference.yaml
```

```bash
kubectl get namespaces | grep -E "wellness|inference"
```

Load your local image and deploy:

```bash
minikube image load mindflow-api:local
```

```bash
kubectl apply -f k8s/deployments/mindflow-api.yaml
```

```bash
kubectl get pods -n wellness -w
```

```bash
kubectl exec -n wellness deployment/mindflow-api -- curl -s http://localhost:8000/health
```

---

### Step 8 — Install Kyverno + Block Privileged Pods (10 min)

```bash
helm repo add kyverno https://kyverno.github.io/kyverno/ && helm repo update
```

```bash
helm install kyverno kyverno/kyverno -n kyverno --create-namespace
```

```bash
kubectl get pods -n kyverno -w
```

```bash
kubectl apply -f k8s/policies/restrict-privileged.yaml && kubectl get clusterpolicy
```

**Exercise — try to deploy a privileged pod:**

```bash
kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: bad-pod
  namespace: wellness
spec:
  containers:
  - name: bad-container
    image: nginx:alpine
    securityContext:
      privileged: true
EOF
```

Expected:
```
Error from server: admission webhook denied the request — restrict-privileged-workloads:
Privileged containers are not allowed.
```

Write the exact error message in `docs/learning-log.md`.

---

### Step 9 — Install Falco + Trigger Alerts (10 min)

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts && helm repo update
```

```bash
helm install falco falcosecurity/falco -n falco --create-namespace --set driver.kind=modern_ebpf --set-file customRules."mindflow-rules\.yaml"=security/falco-rules/mindflow-rules.yaml
```

```bash
kubectl get pods -n falco -w
```

**Exercise — in two terminals:**

Terminal 1 (watch Falco):
```bash
kubectl logs -n falco -l app.kubernetes.io/name=falco -f
```

Terminal 2 (trigger the alert):
```bash
kubectl exec -it -n wellness deployment/mindflow-api -- /bin/bash
```

Inside the pod:
```bash
curl google.com
exit
```

You should see an alert fire in Terminal 1 for the shell spawn and outbound connection. Copy the alert into `docs/learning-log.md`.

---

### Step 10 — Vault + External Secrets Operator (20 min)

Run Vault in dev mode:

```bash
vault server -dev -dev-root-token-id="root" &
```

```bash
export VAULT_ADDR="http://127.0.0.1:8200" && export VAULT_TOKEN="root"
```

```bash
vault kv put secret/llm/openai api_key="sk-vault-managed-key-abc123" && vault kv get secret/llm/openai
```

Install ESO:

```bash
helm repo add external-secrets https://charts.external-secrets.io && helm repo update
```

```bash
helm install external-secrets external-secrets/external-secrets -n external-secrets --create-namespace
```

```bash
kubectl apply -f k8s/secrets/llm-api-keys.yaml
```

```bash
kubectl get secret llm-api-keys -n wellness
```

The secret appears in the `wellness` namespace without you ever running `kubectl create secret`. That is the ESO exercise.

**Before ESO:** you'd run `kubectl create secret generic llm-api-keys --from-literal=...`
**After ESO:** you never touch `kubectl create secret` — ESO syncs from Vault automatically.

---

## PHASE 3 — Network Security
**Goal: Default-deny all traffic. Add explicit allow rules. See what blocks and what passes.**

---

### Step 11 — Apply NetworkPolicy Default Deny (10 min)

```bash
kubectl apply -f k8s/network-policies/deny-inter-namespace.yaml
```

**Exercise — try to curl from wellness → inference (should fail):**

```bash
kubectl run curl-test --image=curlimages/curl --namespace=wellness --rm -it --restart=Never -- curl -s --max-time 5 http://mindflow-inference.inference.svc.cluster.local:8001/health
```

Expected: `curl: (28) Connection timed out` — NetworkPolicy blocked it.

Now deploy something in inference and add the explicit allow rule:

```bash
kubectl apply -f - <<EOF
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-wellness-to-inference
  namespace: inference
spec:
  podSelector: {}
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: wellness
EOF
```

Retry the curl — it should now succeed.

---

### Step 12 — Simulate the PII Logging Finding (5 min)

The `analyze.py` router already has the vulnerable log line:
```python
logger.info(f"Analyzing journal for user {entry.user_id}: '{entry.content}'")
```

Run the app and look at the logs:

```bash
kubectl logs -n wellness deployment/mindflow-api | grep "Analyzing journal"
```

You will see the full journal text (mental health content = GDPR Article 9 special category data) in plaintext logs.

**Fix:** Replace the log line in `app/routers/analyze.py`:

```python
logger.info(f"Analyzing journal for user {entry.user_id}: [content redacted]")
```

This is the UST VAPT finding from the case study made real.

---

### Step 13 — Rate Limiting (10 min)

```bash
minikube addons enable ingress
```

Apply rate limiting to the ingress (already in `k8s/deployments/mindflow-api.yaml` as annotations):
```yaml
nginx.ingress.kubernetes.io/limit-rps: "10"
nginx.ingress.kubernetes.io/limit-connections: "5"
```

**Exercise — hammer the endpoint and watch 429s:**

```bash
for i in $(seq 1 50); do curl -s -o /dev/null -w "%{http_code}\n" http://$(minikube ip)/journal/1; done
```

After the first ~10 requests you should see `429` responses. That's rate limiting working.

---

## PHASE 4 — Identity & RBAC
**Goal: Implement least-privilege ServiceAccount. Verify what it can and cannot do.**

---

### Step 14 — Kubernetes RBAC Exercise (10 min)

The `k8s/deployments/mindflow-api.yaml` already creates a `mindflow-api` ServiceAccount with a Role that allows only `get` on `secrets`.

Verify least privilege — what the SA cannot do:

```bash
kubectl auth can-i list pods --as=system:serviceaccount:wellness:mindflow-api -n wellness
```

Expected: `no`

```bash
kubectl auth can-i delete deployments --as=system:serviceaccount:wellness:mindflow-api -n wellness
```

Expected: `no`

What it CAN do:

```bash
kubectl auth can-i get secrets --as=system:serviceaccount:wellness:mindflow-api -n wellness
```

Expected: `yes`

Write the outputs in `docs/learning-log.md`.

---

### Step 15 — Drift Detection Simulation (10 min)

Manually add a binding outside of YAML (simulates a developer doing it directly):

```bash
kubectl create rolebinding test-drift --clusterrole=edit --serviceaccount=wellness:mindflow-api -n wellness
```

Run the drift detection diff:

```bash
kubectl get rolebindings -n wellness -o yaml > /tmp/current-rbac.yaml && diff k8s/deployments/mindflow-api.yaml /tmp/current-rbac.yaml
```

The diff shows an unexpected binding — that is drift. In the Codeway case study this is what the Terraform state diff catches at the GCP IAM level.

Clean up:

```bash
kubectl delete rolebinding test-drift -n wellness
```

---

## PHASE 5 — GCP Workload Identity in GKE (Already Done in Cloud Shell)
**You completed this. Reference summary below.**

| What you did | Command used | What it proved |
|---|---|---|
| Created secret | `gcloud secrets create llm-openai-key` | Secret Manager is the right place for secrets |
| Denied access | `gcloud secrets versions access --impersonate-service-account=no-access-test` | IAM denies by default |
| Granted access | `gcloud secrets add-iam-policy-binding` | A single binding = access granted |
| Bad way | `gcloud iam service-accounts keys create` | JSON key = static, stealable credential |
| Good way | Annotate KSA + bind GSA | Workload Identity = no JSON key, token expires in 1h |
| Drift detection | Python diff of `get-iam-policy` before/after | Out-of-band IAM changes are detectable |

**When done with GKE — stop the cluster to stop billing:**

```bash
gcloud container clusters delete mindflow-cluster --region=europe-west1 --quiet
```

---

## PHASE 6 — Supply Chain Security (Phase 2 Pipeline)
**Goal: Replace hardcoded secrets with Vault OIDC. Sign the container image.**

---

### Step 16 — Configure Vault OIDC for GitLab CI

In Vault (running locally from Step 10):

```bash
vault auth enable jwt
```

```bash
vault write auth/jwt/config jwks_url="https://gitlab.com/-/jwks" bound_issuer="https://gitlab.com"
```

```bash
vault policy write mindflow-ci - <<EOF
path "secret/data/llm/openai" { capabilities = ["read"] }
EOF
```

```bash
vault write auth/jwt/role/gitlab-ci role_type="jwt" policies="mindflow-ci" bound_claims='{"project_path":["YOUR_GITLAB_USERNAME/mindflow-devsecops"]}' user_claim="sub" bound_audiences="https://vault.internal.mindflow.io" ttl="1h"
```

Uncomment the `vault-secrets` job in `.gitlab-ci.yml` (Phase 2 section). Push and watch the pipeline fetch the secret from Vault instead of a hardcoded variable.

---

### Step 17 — Sign the Container Image with Cosign

Generate a key pair:

```bash
cd /home/jzeerx/Documents/MindFlow-DevSecOps && cosign generate-key-pair
```

Add `COSIGN_KEY` as a GitLab CI variable (Settings → CI/CD → Variables).

Uncomment the `container-sign` job in `.gitlab-ci.yml`. Push to main — the image gets signed.

Verify the signature:

```bash
cosign verify --key cosign.pub mindflow-api:latest
```

---

## PHASE 7 — DefectDojo Dashboard
**Goal: Import all scan results. See findings as a trend over time.**

---

### Step 18 — Install DefectDojo (15 min)

```bash
git clone https://github.com/DefectDojo/django-DefectDojo /tmp/defectdojo && cd /tmp/defectdojo && docker compose up -d
```

Open `http://localhost:8080` — default credentials are in the startup output.

### Step 19 — Import Scan Results

1. Create a Product: `mindflow-api`
2. Create an Engagement: `Week 1 Pipeline Scan`
3. Import findings:
   - **Semgrep** → Import Scan → Type: Semgrep JSON → upload `semgrep-report.json`
   - **pip-audit** → Import Scan → Type: pip-audit → upload `pip-audit-report.json`
   - **Trivy** → Import Scan → Type: Trivy Scan → upload `trivy-report.json`

You will see a dashboard with severity breakdown (Critical / High / Medium / Low) and trend charts.

### Step 20 — Fix the SQL Injection and See the Trend Drop

Fix `app/routers/journal.py` — replace the f-string query with a parameterised query:

```python
result = db.execute(text("SELECT * FROM journals WHERE id = :id"), {"id": journal_id}).fetchone()
```

Push, run the pipeline, re-import the Semgrep report. The Critical finding count drops. DefectDojo shows the trend going down.

That is the metric you can describe in the interview: "findings dropped from X to Y after we fixed the SQL injection in week 2."

---

## Capstone — Full Attack Simulation

Run these in order after completing all phases above:

| Step | Action | Expected result | Control that stopped it |
|---|---|---|---|
| 1 | Push a commit with `fake_key = "sk-abc123"` | Pipeline fails | GitLeaks (secret-detection) |
| 2 | `kubectl apply` a pod with `privileged: true` | Admission denied | Kyverno ClusterPolicy |
| 3 | `kubectl exec -it pod -- /bin/bash` | Falco alert fires | Custom Falco rule |
| 4 | `curl` from wellness → inference (pre-allow) | Connection timeout | NetworkPolicy |
| 5 | `kubectl auth can-i delete pods --as=...mindflow-api` | `no` | RBAC least-privilege Role |
| 6 | Check DefectDojo after fixing SQL injection | Finding count drops | Trend visibility |

Run each one. Paste the output in `docs/learning-log.md`. This table is what you walk through in the interview when they ask "can you show me an example of defence in depth?"

---

## Quick Reference — Most-Used Commands

```bash
source venv/bin/activate && uvicorn app.main:app --reload
```

```bash
git add -p && git commit -m "msg" && git push
```

```bash
kubectl get pods -n wellness && kubectl logs -n wellness deployment/mindflow-api
```

```bash
kubectl logs -n falco -l app.kubernetes.io/name=falco -f
```

```bash
export VAULT_ADDR="http://127.0.0.1:8200" && export VAULT_TOKEN="root" && vault kv get secret/llm/openai
```

```bash
minikube stop
```

```bash
gcloud container clusters delete mindflow-cluster --region=europe-west1 --quiet
```
