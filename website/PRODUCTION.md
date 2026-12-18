# AI Persona 部署说明

项目使用 Next.js App Router。首页和 /assessment 在构建时预渲染，报告在测评页内生成。刷新会清空本次作答。无需数据库、环境变量或 API。客户端代码包含 SJT 答案键，仅供体验展示。

## 本地验证

在 website 目录使用 Node.js 24 和 pnpm。依次运行以下命令。题库一致性测试需要仓库中的 questionnaire 目录。

    pnpm install --frozen-lockfile
    pnpm lint
    pnpm typecheck
    pnpm test
    pnpm build
    pnpm start

在另一个终端运行以下命令，浏览器测试使用本机 Edge。

    node tests/home-browser.mjs http://127.0.0.1:3000 --production
    node tests/browser.mjs http://127.0.0.1:3000
    node tests/browser.mjs http://127.0.0.1:3000 --desktop --attention-fail

## Vercel

使用 Hobby 团队连接私有仓库 tj-xin/ai-persona-assessment，生产分支 main，Root Directory 设为 website，框架选 Next.js，Node.js 24，安装、构建和输出目录保留默认设置。不要配置环境变量或启用根目录外的源文件。使用默认 HTTPS 域名替换以上测试地址复验。
