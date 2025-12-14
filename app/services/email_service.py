"""
Email Service.

メール配信のビジネスロジックを提供する。
"""

import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class EmailService:
    """
    メール配信サービス.

    各種メール送信機能を提供する。
    実際のメール送信はSMTPまたは外部サービス（SendGrid等）を使用。
    """

    def __init__(
        self,
        db: AsyncSession,
        smtp_host: Optional[str] = None,
        smtp_port: int = 587,
        smtp_user: Optional[str] = None,
        smtp_password: Optional[str] = None,
        from_address: str = "noreply@example.com",
    ) -> None:
        """
        Initialize service.

        Args:
            db: AsyncSession instance.
            smtp_host: SMTPサーバーホスト
            smtp_port: SMTPサーバーポート
            smtp_user: SMTP認証ユーザー
            smtp_password: SMTP認証パスワード
            from_address: 送信元メールアドレス
        """
        self.db = db
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.from_address = from_address

    async def send_email(
        self,
        to_address: str,
        subject: str,
        body_text: str,
        body_html: Optional[str] = None,
    ) -> bool:
        """
        メールを送信する.

        Args:
            to_address: 送信先メールアドレス
            subject: 件名
            body_text: 本文（プレーンテキスト）
            body_html: 本文（HTML、任意）

        Returns:
            送信成功したかどうか
        """
        # 実際の実装ではSMTPまたは外部APIを使用
        # ここではログ出力のみ（モック実装）
        logger.info(
            f"Sending email to {to_address}: {subject}",
            extra={
                "to": to_address,
                "subject": subject,
                "body_length": len(body_text),
            },
        )

        # 開発環境ではログ出力のみ
        if not self.smtp_host:
            logger.warning("SMTP not configured, email not sent")
            return True  # 開発時はTrueを返す

        try:
            import smtplib
            from email.mime.multipart import MIMEMultipart
            from email.mime.text import MIMEText

            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.from_address
            msg["To"] = to_address

            # テキスト部分
            part1 = MIMEText(body_text, "plain", "utf-8")
            msg.attach(part1)

            # HTML部分（あれば）
            if body_html:
                part2 = MIMEText(body_html, "html", "utf-8")
                msg.attach(part2)

            # SMTP送信
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                if self.smtp_user and self.smtp_password:
                    server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.from_address, to_address, msg.as_string())

            return True

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    async def send_highlight_notification(
        self,
        to_address: str,
        user_name: str,
        week_start: str,
        highlights: list[dict],
    ) -> bool:
        """
        週次ハイライト通知メールを送信する.

        Args:
            to_address: 送信先メールアドレス
            user_name: ユーザー名
            week_start: 週開始日
            highlights: ハイライトリスト

        Returns:
            送信成功したかどうか
        """
        subject = f"【週次ハイライト】{week_start}週のトップ投稿"

        # テキスト本文
        body_text = f"""
{user_name}さん

今週のハイライト投稿をお届けします。

"""
        for i, h in enumerate(highlights[:5], 1):
            body_text += f"{i}. {h.get('title', '無題')} (スコア: {h.get('score', 0):.1f})\n"

        body_text += """

詳細はアプリでご確認ください。

---
このメールは自動送信されています。
"""

        # HTML本文
        body_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: #4F46E5; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; }}
        .highlight-item {{ padding: 15px; border-bottom: 1px solid #eee; }}
        .rank {{ font-size: 24px; font-weight: bold; color: #4F46E5; }}
        .title {{ font-size: 16px; font-weight: bold; }}
        .score {{ color: #666; font-size: 14px; }}
        .footer {{ text-align: center; padding: 20px; color: #999; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>週次ハイライト</h1>
            <p>{week_start}週</p>
        </div>
        <div class="content">
            <p>{user_name}さん</p>
            <p>今週のハイライト投稿をお届けします。</p>
"""
        for i, h in enumerate(highlights[:5], 1):
            body_html += f"""
            <div class="highlight-item">
                <span class="rank">#{i}</span>
                <span class="title">{h.get('title', '無題')}</span>
                <span class="score">スコア: {h.get('score', 0):.1f}</span>
            </div>
"""
        body_html += """
        </div>
        <div class="footer">
            このメールは自動送信されています。
        </div>
    </div>
</body>
</html>
"""

        return await self.send_email(
            to_address=to_address,
            subject=subject,
            body_text=body_text,
            body_html=body_html,
        )

    async def send_bulk_highlight_notification(
        self,
        recipients: list[dict],
        week_start: str,
        highlights: list[dict],
    ) -> dict:
        """
        複数ユーザーにハイライト通知を一括送信する.

        Args:
            recipients: 受信者リスト（email, name）
            week_start: 週開始日
            highlights: ハイライトリスト

        Returns:
            送信結果（成功数、失敗数）
        """
        success_count = 0
        fail_count = 0

        for recipient in recipients:
            result = await self.send_highlight_notification(
                to_address=recipient["email"],
                user_name=recipient["name"],
                week_start=week_start,
                highlights=highlights,
            )
            if result:
                success_count += 1
            else:
                fail_count += 1

        return {
            "total": len(recipients),
            "success": success_count,
            "failed": fail_count,
        }

    async def send_survey_invitation(
        self,
        to_address: str,
        user_name: str,
        survey_title: str,
        survey_url: str,
    ) -> bool:
        """
        アンケート依頼メールを送信する.

        Args:
            to_address: 送信先メールアドレス
            user_name: ユーザー名
            survey_title: アンケートタイトル
            survey_url: アンケートURL

        Returns:
            送信成功したかどうか
        """
        subject = f"【アンケート】{survey_title}へのご協力のお願い"

        body_text = f"""
{user_name}さん

下記アンケートへのご協力をお願いいたします。

アンケート: {survey_title}
URL: {survey_url}

ご回答いただけますと幸いです。

---
このメールは自動送信されています。
"""

        body_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: #4F46E5; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; }}
        .button {{ display: inline-block; padding: 12px 24px; background: #4F46E5; color: white; text-decoration: none; border-radius: 4px; }}
        .footer {{ text-align: center; padding: 20px; color: #999; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>アンケートのお願い</h1>
        </div>
        <div class="content">
            <p>{user_name}さん</p>
            <p>下記アンケートへのご協力をお願いいたします。</p>
            <h3>{survey_title}</h3>
            <p><a href="{survey_url}" class="button">アンケートに回答する</a></p>
        </div>
        <div class="footer">
            このメールは自動送信されています。
        </div>
    </div>
</body>
</html>
"""

        return await self.send_email(
            to_address=to_address,
            subject=subject,
            body_text=body_text,
            body_html=body_html,
        )
