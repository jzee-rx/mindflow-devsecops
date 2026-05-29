# Simulated GCP infrastructure for MindFlow
# This file has deliberate IaC misconfigurations — Checkov will catch them
# Fix each one and re-run Checkov to see the findings disappear

terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = "codeway-mindflow-prod"
  region  = "europe-west1"
}

# FINDING 1: Storage bucket with no encryption (Checkov: CKV_GCP_62)
# FINDING 2: Bucket allows public access (Checkov: CKV_GCP_28)
# FINDING 3: No versioning enabled (Checkov: CKV_GCP_78)
resource "google_storage_bucket" "journal_data" {
  name     = "mindflow-journal-data-prod"
  location = "EU"

  # Missing: uniform_bucket_level_access = true
  # Missing: encryption { default_kms_key_name = "..." }
  # Missing: versioning { enabled = true }
  # Missing: lifecycle rule for data retention
}

# FINDING 4: Firewall rule allows SSH from all IPs (Checkov: CKV_GCP_77)
resource "google_compute_firewall" "allow_ssh" {
  name    = "mindflow-allow-ssh"
  network = "default"

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }

  # This should be restricted to a specific IP range, not 0.0.0.0/0
  source_ranges = ["0.0.0.0/0"]
}

# FINDING 5: Cloud SQL with public IP (Checkov: CKV_GCP_6)
resource "google_sql_database_instance" "mindflow_db" {
  name             = "mindflow-postgres-prod"
  database_version = "POSTGRES_15"
  region           = "europe-west1"

  settings {
    tier = "db-f1-micro"

    ip_configuration {
      # Missing: ipv4_enabled = false
      # Missing: private_network = ...
      ipv4_enabled = true    # public IP — should be false in production
    }

    # Missing: backup_configuration { enabled = true }
  }
}

# SECURE EXAMPLE: how the bucket SHOULD look after fixing the findings
# Uncomment this and comment out the insecure version above to see Checkov pass
#
# resource "google_storage_bucket" "journal_data_secure" {
#   name                        = "mindflow-journal-data-prod"
#   location                    = "EU"
#   uniform_bucket_level_access = true
#
#   versioning {
#     enabled = true
#   }
#
#   encryption {
#     default_kms_key_name = google_kms_crypto_key.journal_key.id
#   }
#
#   lifecycle_rule {
#     action { type = "Delete" }
#     condition { age = 90 }   # GDPR retention: 90-day max for flow logs
#   }
# }
