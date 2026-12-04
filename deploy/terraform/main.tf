terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}
variable "region" {
  type = string
  default = "us-west-2"
}
variable "backup_bucket" {
  type = string
  description = "Globally unique private backup bucket name"
}
provider "aws" {
  region = var.region
}
resource "aws_ecr_repository" "aegis" {
  name = "aegis"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
}
resource "aws_s3_bucket" "backup" {
  bucket = var.backup_bucket
}
resource "aws_s3_bucket_public_access_block" "backup" {
  bucket = aws_s3_bucket.backup.id
  block_public_acls = true
  block_public_policy = true
  ignore_public_acls = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_versioning" "backup" {
  bucket = aws_s3_bucket.backup.id
  versioning_configuration {
    status = "Enabled"
  }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "backup" {
  bucket = aws_s3_bucket.backup.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}
output "image_repository" {
  value = aws_ecr_repository.aegis.repository_url
}
