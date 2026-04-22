variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "ap-south-1"   # Mumbai — closest to India for DPDP compliance
}

variable "project" {
  description = "Project name prefix for all resources"
  type        = string
  default     = "acga"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "prod"
}

variable "db_password" {
  description = "RDS PostgreSQL master password"
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "FastAPI JWT secret key"
  type        = string
  sensitive   = true
}

variable "backend_image" {
  description = "ECR image URI for the backend container"
  type        = string
}

variable "vpc_cidr" {
  type    = string
  default = "10.0.0.0/16"
}

variable "public_subnet_cidrs" {
  type    = list(string)
  default = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "private_subnet_cidrs" {
  type    = list(string)
  default = ["10.0.10.0/24", "10.0.11.0/24"]
}

variable "backend_cpu" {
  type    = number
  default = 1024
}

variable "backend_memory" {
  type    = number
  default = 2048
}

variable "rds_instance_class" {
  type    = string
  default = "db.t3.medium"
}

variable "opensearch_instance_type" {
  type    = string
  default = "t3.small.search"
}
