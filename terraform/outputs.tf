output "alb_dns" {
  description = "Backend ALB DNS — use for API calls"
  value       = aws_lb.main.dns_name
}

output "cloudfront_url" {
  description = "Frontend CloudFront URL"
  value       = "https://${aws_cloudfront_distribution.frontend.domain_name}"
}

output "rds_endpoint" {
  description = "RDS PostgreSQL endpoint"
  value       = aws_db_instance.postgres.address
  sensitive   = true
}

output "opensearch_endpoint" {
  description = "OpenSearch Service endpoint"
  value       = aws_opensearch_domain.main.endpoint
  sensitive   = true
}

output "frontend_bucket" {
  description = "S3 bucket name for frontend deployment"
  value       = aws_s3_bucket.frontend.bucket
}

output "ecs_cluster" {
  description = "ECS cluster name"
  value       = aws_ecs_cluster.main.name
}

output "ecr_push_command" {
  description = "Reminder: build and push backend image before applying"
  value       = "aws ecr get-login-password | docker login --username AWS --password-stdin <account>.dkr.ecr.${var.aws_region}.amazonaws.com && docker build -t ${var.backend_image} . && docker push ${var.backend_image}"
}
