cterraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "eu-north-1" # Europe (Stockholm)
}

# 1. Amazon S3 Bucket for storing generated Markdown travel plans
resource "aws_s3_bucket" "travel_plans" {
  bucket = "smart-travel-plans-sedat-2026"

  tags = {
    Project     = "Smart Weekend Travel Agent"
    Environment = "Production"
  }
}

resource "aws_s3_bucket_public_access_block" "travel_plans_block" {
  bucket                  = aws_s3_bucket.travel_plans.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# 2. IAM Role & Instance Profile so EC2 can access S3 without hardcoded keys
resource "aws_iam_role" "ec2_s3_role" {
  name = "EC2-TravelAgent-S3-Role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ec2.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "s3_access" {
  role       = aws_iam_role.ec2_s3_role.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonS3FullAccess"
}

resource "aws_iam_instance_profile" "ec2_profile" {
  name = "EC2-TravelAgent-Profile"
  role = aws_iam_role.ec2_s3_role.name
}

# 3. Security Group allowing HTTP (80) and SSH (22)
resource "aws_security_group" "web_sg" {
  name        = "smart-travel-agent-sg"
  description = "Allow HTTP and SSH inbound traffic"

  ingress {
    description = "HTTP Public Web Traffic"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "SSH Admin Access"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# 4. Latest Amazon Linux 2023 AMI in Stockholm
data "aws_ami" "al2023" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-2023.*-x86_64"]
  }
}

# 5. EC2 Web Server Instance (Flask + Gunicorn + Nginx)
resource "aws_instance" "travel_agent_server" {
  ami                    = data.aws_ami.al2023.id
  instance_type          = "t3.micro"
  iam_instance_profile   = aws_iam_instance_profile.ec2_profile.name
  vpc_security_group_ids = [aws_security_group.web_sg.id]

  tags = {
    Name    = "smart-travel-agent-server"
    Project = "Smart Weekend Travel Agent"
  }
}