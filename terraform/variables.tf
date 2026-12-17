variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-2"
}

variable "project_name" {
  description = "Project name used in resource names and tags"
  type        = string
  default     = "nfl-player-alerts"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be either \"dev\" or \"prod\"."
  }
}

variable "schedule" {
  description = "How often to check for news"
  type        = string
  default     = "rate(30 minutes)"
}

variable "alert_email" {
  description = "Email address that receives alarm notifications"
  type        = string
}