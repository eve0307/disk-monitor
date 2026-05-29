"""Path-to-software mapping for common Windows C-drive space hogs.

Each rule is (pattern, software_name, category, severity).
- pattern: case-insensitive substring match against the full path
- severity: "high" (known space hog), "medium", "low"
"""

Rule = tuple  # (pattern: str, name: str, category: str, severity: str)

RULES: list[Rule] = [
    # ==================== Chat & IM ====================
    (r"C:\Users\*\AppData\Roaming\Tencent\WeChat", "微信 (WeChat)", "聊天软件", "high"),
    (r"C:\Users\*\Documents\WeChat Files", "微信文件 (WeChat Files)", "聊天软件", "high"),
    (r"C:\Users\*\AppData\Roaming\Tencent\QQ", "QQ", "聊天软件", "high"),
    (r"C:\Users\*\Documents\Tencent Files", "QQ文件", "聊天软件", "high"),
    (r"C:\Users\*\AppData\Roaming\DingTalk", "钉钉 (DingTalk)", "聊天软件", "high"),
    (r"C:\Users\*\AppData\Roaming\Feishu", "飞书 (Feishu)", "聊天软件", "high"),
    (r"C:\Users\*\AppData\Roaming\Lark", "Lark", "聊天软件", "high"),
    (r"C:\Users\*\AppData\Roaming\WXWork", "企业微信 (WXWork)", "聊天软件", "high"),
    (r"C:\Users\*\AppData\Roaming\wxwork", "企业微信", "聊天软件", "high"),
    (r"C:\Users\*\AppData\Roaming\Telegram Desktop", "Telegram", "聊天软件", "medium"),
    (r"C:\Users\*\AppData\Roaming\Slack", "Slack", "聊天软件", "medium"),
    (r"C:\Users\*\AppData\Local\Discord", "Discord", "聊天软件", "medium"),

    # ==================== Browsers ====================
    (r"C:\Users\*\AppData\Local\Google\Chrome\User Data\Default\Cache", "Chrome 缓存", "浏览器", "high"),
    (r"C:\Users\*\AppData\Local\Google\Chrome\User Data", "Chrome 用户数据", "浏览器", "high"),
    (r"C:\Users\*\AppData\Local\Microsoft\Edge\User Data\Default\Cache", "Edge 缓存", "浏览器", "high"),
    (r"C:\Users\*\AppData\Local\Microsoft\Edge\User Data", "Edge 用户数据", "浏览器", "high"),
    (r"C:\Users\*\AppData\Local\Mozilla\Firefox\Profiles", "Firefox 用户数据", "浏览器", "medium"),
    (r"C:\Users\*\AppData\Roaming\Mozilla\Firefox\Profiles", "Firefox 用户数据", "浏览器", "medium"),
    (r"C:\Users\*\AppData\Local\360Chrome", "360浏览器", "浏览器", "high"),
    (r"C:\Users\*\AppData\Local\SogouExplorer", "搜狗浏览器", "浏览器", "medium"),
    (r"C:\Users\*\AppData\Local\QQBrowser", "QQ浏览器", "浏览器", "medium"),
    (r"C:\Users\*\AppData\Roaming\Opera Software", "Opera", "浏览器", "low"),

    # ==================== Office & Documents ====================
    (r"C:\Users\*\AppData\Roaming\Microsoft\Word", "Word 自动恢复", "办公软件", "medium"),
    (r"C:\Users\*\AppData\Roaming\Microsoft\Excel", "Excel 自动恢复", "办公软件", "medium"),
    (r"C:\Users\*\AppData\Roaming\Microsoft\Office\Recent", "Office 最近文件", "办公软件", "low"),
    (r"C:\Users\*\AppData\Local\Microsoft\Office\UnsavedFiles", "Office 未保存文件", "办公软件", "medium"),
    (r"C:\Users\*\AppData\Roaming\Microsoft\Templates", "Office 模板", "办公软件", "low"),
    (r"C:\Users\*\AppData\Roaming\Kingsoft\wps", "WPS Office 数据", "办公软件", "high"),
    (r"C:\Users\*\AppData\Local\Kingsoft\WPS Office", "WPS Office 缓存", "办公软件", "high"),
    (r"C:\Users\*\AppData\Roaming\Kingsoft\office6", "WPS Office 自动备份", "办公软件", "medium"),
    (r"C:\Users\*\AppData\Roaming\WPS", "WPS 用户数据", "办公软件", "medium"),
    (r"C:\Users\*\AppData\Roaming\Adobe\Acrobat", "Adobe Acrobat 缓存", "办公软件", "medium"),

    # ==================== Download / Cloud Storage ====================
    (r"C:\Users\*\AppData\Roaming\Thunder", "迅雷", "下载工具", "high"),
    (r"C:\Users\*\AppData\Local\Thunder Network", "迅雷", "下载工具", "high"),
    (r"C:\Users\*\AppData\Roaming\BaiduNetdisk", "百度网盘", "下载工具", "high"),
    (r"C:\Users\*\AppData\Roaming\baidunetdisk", "百度网盘", "下载工具", "high"),
    (r"C:\Users\*\AppData\Roaming\IDM", "IDM 下载器", "下载工具", "medium"),
    (r"C:\Users\*\AppData\Roaming\DMCache", "IDM 缓存", "下载工具", "high"),
    (r"C:\Users\*\AppData\Local\Microsoft\OneDrive", "OneDrive 缓存", "云存储", "high"),
    (r"C:\Users\*\OneDrive", "OneDrive", "云存储", "high"),
    (r"C:\Users\*\AppData\Local\iCloudDrive", "iCloud 云盘", "云存储", "medium"),
    (r"C:\Users\*\AppData\Roaming\Apple Computer\MobileSync", "iTunes 备份", "云存储", "high"),
    (r"C:\Users\*\AppData\Roaming\Apple Computer\Logs", "iTunes 日志", "云存储", "low"),

    # ==================== System: Windows Update ====================
    (r"C:\Windows\SoftwareDistribution", "Windows Update 缓存", "系统", "high"),
    (r"C:\Windows\servicing\LCU", "Windows 更新组件缓存", "系统", "high"),
    (r"C:\Windows\WinSxS\Temp", "WinSxS 临时文件", "系统", "high"),
    (r"C:\Windows\WinSxS\Backup", "WinSxS 备份", "系统", "medium"),
    (r"C:\Windows\WinSxS\ManifestCache", "WinSxS 清单缓存", "系统", "medium"),
    (r"C:\Windows\WinSxS", "WinSxS 组件存储", "系统", "high"),
    (r"C:\Windows\Logs\CBS", "组件服务日志", "系统", "medium"),
    (r"C:\Windows\CbsTemp", "Windows Update 临时文件", "系统", "high"),

    # ==================== System: Temp & Cache ====================
    (r"C:\Windows\Temp", "Windows 系统临时文件", "系统", "high"),
    (r"C:\Users\*\AppData\Local\Temp", "用户临时文件", "系统", "high"),
    (r"C:\Windows\Prefetch", "应用程序预读取缓存", "系统", "medium"),
    (r"C:\Windows\Installer", "Windows Installer 缓存", "系统", "high"),
    (r"C:\ProgramData\Package Cache", "程序包安装缓存", "系统", "high"),
    (r"C:\Windows\assembly\NativeImages", ".NET 预编译缓存", "系统", "medium"),

    # ==================== System: Logs & Diagnostics ====================
    (r"C:\Windows\Logs", "Windows 系统日志", "系统", "medium"),
    (r"C:\Windows\System32\LogFiles", "系统日志文件", "系统", "medium"),
    (r"C:\Windows\System32\winevt\Logs", "Windows 事件日志", "系统", "high"),
    (r"C:\ProgramData\Microsoft\Windows\WER", "Windows 错误报告", "系统", "medium"),
    (r"C:\Windows\Minidump", "系统崩溃转储文件", "系统", "medium"),
    (r"C:\Windows\Memory.dmp", "内存转储文件", "系统", "high"),
    (r"C:\Windows\LiveKernelReports", "内核诊断报告", "系统", "medium"),

    # ==================== System: Recycle & Restore ====================
    (r"C:\$Recycle.Bin", "回收站", "系统", "high"),
    (r"C:\System Volume Information", "系统还原点 / 卷影副本", "系统", "high"),
    (r"C:\Windows\System32\config\RegBack", "注册表备份", "系统", "low"),

    # ==================== System: Search & Index ====================
    (r"C:\ProgramData\Microsoft\Search\Data", "Windows 搜索索引", "系统", "high"),
    (r"C:\ProgramData\Microsoft\Search", "Windows 搜索数据", "系统", "medium"),

    # ==================== System: Delivery Optimization ====================
    (r"C:\Windows\DeliveryOptimization", "Windows 传递优化缓存", "系统", "high"),
    (r"C:\Windows\SoftwareDistribution\DeliveryOptimization", "Windows 传递优化", "系统", "high"),

    # ==================== System: Other ====================
    (r"C:\Windows\ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization", "Delivery Optimization", "系统", "high"),
    (r"C:\hiberfil.sys", "休眠文件 (hiberfil.sys)", "系统", "high"),
    (r"C:\pagefile.sys", "虚拟内存页面文件 (pagefile.sys)", "系统", "high"),
    (r"C:\swapfile.sys", "交换文件 (swapfile.sys)", "系统", "medium"),
    (r"C:\ProgramData\Microsoft\Windows Defender", "Windows Defender 扫描缓存", "系统", "high"),
    (r"C:\ProgramData\Microsoft\Windows\AppRepository", "Windows App 仓库缓存", "系统", "medium"),
    (r"C:\Users\*\AppData\Local\FontCache", "字体缓存", "系统", "low"),
    (r"C:\Users\*\AppData\Local\Microsoft\Windows\Explorer", "文件资源管理器缩略图缓存", "系统", "medium"),
    (r"C:\Users\*\AppData\Local\Microsoft\Windows\INetCache", "IE / 旧版 Edge 缓存", "系统", "medium"),
    (r"C:\Users\*\AppData\Local\Microsoft\Windows\Notifications", "Windows 通知缓存", "系统", "low"),
    (r"C:\Users\*\AppData\Local\Microsoft\Terminal Server Client", "远程桌面连接缓存", "系统", "low"),
    (r"C:\Windows\System32\DriverStore\FileRepository", "驱动程序备份仓库", "系统", "high"),
    (r"C:\ProgramData\Microsoft\Windows\DeviceMetadataCache", "设备元数据缓存", "系统", "low"),
    (r"C:\Users\*\AppData\Local\D3DSCache", "Direct3D 着色器缓存", "系统", "medium"),
    (r"C:\Users\*\AppData\Local\NVIDIA\DXCache", "NVIDIA DX 缓存", "系统", "medium"),
    (r"C:\Users\*\AppData\Local\AMD\DxCache", "AMD DX 缓存", "系统", "medium"),

    # ==================== Media & Entertainment ====================
    (r"C:\Users\*\AppData\Roaming\NetEase\CloudMusic", "网易云音乐", "娱乐", "medium"),
    (r"C:\Users\*\AppData\Local\Netease\CloudMusic", "网易云音乐缓存", "娱乐", "high"),
    (r"C:\Users\*\AppData\Roaming\Spotify", "Spotify 缓存", "娱乐", "medium"),
    (r"C:\Users\*\AppData\Local\Spotify", "Spotify 缓存", "娱乐", "medium"),
    (r"C:\Users\*\AppData\Roaming\Tencent\Video", "腾讯视频", "娱乐", "medium"),
    (r"C:\Users\*\AppData\Local\Tencent\Video", "腾讯视频缓存", "娱乐", "high"),
    (r"C:\Users\*\AppData\Roaming\iqiyi", "爱奇艺", "娱乐", "medium"),
    (r"C:\Users\*\AppData\Local\iqiyi", "爱奇艺缓存", "娱乐", "high"),
    (r"C:\Users\*\AppData\Roaming\Youku", "优酷", "娱乐", "medium"),
    (r"C:\Users\*\AppData\Local\Youku", "优酷缓存", "娱乐", "high"),
    (r"C:\Users\*\AppData\Local\Bilibili", "B站 缓存", "娱乐", "medium"),

    # ==================== Development Tools ====================
    (r"C:\Users\*\AppData\Roaming\npm-cache", "npm 缓存", "开发工具", "medium"),
    (r"C:\Users\*\AppData\Local\pip\cache", "pip 缓存", "开发工具", "low"),
    (r"C:\Users\*\.gradle\caches", "Gradle 缓存", "开发工具", "medium"),
    (r"C:\Users\*\AppData\Local\Microsoft\VisualStudio", "Visual Studio 缓存", "开发工具", "high"),
    (r"C:\Users\*\.docker\desktop", "Docker Desktop 数据", "开发工具", "high"),

    # ==================== Cross-platform tail patterns ====================
    # These match distinctive path suffixes regardless of platform prefix,
    # so they work on both Windows (C:\Users\...\AppData\...) and
    # macOS (/Users/.../Library/Application Support/...).

    # Chat & IM (cross-platform tails)
    (r"*\Tencent\WeChat", "微信 (WeChat)", "聊天软件", "high"),
    (r"*\Documents\WeChat Files", "微信文件 (WeChat Files)", "聊天软件", "high"),
    (r"*\Tencent\QQ", "QQ", "聊天软件", "high"),
    (r"*\Documents\Tencent Files", "QQ文件", "聊天软件", "high"),
    (r"*\DingTalk", "钉钉 (DingTalk)", "聊天软件", "high"),

    # 飞书 (Feishu) / LarkShell — macOS 上飞书使用 LarkShell 作为运行时
    (r"*\LarkShell", "飞书缓存 (LarkShell)", "聊天软件", "high"),
    (r"*\com.bytedance.macos.feishu", "飞书 (Feishu)", "聊天软件", "high"),
    (r"*\com.bytedance.feishu", "飞书 (Feishu)", "聊天软件", "high"),
    (r"*\Application Support\Feishu", "飞书 (Feishu)", "聊天软件", "high"),
    (r"*\Feishu\data", "飞书 (Feishu)", "聊天软件", "high"),
    (r"*\Feishu\storage", "飞书 (Feishu)", "聊天软件", "high"),
    (r"*\AppData\Roaming\Feishu", "飞书 (Feishu)", "聊天软件", "high"),

    # Lark = 飞书国际版 (非中国区)；用 \Lark\* 确保是整个目录名，不会误匹配 LarkShell
    (r"*\AppData\Roaming\Lark\*", "Lark (飞书国际版)", "聊天软件", "high"),
    (r"*\AppData\Local\Lark\*", "Lark (飞书国际版)", "聊天软件", "high"),
    (r"*\Application Support\Lark\*", "Lark (飞书国际版)", "聊天软件", "high"),
    (r"*\Containers\com.bytedance.lark", "Lark (飞书国际版)", "聊天软件", "high"),
    (r"*\larklauncher", "Lark (飞书国际版)", "聊天软件", "high"),
    (r"*\WXWork", "企业微信", "聊天软件", "high"),
    (r"*\wxwork", "企业微信", "聊天软件", "high"),
    (r"*\Telegram Desktop", "Telegram", "聊天软件", "medium"),
    (r"*\Slack", "Slack", "聊天软件", "medium"),
    (r"*\Discord", "Discord", "聊天软件", "medium"),

    # Browsers (cross-platform)
    (r"*\Google\Chrome\User Data\Default\Cache", "Chrome 缓存", "浏览器", "high"),
    (r"*\Google\Chrome\User Data", "Chrome 用户数据", "浏览器", "high"),
    (r"*\Google\Chrome", "Chrome", "浏览器", "high"),
    (r"*\Microsoft\Edge\User Data\Default\Cache", "Edge 缓存", "浏览器", "high"),
    (r"*\Microsoft\Edge\User Data", "Edge 用户数据", "浏览器", "high"),
    (r"*\Mozilla\Firefox\Profiles", "Firefox 用户数据", "浏览器", "medium"),
    (r"*\360Chrome\Chrome\User Data", "360浏览器", "浏览器", "high"),
    (r"*\QQBrowser\User Data", "QQ浏览器", "浏览器", "medium"),

    # Office (cross-platform)
    (r"*\Microsoft\Word", "Word 自动恢复", "办公软件", "medium"),
    (r"*\Microsoft\Excel", "Excel 自动恢复", "办公软件", "medium"),
    (r"*\Microsoft\Office\UnsavedFiles", "Office 未保存文件", "办公软件", "medium"),
    (r"*\Kingsoft\wps", "WPS Office 数据", "办公软件", "high"),
    (r"*\Kingsoft\WPS Office", "WPS Office 缓存", "办公软件", "high"),
    (r"*\Kingsoft\office6", "WPS Office 自动备份", "办公软件", "medium"),

    # Download / Cloud (cross-platform)
    (r"*\Thunder\Profiles", "迅雷", "下载工具", "high"),
    (r"*\Thunder Network", "迅雷", "下载工具", "high"),
    (r"*\BaiduNetdisk", "百度网盘", "下载工具", "high"),
    (r"*\baidunetdisk", "百度网盘", "下载工具", "high"),
    (r"*\IDM\DwnlData", "IDM 下载缓存", "下载工具", "high"),
    (r"*\Microsoft\OneDrive", "OneDrive", "云存储", "high"),
    (r"*\OneDrive\Logs", "OneDrive 日志", "云存储", "high"),

    # System (cross-platform — common cache/log directories)
    (r"*\SoftwareDistribution\Download", "Windows Update 缓存", "系统", "high"),
    (r"*\DeliveryOptimization", "Windows 传递优化", "系统", "high"),
    (r"*\Windows Defender\Scans", "Windows Defender 扫描缓存", "系统", "high"),
    (r"*\System Volume Information", "系统还原点", "系统", "high"),

    # Media (cross-platform)
    (r"*\NetEase\CloudMusic", "网易云音乐", "娱乐", "medium"),
    (r"*\Netease\CloudMusic", "网易云音乐缓存", "娱乐", "high"),
    (r"*\Spotify\Users", "Spotify 缓存", "娱乐", "medium"),
    (r"*\Tencent\Video", "腾讯视频", "娱乐", "medium"),
    (r"*\iqiyi\GeeCache", "爱奇艺缓存", "娱乐", "medium"),
    (r"*\Bilibili\cache", "B站 缓存", "娱乐", "medium"),

    # Dev tools (cross-platform)
    (r"*\npm-cache", "npm 缓存", "开发工具", "medium"),
    (r"*\.gradle\caches", "Gradle 缓存", "开发工具", "medium"),
    (r"*\pip\cache", "pip 缓存", "开发工具", "low"),
]


def identify(path: str) -> tuple[str, str, str]:
    """Return (software_name, category, severity) for a path, or ('', '', '') if unknown.

    The path is normalised to use backslashes and patterns use * as wildcard
    segments. Matching is case-insensitive substring match after normalisation.
    """
    normalised = path.replace("/", "\\").lower()

    for pattern, name, category, severity in RULES:
        # Convert pattern: replace * with actual wildcard logic
        # Pattern format: C:\Users\*\AppData\... — * matches one path segment
        p = pattern.lower()

        # Build a check: split by *, each segment must appear in order
        segments = p.split("*")
        pos = 0
        match = True
        for seg in segments:
            idx = normalised.find(seg, pos)
            if idx == -1:
                match = False
                break
            pos = idx + len(seg)
        if match:
            return (name, category, severity)

    return ("", "", "")
