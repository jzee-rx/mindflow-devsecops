# Vault policy for the MindFlow GitLab CI job
# Grants read-only access to only the secrets this job needs
# Nothing else — principle of least privilege

path "secret/data/llm/openai" {
  capabilities = ["read"]
}

path "secret/data/llm/anthropic" {
  capabilities = ["read"]
}

# Explicitly deny everything else
path "secret/*" {
  capabilities = ["deny"]
}

path "sys/*" {
  capabilities = ["deny"]
}
