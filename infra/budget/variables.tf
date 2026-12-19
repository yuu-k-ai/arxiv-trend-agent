variable "notification_email" {
  description = "予算の通知を受け取るメールアドレス。リポジトリには書かない。"
  type        = string
  sensitive   = true

  validation {
    condition     = can(regex("^[^@ ]+@[^@ ]+$", var.notification_email))
    error_message = "メールアドレスの形式で指定してください。"
  }
}
