#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通知模块 - 支持邮件、Webhook等方式发送通知
"""

import sys
import smtplib
from pathlib import Path
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.logger import setup_logging


class EmailNotifier:
    """邮件通知器"""

    def __init__(self, config: Dict):
        self.config = config
        self.logger = setup_logging().get_logger(__name__)

        # SMTP配置
        self.smtp_server = config.get("smtp_server", "smtp.gmail.com")
        self.smtp_port = config.get("smtp_port", 587)
        self.username = config.get("username", "")
        self.password = config.get("password", "")
        self.from_addr = config.get("from_addr", self.username)
        self.to_addrs = config.get("to_addrs", [])
        self.use_tls = config.get("use_tls", True)

    def send_email(self, subject: str, content: str, content_type: str = "plain"):
        """
        发送邮件

        Args:
            subject: 邮件主题
            content: 邮件内容
            content_type: 内容类型 (plain/html)
        """
        if not self.to_addrs:
            self.logger.warning("没有配置收件人地址")
            return False

        server = None
        try:
            # 创建邮件
            msg = MIMEMultipart()
            msg["From"] = self.from_addr
            msg["To"] = ", ".join(self.to_addrs)
            msg["Subject"] = subject

            # 添加正文
            body = MIMEText(content, content_type, "utf-8")
            msg.attach(body)

            # 连接SMTP服务器
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            if self.use_tls:
                server.starttls()

            # 登录
            if self.username and self.password:
                server.login(self.username, self.password)

            # 发送邮件
            server.sendmail(self.from_addr, self.to_addrs, msg.as_string())

            self.logger.info(f"邮件已发送: {subject}")
            return True

        except Exception as e:
            self.logger.error(f"发送邮件失败: {e}")
            return False
        finally:
            if server:
                try:
                    server.quit()
                except Exception:
                    pass

    def send_email_with_attachment(
        self,
        subject: str,
        content: str,
        attachment_path: str,
        content_type: str = "plain",
    ):
        """
        发送带附件的邮件

        Args:
            subject: 邮件主题
            content: 邮件内容
            attachment_path: 附件路径
            content_type: 内容类型
        """
        if not self.to_addrs:
            self.logger.warning("没有配置收件人地址")
            return False

        server = None
        try:
            # 创建邮件
            msg = MIMEMultipart()
            msg["From"] = self.from_addr
            msg["To"] = ", ".join(self.to_addrs)
            msg["Subject"] = subject

            # 添加正文
            body = MIMEText(content, content_type, "utf-8")
            msg.attach(body)

            # 添加附件
            attachment = Path(attachment_path)
            if attachment.exists():
                with open(attachment, "rb") as f:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(f.read())
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f"attachment; filename= {attachment.name}",
                    )
                    msg.attach(part)

            # 连接SMTP服务器
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            if self.use_tls:
                server.starttls()

            # 登录
            if self.username and self.password:
                server.login(self.username, self.password)

            # 发送邮件
            server.sendmail(self.from_addr, self.to_addrs, msg.as_string())

            self.logger.info(f"带附件邮件已发送: {subject}")
            return True

        except Exception as e:
            self.logger.error(f"发送邮件失败: {e}")
            return False
        finally:
            if server:
                try:
                    server.quit()
                except Exception:
                    pass

    def send_crawl_notification(
        self, crawler_type: str, status: str, records_count: int, message: str = ""
    ):
        """
        发送爬虫执行通知

        Args:
            crawler_type: 爬虫类型
            status: 执行状态 (success/failed)
            records_count: 记录数
            message: 附加信息
        """
        status_text = "成功" if status == "success" else "失败"
        status_emoji = "✅" if status == "success" else "❌"

        subject = f"{status_emoji} 爬虫执行通知 - {crawler_type}"

        content = f"""
爬虫执行完成！

类型: {crawler_type}
状态: {status_text}
记录数: {records_count}
时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

{message}
        """

        return self.send_email(subject, content)


class WebhookNotifier:
    """Webhook通知器 - 支持钉钉、企业微信等"""

    def __init__(self, config: Dict):
        self.config = config
        self.logger = setup_logging().get_logger(__name__)
        self.webhook_url = config.get("webhook_url", "")
        self.webhook_type = config.get("type", "generic")  # dingtalk, wechat, generic

    def send_message(self, message: str):
        """发送Webhook消息"""
        if not self.webhook_url:
            self.logger.warning("未配置Webhook URL")
            return False

        try:
            import requests

            if self.webhook_type == "dingtalk":
                payload = {"msgtype": "text", "text": {"content": message}}
            elif self.webhook_type == "wechat":
                payload = {"msgtype": "text", "text": {"content": message}}
            else:
                payload = {"message": message}

            response = requests.post(self.webhook_url, json=payload, timeout=10)
            response.raise_for_status()

            self.logger.info("Webhook消息已发送")
            return True

        except Exception as e:
            self.logger.error(f"发送Webhook消息失败: {e}")
            return False


class NotificationManager:
    """通知管理器 - 统一管理所有通知方式"""

    def __init__(self, config: Dict):
        self.config = config
        self.logger = setup_logging().get_logger(__name__)

        # 初始化通知器
        self.email_notifier = None
        self.webhook_notifier = None

        if config.get("email", {}).get("enabled", False):
            self.email_notifier = EmailNotifier(config["email"])

        if config.get("webhook", {}).get("enabled", False):
            self.webhook_notifier = WebhookNotifier(config["webhook"])

    def send_notification(self, message: str, notification_type: str = "info"):
        """
        发送通知到所有启用的渠道

        Args:
            message: 消息内容
            notification_type: 通知类型 (info/success/warning/error)
        """
        emoji_map = {"info": "ℹ️", "success": "✅", "warning": "⚠️", "error": "❌"}

        emoji = emoji_map.get(notification_type, "ℹ️")
        full_message = f"{emoji} {message}"

        # 发送邮件通知
        if self.email_notifier:
            subject = f"爬虫通知 - {notification_type.upper()}"
            self.email_notifier.send_email(subject, full_message)

        # 发送Webhook通知
        if self.webhook_notifier:
            self.webhook_notifier.send_message(full_message)

        self.logger.info(f"通知已发送: {message}")

    def send_crawl_complete(
        self, crawler_type: str, status: str, records_count: int, duration: float
    ):
        """
        发送爬虫完成通知

        Args:
            crawler_type: 爬虫类型
            status: 状态
            records_count: 记录数
            duration: 执行时间(秒)
        """
        status_emoji = "✅" if status == "success" else "❌"
        status_text = "成功" if status == "success" else "失败"

        message = f"""
{status_emoji} 爬虫执行完成

类型: {crawler_type}
状态: {status_text}
记录数: {records_count:,}
耗时: {duration:.2f} 秒
时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        """

        # 发送邮件
        if self.email_notifier:
            subject = f"爬虫执行通知 - {crawler_type} {status_text}"
            self.email_notifier.send_email(subject, message)

        # 发送Webhook
        if self.webhook_notifier:
            self.webhook_notifier.send_message(message)

        self.logger.info(f"爬虫完成通知已发送: {crawler_type}")


if __name__ == "__main__":
    # 测试
    config = {
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "username": "your_email@gmail.com",
        "password": "your_password",
        "to_addrs": ["recipient@example.com"],
    }

    notifier = EmailNotifier(config)
    # notifier.send_email("测试邮件", "这是一封测试邮件")
