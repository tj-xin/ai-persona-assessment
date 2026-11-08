# 正式采集启用条件

正式采集默认关闭。部署后可先保持关闭并验证页面。开发环境继续使用 `DATABASE_URL`、`AI_PERSONA_LOCAL_SUBMISSIONS=1` 和本地 `AI_PERSONA_ADMIN_TOKEN`，写入 `local_test`。生产进程单独配置正式数据库，不复制开发环境文件。

## 正式配置

- `AI_PERSONA_COLLECTION_MODE=research` 是正式开启开关。仅在以下配置齐全并完成验收后，由指定负责人设置。
- `AI_PERSONA_CONSENT_APPROVED=1` 仅由负责确认正式告知文本的人设置。`AI_PERSONA_RESEARCH_CONSENT` 为包含 `version`、`purpose`、`eligibility`、`dataUse`、`contact`、`retention`、`withdrawal` 的 JSON 对象。版本必须唯一。文本调整后更新版本，保留经确认的历史文本供复核。服务端校验明确确认和当前版本，数据库记录该确认随答卷提交的服务端时间。该记录无法证明参与者实际阅读或符合招募资格。
- `AI_PERSONA_RESEARCH_ORIGIN` 为正式 HTTPS 源，仅含协议、域名及必要端口。`AI_PERSONA_PUBLIC_URL` 可选，用于分享卡片。
- `AI_PERSONA_RESEARCH_DATABASE_URL` 使用正式库的应用账号，`AI_PERSONA_RESEARCH_EXPORT_DATABASE_URL` 使用同库的独立只读账号。两条连接均需 `sslmode=verify-full`，并配置可信 CA。测试库与正式库使用独立数据库和凭据。实际私网、TLS、角色权限和 CA 必须在目标环境验证。
- `AI_PERSONA_RESULT_KEY` 为 32 字节随机密钥，以 64 位十六进制配置。正式导出另需两个独立随机秘密 `AI_PERSONA_RESEARCH_EXPORT_TOKEN` 和 `AI_PERSONA_EXPORT_PROXY_KEY`，均至少 32 字符。密钥只在受限的服务端配置中保存。轮换结果密钥会使旧结果凭证失效。
- 用独立的 DDL 账号设置 `AI_PERSONA_RESEARCH_MIGRATION_DATABASE_URL`，通过生产进程外的受控环境执行 `node scripts/migrate.mjs --research`。确认连接目标后再迁移。运行时应用账号只需表的 INSERT 与必要 SELECT，导出账号只需 SELECT。按需撤销额外默认授权，确认账号无建表、改表或删除权限。云端配置自动备份并演练恢复。

## 代理与运维

Next.js 只监听本机，Nginx 提供 HTTPS。正式导出位置只允许受控网络访问，并由 Nginx 覆盖 `X-AI-Persona-Export-Proxy`，向上游注入代理密钥。其他代理路径不得接受客户端传入的同名头。管理员还需在请求的 Authorization 头提供独立 Bearer 令牌。审计记录时间、来源模式和响应状态，当前共享令牌无法识别具体管理员。日志禁止记录请求体、凭据和 Cookie。

提交与导出的应用限流分别为每进程每分钟 90 次和 12 次，所有来源共用窗口。它无需采集 IP，重启会清空计数，多进程间不共享，也无法阻止匿名用户使用新标识重复作答。公网入口需再配置代理层请求体限制（8 KiB）、读超时和限流，并验证校园共享网络的通过率。若研究要求一人一份，需由研究团队另行确认招募或一次性凭证方案。

正式开放前在独立验证库跑完同意、保存、重试、结果访问和导出检查。现有本地模拟数据不得作为正式数据导入。
