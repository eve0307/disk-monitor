"""Cross-platform desktop notification support."""

import subprocess
import platform


def send_notification(title: str, message: str):
    """Send a system desktop notification.

    On macOS: uses osascript to post a User Notification.
    On Windows: uses PowerShell to invoke Windows.UI.Notifications.
    On Linux: uses notify-send.
    """
    system = platform.system()

    try:
        if system == "Darwin":
            _notify_mac(title, message)
        elif system == "Windows":
            _notify_windows(title, message)
        else:
            _notify_linux(title, message)
    except Exception:
        # Notification failure is non-critical — silently ignore
        pass


def _notify_mac(title: str, message: str):
    script = (
        f'display notification "{message}" with title "{title}" sound name "default"'
    )
    subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        timeout=5,
    )


def _notify_windows(title: str, message: str):
    # Use PowerShell toast notification — works on Windows 10+
    ps_script = f"""
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$textNodes = $template.GetElementsByTagName("text")
$textNodes.Item(0).AppendChild($template.CreateTextNode("{title}")) > $null
$textNodes.Item(1).AppendChild($template.CreateTextNode("{message}")) > $null
$toast = [Windows.UI.Notifications.ToastNotification]::new($template)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("DiskMonitor").Show($toast)
"""
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        timeout=10,
    )


def _notify_linux(title: str, message: str):
    subprocess.run(
        ["notify-send", title, message],
        capture_output=True,
        timeout=5,
    )
