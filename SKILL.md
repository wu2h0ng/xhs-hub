---
name: xhs-hub
description: 小红书生态数据自助采集。当用户需要查蒲公英达人、导出达人库、看创作者中心数据、监控笔记表现时使用。账号登录态由用户在首次使用时扫码/贴 Cookie 完成，之后所有操作通过本技能的工具完成。
---

# xhs-hub 使用流程

1. **确认登录**：调用 `list_accounts`。若目标账号未登录，优先引导 `login_with_cookie`（用户从浏览器复制 www.xiaohongshu.com 的 Cookie 整串）；用户无法提供 Cookie 时用 `login_start`（用户在运行 xhs-hub 的终端扫码），随后用 `check_login` 确认。
2. **明确任务**后调用对应工具：
   - 找达人 → 先 `pgy_categories` 选垂类，再 `pgy_search_kols` 初筛，`pgy_kol_detail` 核对单个达人
   - 批量建达人库交付 Excel → `pgy_export_kols`
   - 账号数据日报/周报 → `creator_notes`；有 Chrome 环境的机器上再用 `creator_dashboard` / `creator_fans`
3. **交付与提醒**：导出文件路径直接给用户；每次交付时提醒"数据仅内部使用，注意合规"。
4. **异常处理**：返回"登录态失效/SessionNotFound"时，重新走第 1 步登录流程；任务被占用（锁）时告知用户该账号正在执行其他任务，稍后重试。
