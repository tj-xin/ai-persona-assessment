# 正式采集启用条件

正式采集默认关闭。部署后可先保持关闭并验证页面。开发环境继续使用 `DATABASE_URL`、`AI_PERSONA_LOCAL_SUBMISSIONS=1` 和本地 `AI_PERSONA_ADMIN_TOKEN`，写入 `local_test`。生产进程单独配置正式数据库，不复制开发环境文件。

## 正式配置

- `AI_PERSONA_COLLECTION_MODE=research` 是正式开启开关。仅在以下配置齐全并完成验收后，由指定负责人设置。
- `AI_PERSONA_CONSENT_APPROVED=1` 仅由负责确认正式告知文本的人设置。`AI_PERSONA_RESEARCH_CONSENT` 为包含 `version`、`purpose`、`eligibility`、`dataUse`、`contact`、`retention`、`withdrawal` 的 JSON 对象。版本必须唯一。文本调整后更新版本，保留经确认的历史文本供复核。服务端校验明确确认和当前版本，数据库记录该确认随答卷提交的服务端时间。该记录无法证明参与者实际阅读或符合招募资格。
- `AI_PERSONA_RESEARCH_ORIGIN` 为正式 HTTPS 源，仅含协议、域名及必要端口。`AI_PERSONA_PUBLIC_URL` 可选，用于分享卡片。
- `AI_PERSONA_RESEARCH_DATABASE_URL` 使用正式库的应用账号，`AI_PERSONA_RESEARCH_EXPORT_DATABASE_URL` 使用同库的独立只读账号。两条连接均需 `sslmode=verify-full`，并配置可信 CA。测试库与正式库使用独立数据库和凭据。实际私网、TLS、角色权限和 CA 必须在目标环境验证。
- `AI_PERSONA_RESULT_KEY` 为 32 字节随机密钥，以 64 位十六进制配置。正式导出另需两个独立随机秘密 `AI_PERSONA_RESEARCH_EXPORT_TOKEN` 和 `AI_PERSONA_EXPORT_PROXY_KEY`，均至少 32 字符。密钥只在受限的服务端配置中保存。轮换结果密钥会使旧结果凭证失效。
- 用独立的 DDL 账号设置 `AI_PERSONA_RESEARCH_MIGRATION_DATABASE_URL`，通过生产进程外的受控环境执行 `node scripts/migrate.mjs --research`。确认连接目标后再迁移。运行时应用账号只需表的 INSERT 与必要 SELECT，导出账号只需 SELECT。按需撤销额外默认授权，确认账号无建表、改表或删除权限。云端配置自动备份并演练恢复。

## 自管 CVM 的代理与运维

Next.js 只监听本机，Nginx 提供 HTTPS。正式导出位置只允许受控网络访问，并由 Nginx 覆盖 `X-AI-Persona-Export-Proxy`，向上游注入代理密钥。其他代理路径不得接受客户端传入的同名头。管理员还需在请求的 Authorization 头提供独立 Bearer 令牌。审计记录时间、来源模式和响应状态，当前共享令牌无法识别具体管理员。日志禁止记录请求体、凭据和 Cookie。

提交与导出的应用限流分别为每进程每分钟 90 次和 12 次，所有来源共用窗口。它无需采集 IP，重启会清空计数，多进程间不共享，也无法阻止匿名用户使用新标识重复作答。公网入口需再配置代理层请求体限制（8 KiB）、读超时和限流，并验证校园共享网络的通过率。若研究要求一人一份，需由研究团队另行确认招募或一次性凭证方案。

正式开放前在独立验证库跑完同意、保存、重试、结果访问和导出检查。现有本地模拟数据不得作为正式数据导入。

## CloudBase 云托管部署

### 控制台参数

| 项目 | 配置 |
|---|---|
| 环境、服务 | `ai-persona-dev`、`ai-persona-web` |
| 服务类型 | 支持 Dockerfile 的容器型云托管 |
| 来源 | GitHub 私有仓库 `tj-xin/ai-persona-assessment`，分支 `main` |
| 构建上下文／目标目录 | `website`，相对于仓库根目录 |
| Dockerfile 名称 | `Dockerfile`，相对于目标目录 |
| 服务端口 | `3000`，容器监听 `0.0.0.0` |
| ENTRYPOINT、CMD | 保持默认，使用镜像的 `node server.js` |
| 首次运行变量 | 镜像已设 `NODE_ENV=production`、`HOSTNAME=0.0.0.0`、`PORT=3000`。可选 `AI_PERSONA_PUBLIC_URL`，只填确认可公开的 HTTPS 地址。 |
| 正式采集开关 | 留空 `AI_PERSONA_COLLECTION_MODE`，不填同意批准开关、研究连接或导出凭据。本地开发变量不导入云端。 |

先确认仓库的自动部署触发器已关闭，再由负责人提交并推送部署文件。在控制台选择现有环境和目标服务，授权读取所需仓库，按表填写并复核，等明确授权后才触发部署。若服务尚不存在，由负责人在获准时创建。参考 [CloudBase 部署方式](https://docs.cloudbase.net/run/deploy/deploy/introduce) 和 [Dockerfile 构建](https://docs.cloudbase.net/run/develop/builds/dockerfile)。

镜像以 Node.js 24 和锁定的 pnpm 版本构建，运行阶段只保留 Next.js standalone 产物、静态资源和 `public`。Docker 构建上下文使用白名单，排除 `.env.local`、本地缓存、测试与迁移脚本、Git 元数据及研究数据。构建和容器入口均不连接数据库或执行迁移。可在有 Docker 的机器从仓库根目录运行 `docker build --platform linux/amd64 -t ai-persona-web:local website`，再运行 `docker run --rm -p 127.0.0.1:3000:3000 ai-persona-web:local`。

### PostgreSQL 与迁移

首版关闭采集时无需连接 PostgreSQL，也无需预先建表。待另行批准进行隔离数据库验收时，从 CloudBase PostgreSQL 控制台确认私网连接地址、网络可达性、直连或连接池方式及证书要求。使用 PostgreSQL 协议和现有 `pg` 驱动。正式应用和导出仍要求独立账号、同库且 `sslmode=verify-full`。若服务方 CA 不在 Node 信任库中，通过受控方式提供 CA 文件，并用连接串的 `sslrootcert` 指向容器可读的绝对路径。使用证书匹配的主机名，实际验证信任链和主机名校验。无法满足时保持采集关闭。[CloudBase PostgreSQL 连接方式](https://docs.cloudbase.net/database/postgresql/connecting-to-postgresql) · [node-postgres SSL](https://node-postgres.com/features/ssl)

应用池和导出池各最多 5 条连接，均按需创建。未来正式运行时按 **每实例最多 10 条连接 × 最大实例数** 估算峰值，并为迁移、维护和灰度期间的旧实例留余量。先验证事务及导出只读会话选项与选定端点兼容，再决定是否经过平台连接池。CloudBase 多实例间的应用限流计数互不共享。正式开放前需另行落实统一的请求防护，以及能覆盖代理凭据并限制访问来源的管理员出口。平台的默认公网入口本身不能替代这项配置。

迁移在具有数据库网络访问权限的受控工作环境执行。使用与发布版本一致的源码，从 `website/` 安装锁定依赖，由安全渠道注入独立 DDL 凭据 `AI_PERSONA_RESEARCH_MIGRATION_DATABASE_URL`，复核数据库目标并执行 `node scripts/migrate.mjs --research`。核对 `schema_migrations` 中的 `001_submissions` 和 `002_submission_consent`。迁移凭据只提供给该操作，镜像构建、Web 服务和启动配置均无需持有它。

### 发布后检查与回滚

1. 确认实例健康、实际端口为 3000。使用 HTTPS 验证首页、`/_next/static/` 资源、桌面及手机粒子展示。
2. 在采集关闭时，核对 `/assessment` 显示暂未开放，`POST /api/submissions` 返回 403，结果页与管理员导出返回 404。确认日志没有答卷、连接串、令牌或 Cookie。
3. 保存本次发布提交哈希和版本号。后续版本验证失败时，在服务版本管理或流量设置中将流量切回上一个已验证且采集关闭的版本，并重复上述检查。首版若无可回退版本，暂停公开访问，修复后再发布。应用版本回退无需撤销此次新增字段或清空数据库。[CloudBase 灰度发布与回退](https://docs.cloudbase.net/run/deploy/deploy/gray-release)
