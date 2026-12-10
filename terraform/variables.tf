variable "credentials" {
  description = "path to the credentials key file"
  default     = "./keys/my-creds.json"
}

variable "project" {
  description = "GCP Project ID"
  default     = "peak-plating-508520-c3"
}

variable "region" {
  description = "region for the provider"
  default     = "europe-west2"
}

variable "location" {
  description = "location for the provider"
  default     = "europe-west2"
}

variable "bq_dataset_name" {
  description = "dataset name for Big Query dataset"
  default     = "demo_dataset"
}

variable "gcs_bucket_name" {
  description = "Storage bucket name (Globally unique)" #
  default     = "peak-plating-508520-c3-terra-bucket"
}

variable "gcs_storage_class" {
  description = "Storage class"
  default     = "STANDARD"
}