# 月の AWS 費用の予算通知。通知するだけで、費用は止めない。
# apply は手元からだけ行う。state は手元に置き、コミットしない。
terraform {
  required_version = ">= 1.5.7"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

# 認証情報は AWS_PROFILE で渡す。Budgets はリージョンを持たないサービス。
provider "aws" {
  region = "us-east-1"
}

resource "aws_budgets_budget" "monthly" {
  name        = "arxiv-trend-agent-monthly"
  budget_type = "COST"
  time_unit   = "MONTHLY"

  # 1,000 円を超えない金額。1 USD = 161 円なら、消費税 10% を足して約 890 円。
  limit_amount = "5"
  limit_unit   = "USD"

  # クレジットと返金を含めると、費用が 0 に見えて通知が届かないことがある。
  cost_types {
    include_credit = false
    include_refund = false
  }

  notification {
    notification_type          = "ACTUAL"
    comparison_operator        = "GREATER_THAN"
    threshold                  = 50
    threshold_type             = "PERCENTAGE"
    subscriber_email_addresses = [var.notification_email]
  }

  notification {
    notification_type          = "ACTUAL"
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    subscriber_email_addresses = [var.notification_email]
  }

  notification {
    notification_type          = "ACTUAL"
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    subscriber_email_addresses = [var.notification_email]
  }

  notification {
    notification_type          = "FORECASTED"
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    subscriber_email_addresses = [var.notification_email]
  }
}
