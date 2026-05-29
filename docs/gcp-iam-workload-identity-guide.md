# GCP IAM & Workload Identity — Hands-On Guide
**Learn by doing. Every concept explained as you run the command.**

---

## The Mental Model First (Read This Before Any Commands)

Imagine a hospital building with different rooms.

- **GCP Project** = the hospital building
- **Resources** (Cloud Storage, Secret Manager, BigQuery) = the rooms inside
- **IAM** = the security badge system that controls who enters which room
- **GCP Service Account** = a badge issued to a machine or app (not a human)
- **Kubernetes Service Account** = a staff ID issued by the Kubernetes cluster itself
- **Workload Identity** = the system that lets a Kubernetes staff ID automatically get a GCP security badge without carrying a physical key card

The old (bad) way: give your pod a physical key card (a JSON key file). If stolen, the attacker can enter the room from anywhere in the world, forever.

The new (good) way: Workload Identity. The pod proves who it is using its Kubernetes identity. GCP issues a temporary badge (token) that expires in 1 hour. No physical key card exists to steal.

---

## What You Will Build

```
[mindflow-api pod]
       │
       │ "I am the inference-worker Kubernetes ServiceAccount
       │  in the inference namespace"
       ▼
[GKE Workload Identity — OIDC token exchange]
       │
       │ "That KSA is linked to inference-worker@project.iam.gserviceaccount.com"
       ▼
[GCP Secret Manager]
       │ "inference-worker GSA has roles/secretmanager.secretAccessor"
       ▼
Returns secret value — no JSON key file anywhere
```

---

## Part 1 — GCP Account & Project Setup

### Step 1.1: Create a GCP account

Go to cloud.google.com and sign up. You get **$300 free credit** valid for 90 days — more than enough for this entire learning project.

If you already have a GCP account: `gcloud auth login`

### Step 1.2: Create a project

```bash
gcloud projects create mindflow-devsecops-lab --name="MindFlow DevSecOps Lab"
```

```bash
gcloud config set project mindflow-devsecops-lab
```

### Step 1.3: Link billing and enable APIs

Go to `console.cloud.google.com/billing` → link your free trial account to `mindflow-devsecops-lab`.

Then enable the APIs:

```bash
gcloud services enable secretmanager.googleapis.com container.googleapis.com iam.googleapis.com cloudresourcemanager.googleapis.com
```

What you just did: GCP APIs are disabled by default. You just "unlocked" the rooms you will use.

---

## Part 2 — GCP IAM Fundamentals (No Kubernetes Yet)

Before touching Kubernetes, understand IAM on its own.

### Concept: Three questions IAM answers

1. **Who** is asking? (the Principal — a user, a service account, a group)
2. **What** can they do? (the Role — a collection of permissions)
3. **On what** can they do it? (the Resource — a project, a bucket, a secret)

A binding is: `Principal X has Role Y on Resource Z`

### Step 2.1: See the current IAM bindings on your project

```bash
gcloud projects get-iam-policy mindflow-devsecops-lab
```

You will see your own user account listed as `roles/owner`. That is the most powerful role — you can do everything. In production, nobody should be Owner except break-glass accounts.

### Step 2.2: Create a Secret in Secret Manager

This is what the MindFlow pod needs to read (the OpenAI API key).

```bash
echo -n "sk-mindflow-fake-openai-key-for-learning" | gcloud secrets create llm-openai-key --data-file=- --replication-policy="automatic"
```

```bash
gcloud secrets list
```

```bash
gcloud secrets versions access latest --secret="llm-openai-key"
```

### Step 2.3: Create a test account and try to access without permissions

```bash
gcloud iam service-accounts create no-access-test --display-name="No Access Test Account"
```

Before you can impersonate a service account, your user needs `roles/iam.serviceAccountTokenCreator` on it. This is a separate permission from what the SA itself can do — two distinct layers:

```
Layer 1: Can YOUR USER impersonate no-access-test?     ← needs serviceAccountTokenCreator
Layer 2: Can no-access-test read the secret?           ← needs secretmanager.secretAccessor
```

Grant your user the right to impersonate:

```bash
gcloud iam service-accounts add-iam-policy-binding no-access-test@mindflow-devsecops-lab.iam.gserviceaccount.com --member="user:jazdprince@gmail.com" --role="roles/iam.serviceAccountTokenCreator"
```

Now try to read the secret as `no-access-test` (which has no secret access yet):

```bash
gcloud secrets versions access latest --secret="llm-openai-key" --impersonate-service-account="no-access-test@mindflow-devsecops-lab.iam.gserviceaccount.com"
```

**What you will see:**
```
ERROR: PERMISSION_DENIED: Permission 'secretmanager.versions.access' denied
```

This is exactly what happens when a pod tries to read a secret it is not authorised for. Layer 1 passed (you can impersonate), Layer 2 failed (the SA has no secret access).

### Step 2.4: Grant secret access and try again

```bash
gcloud secrets add-iam-policy-binding llm-openai-key --member="serviceAccount:no-access-test@mindflow-devsecops-lab.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
```

Wait ~60 seconds for IAM to propagate, then:

```bash
gcloud secrets versions access latest --secret="llm-openai-key" --impersonate-service-account="no-access-test@mindflow-devsecops-lab.iam.gserviceaccount.com"
```

**What you will see:** The secret value. Both layers now satisfied.

**What you just learned:** IAM is just bindings. `principal + role + resource`. Add a binding = access granted. Remove a binding = access revoked. That is the entire system.

---

## Part 3 — GCP Service Accounts in Depth

### What a Service Account actually is

A service account is an identity for a non-human workload. It has:
- An email address: `name@project.iam.gserviceaccount.com`
- Zero permissions by default
- You grant it roles just like you grant roles to users

**The two ways to use a service account:**

| Method | How it works | Security |
|---|---|---|
| **JSON key file** | Download a key, store it, present it | Static, never expires, can be stolen |
| **Impersonation / Workload Identity** | GCP issues a short-lived token automatically | Expires in 1 hour, no file to steal |

The JSON key file is what you want to eliminate. Let me show you both so you understand why.

### Step 3.1: The bad way — JSON key file

```bash
gcloud iam service-accounts create mindflow-api-sa --display-name="MindFlow API Service Account"
```

```bash
gcloud secrets add-iam-policy-binding llm-openai-key --member="serviceAccount:mindflow-api-sa@mindflow-devsecops-lab.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
```

```bash
gcloud iam service-accounts keys create mindflow-api-key.json --iam-account="mindflow-api-sa@mindflow-devsecops-lab.iam.gserviceaccount.com"
```

```bash
cat mindflow-api-key.json
```

**What you will see:** A JSON file with a private key. This file, if stolen, lets ANYONE call GCP APIs as `mindflow-api-sa` from ANYWHERE in the world with NO EXPIRY. This is the security problem Workload Identity solves.

```bash
GOOGLE_APPLICATION_CREDENTIALS=./mindflow-api-key.json gcloud secrets versions access latest --secret="llm-openai-key"
```

```bash
gcloud iam service-accounts keys delete $(python3 -c "import json; print(json.load(open('mindflow-api-key.json'))['private_key_id'])") --iam-account="mindflow-api-sa@mindflow-devsecops-lab.iam.gserviceaccount.com" --quiet
```

```bash
rm mindflow-api-key.json
```

You deleted the key. The service account still exists — it is the key that was dangerous.

### Step 3.2: List all service accounts in your project

```bash
gcloud iam service-accounts list
```

In the Codeway case study, this is what you do on Day 1 — export all service accounts, find the ones with active keys where the associated human has left.

### Step 3.3: See if a service account has active keys

```bash
gcloud iam service-accounts keys list --iam-account="mindflow-api-sa@mindflow-devsecops-lab.iam.gserviceaccount.com"
```

You should see only the system-managed key now (the one you deleted was user-managed). In your Day 1 audit at Codeway, you look for user-managed keys — those are the ones someone deliberately created and potentially stored somewhere insecure.

---

## Part 4 — Kubernetes Service Accounts

Before connecting to GCP, understand what a Kubernetes Service Account is.

### Step 4.1: Create a GKE cluster

```bash
gcloud container clusters create mindflow-cluster --region=europe-west1 --num-nodes=1 --machine-type=e2-small --workload-pool="mindflow-devsecops-lab.svc.id.goog"
```

This creates a small cluster — approximately $0.06/hour. Total cost for a few hours of learning: < $1 from your $300 credit.

The `--workload-pool` flag is critical — it enables Workload Identity on the cluster. Without it, you cannot link Kubernetes ServiceAccounts to GCP Service Accounts.

```bash
gcloud container clusters get-credentials mindflow-cluster --region=europe-west1
```

### Step 4.2: Understand Kubernetes Service Accounts

Every pod in Kubernetes has an identity within the cluster. By default, if you do not specify one, it gets the `default` ServiceAccount in its namespace.

```bash
kubectl create namespace wellness
```

```bash
kubectl get serviceaccount -n wellness
```

```bash
kubectl describe serviceaccount default -n wellness
```

**What you see:** The `default` ServiceAccount exists automatically. Every pod in the `wellness` namespace that does not specify a ServiceAccount will use this one.

```bash
kubectl create serviceaccount mindflow-api -n wellness
```

```bash
kubectl describe serviceaccount mindflow-api -n wellness
```

Right now this ServiceAccount has no GCP permissions. It is just an identity within Kubernetes — like having a staff badge that only works inside the building, not in the car park.

### Step 4.3: Deploy a pod and see its ServiceAccount in action

```bash
kubectl run test-pod --image=google/cloud-sdk:slim --namespace=wellness --overrides='{"spec":{"serviceAccountName":"mindflow-api"}}' -- sleep 3600
```

```bash
kubectl get pod test-pod -n wellness -w
```

```bash
kubectl exec -it test-pod -n wellness -- gcloud secrets versions access latest --secret="llm-openai-key" --project="mindflow-devsecops-lab"
```

**What you will see:** Permission denied. The Kubernetes ServiceAccount exists but has no GCP IAM binding yet. The pod cannot read the secret.

This is the state most pods are in without Workload Identity configured properly.

---

## Part 5 — Workload Identity: Connecting K8s SA to GCP SA

This is the key concept. You will link:
```
[Kubernetes ServiceAccount: mindflow-api in namespace wellness]
         ↕  (trust relationship)
[GCP Service Account: mindflow-api-sa@project.iam.gserviceaccount.com]
```

### Step 5.1: Annotate the Kubernetes ServiceAccount

Tell Kubernetes which GCP Service Account this KSA should impersonate:

```bash
kubectl annotate serviceaccount mindflow-api --namespace wellness iam.gke.io/gcp-service-account=mindflow-api-sa@mindflow-devsecops-lab.iam.gserviceaccount.com
```

### Step 5.2: Grant the GCP side — allow the KSA to impersonate the GSA

Tell GCP: "trust the Kubernetes ServiceAccount `mindflow-api` in namespace `wellness` to act as the GCP Service Account `mindflow-api-sa`"

```bash
gcloud iam service-accounts add-iam-policy-binding mindflow-api-sa@mindflow-devsecops-lab.iam.gserviceaccount.com --role="roles/iam.workloadIdentityUser" --member="serviceAccount:mindflow-devsecops-lab.svc.id.goog[wellness/mindflow-api]"
```

**Breaking down that `--member` value:**
```
serviceAccount:mindflow-devsecops-lab.svc.id.goog[wellness/mindflow-api]
│              │                                   │        │
│              │                                   │        └─ KSA name: mindflow-api
│              │                                   └─ namespace: wellness
│              └─ your GCP project Workload Identity pool
└─ type: serviceAccount (a GCP identity)
```

This is the binding that makes Workload Identity work. You are saying: "any pod in the `wellness` namespace using the `mindflow-api` Kubernetes ServiceAccount is trusted to be `mindflow-api-sa`".

### Step 5.3: Recreate the pod with the linked ServiceAccount

```bash
kubectl delete pod test-pod -n wellness
```

```bash
kubectl run test-pod --image=google/cloud-sdk:slim --namespace=wellness --overrides='{"spec":{"serviceAccountName":"mindflow-api"}}' -- sleep 3600
```

```bash
kubectl get pod test-pod -n wellness -w
```

### Step 5.4: Try accessing the secret — it should work now

```bash
kubectl exec -it test-pod -n wellness -- gcloud secrets versions access latest --secret="llm-openai-key" --project="mindflow-devsecops-lab"
```

**What you will see:** The secret value. No JSON key file anywhere. The pod authenticated using its Kubernetes identity.

**What happened under the hood:**
1. The pod's code called the GCP client library
2. The client library hit the GKE metadata server (`http://metadata.google.internal`)
3. The metadata server saw: "this pod has KSA `mindflow-api` in namespace `wellness`"
4. The metadata server issued a short-lived OIDC token proving this identity
5. GCP validated the OIDC token, saw the Workload Identity binding, issued a short-lived GCP access token for `mindflow-api-sa`
6. The access token was used to call Secret Manager
7. Secret Manager checked: "does `mindflow-api-sa` have `secretmanager.secretAccessor` on `llm-openai-key`?" → Yes → returns the secret

No JSON key. Token expires in 1 hour. An attacker who gets into the pod cannot take the credential outside the cluster.

### Step 5.5: Verify — what token does the pod actually hold?

```bash
kubectl exec -it test-pod -n wellness -- curl -s "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token" -H "Metadata-Flavor: Google"
```

You will see a JSON response with:
- `access_token` — the short-lived GCP token (looks like a long string)
- `expires_in` — time in seconds until it expires (around 3600 = 1 hour)
- `token_type` — "Bearer"

This token is what every GCP API call uses. It expires. It is automatically refreshed by the client library. It cannot be used outside the Kubernetes cluster's trust relationship.

---

## Part 6 — The Drift Detection Pattern

This is what you described in the case study (Terraform manages IAM bindings, any change outside Terraform triggers an alert).

### Step 6.1: Save the approved state

```bash
gcloud projects get-iam-policy mindflow-devsecops-lab --format=json > approved-iam-state.json
```

### Step 6.2: Simulate an unauthorized change

```bash
gcloud projects add-iam-policy-binding mindflow-devsecops-lab --member="serviceAccount:no-access-test@mindflow-devsecops-lab.iam.gserviceaccount.com" --role="roles/viewer"
```

### Step 6.3: Detect the drift

```bash
gcloud projects get-iam-policy mindflow-devsecops-lab --format=json > current-iam-state.json
```

```bash
python3 - <<'EOF'
import json

approved = json.load(open("approved-iam-state.json"))
current = json.load(open("current-iam-state.json"))

approved_bindings = {(b["role"], m) for b in approved["bindings"] for m in b["members"]}
current_bindings = {(b["role"], m) for b in current["bindings"] for m in b["members"]}

new_bindings = current_bindings - approved_bindings
removed_bindings = approved_bindings - current_bindings

if new_bindings:
    print("=== IAM DRIFT DETECTED: NEW BINDINGS (not in approved state) ===")
    for role, member in sorted(new_bindings):
        print(f"  + {member} → {role}")

if removed_bindings:
    print("=== IAM DRIFT DETECTED: REMOVED BINDINGS ===")
    for role, member in sorted(removed_bindings):
        print(f"  - {member} → {role}")

if not new_bindings and not removed_bindings:
    print("No IAM drift detected.")
EOF
```

**What you will see:**
```
=== IAM DRIFT DETECTED: NEW BINDINGS (not in approved state) ===
  + serviceAccount:no-access-test@... → roles/viewer
```

This is exactly what Terraform drift detection does at scale — compare the desired state (Terraform code) against the actual state (GCP IAM) and alert on differences.

---

## Part 7 — Simulate the Day 1 Access Audit

This is what you described doing on Day 1 at Codeway — export all IAM bindings, find the risk.

```bash
gcloud projects get-iam-policy mindflow-devsecops-lab --format=json > iam-audit.json
```

```bash
gcloud iam service-accounts list --format="value(email)" | while read sa; do keys=$(gcloud iam service-accounts keys list --iam-account="$sa" --managed-by=user --format="value(name)" 2>/dev/null); if [ -n "$keys" ]; then echo "USER-MANAGED KEYS FOUND: $sa"; gcloud iam service-accounts keys list --iam-account="$sa" --managed-by=user --format="table(name.basename(), validAfterTime, validBeforeTime)"; fi; done
```

**What this gives you:** Every service account with a user-managed key (one that a human created and downloaded). These are the ones that could be sitting on a laptop somewhere. In the Day 1 audit at Codeway, anything with a user-managed key becomes an immediate investigation item.

---

## Part 8 — Clean Up (Stop GKE Cost)

```bash
gcloud container clusters delete mindflow-cluster --region=europe-west1 --quiet
```

The service accounts and secrets remain — no cost for those. Recreate the cluster when you want to continue.

**Cost estimate for this exercise:** Running the cluster for 2–3 hours with an `e2-small` node costs approximately $0.12–$0.18 from your $300 credit.

---

## Summary — What You Can Now Say in the Interview

**When they ask "how does GKE Workload Identity work?"**

> "There are two parts. On the Kubernetes side, you annotate the ServiceAccount with the GCP Service Account email — `iam.gke.io/gcp-service-account`. On the GCP side, you bind the `roles/iam.workloadIdentityUser` role on the GSA for the member `project.svc.id.goog[namespace/ksa-name]`. When a pod starts with that KSA, GKE injects an OIDC token. When the pod calls a GCP API, the client library exchanges that OIDC token for a short-lived GCP access token scoped to the GSA's permissions. The token expires in an hour and is automatically refreshed. No JSON key file exists anywhere."

**When they ask "why eliminate static service account keys?"**

> "A JSON key file is a static credential with no expiry. If it is committed to git, stored on a laptop, or exfiltrated from a CI variable, an attacker can use it from anywhere in the world forever — until you manually rotate it. In my Day 1 audit I look specifically for user-managed service account keys where the associated human has left or the key has not been used recently. Those are immediate action items. Workload Identity eliminates the key entirely — the credential is short-lived, automatically rotated, and tied to the Kubernetes trust relationship."

**When they ask about the Day 1 access inventory**

> "I export all IAM bindings with `gcloud projects get-iam-policy`, list all service accounts with `gcloud iam service-accounts list`, and for each one check if there are user-managed keys with `gcloud iam service-accounts keys list --managed-by=user`. The combination of an active user-managed key and a service account whose owner's human account is dormant or gone — that is the finding I prioritise immediately."

---

## The Three Commands to Know Cold

```bash
gcloud projects get-iam-policy PROJECT_ID --format=json
```

```bash
gcloud iam service-accounts keys list --iam-account=SA_EMAIL --managed-by=user
```

```bash
gcloud iam service-accounts add-iam-policy-binding GSA_EMAIL --role="roles/iam.workloadIdentityUser" --member="serviceAccount:PROJECT_ID.svc.id.goog[NAMESPACE/KSA_NAME]"
```

---

*MindFlow DevSecOps Lab | GCP IAM & Workload Identity Guide*
