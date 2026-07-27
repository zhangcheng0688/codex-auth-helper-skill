---
name: codex-auth-helper
description: "Codex 认证助手的 Kimi 技能版：从已登录的 ChatGPT 会话中安全导出凭证，一键生成符合 Codex CLI 规范的 auth.json 配置文件（synthetic id_token + access_token + refresh_token + account_id），可选直接安装到 ~/.codex/auth.json。纯本地处理，不上传任何数据。当用户提到“生成 auth.json”“Codex 登录/配置/鉴权”“导出 ChatGPT 会话”“codex auth”“Codex 凭证”“token 过期重新导出”等关键词时触发。"
---

# Codex 认证助手（Skill 版）

将 ChatGPT 登录会话一键转换为 Codex CLI 所需的 `auth.json`。功能与 Codex 认证助手 Chrome 扩展一致，无需安装浏览器插件。

## 安全红线

- **纯本地处理**：全程不调用任何第三方接口；唯一的网络请求是从用户自己的浏览器读取 `chatgpt.com/api/auth/session`。
- **绝不展示凭证**：对话和日志中不要完整打印 accessToken、sessionToken 或生成的 auth.json 内容，只展示邮箱、套餐、有效期等非敏感摘要。
- **提醒用户**：auth.json 是敏感凭证文件，不要分享、不要提交到 git。

## 工作流程

### 第一步：获取 ChatGPT Session JSON

需要拿到 `https://chatgpt.com/api/auth/session` 的返回 JSON（要求用户已在浏览器登录 ChatGPT）。按优先级选择方式：

**方式 A（推荐）：通过用户浏览器自动获取**

调用 `kimi-webbridge` 技能操作用户的真实浏览器：
1. 打开新标签页访问 `https://chatgpt.com/api/auth/session`。
2. 读取页面中的 JSON 内容，原样保存为工作目录下的 `session.json`。
3. 关闭该标签页。
4. 若返回 401/403 或缺少 `accessToken`，提示用户先在浏览器登录 chatgpt.com 后重试。

**方式 B（兜底）：用户手动粘贴**

若浏览器自动化不可用，引导用户：
1. 在已登录 ChatGPT 的浏览器中访问 `https://chatgpt.com/api/auth/session`。
2. 全选复制页面 JSON，粘贴到对话或保存为文件。

收到粘贴内容后直接保存为 `session.json`（注意不要回显完整内容）。

### 第二步：生成 auth.json

```bash
python <技能目录>/scripts/generate_auth_json.py session.json -o auth.json
```

- 输出文件默认放在当前工作目录。
- 脚本输出账号邮箱、订阅计划、有效期等非敏感摘要，将其转述给用户。
- 脚本已完整移植扩展的转换逻辑，直接运行即可，不要手动改写 JSON。

### 第三步：交付 / 安装

- **默认**：告知用户 auth.json 的保存路径，并说明用法——复制到 `~/.codex/auth.json` 后重启 Codex 即可生效。
- **用户明确要求直接安装时**，才追加 `--install` 参数重跑脚本：
  ```bash
  python <技能目录>/scripts/generate_auth_json.py session.json --install -o auth.json
  ```
  该模式会先自动备份已有的 `~/.codex/auth.json` 再覆盖。

### 第四步：清理

流程结束后删除中间的 `session.json`（含明文凭证，不应滞留磁盘）：

```bash
rm -f session.json
```

## 已知限制（如实告知用户）

`refresh_token` 使用的是 ChatGPT 的 sessionToken，并非真正的 OAuth2 refresh_token。Codex 自动刷新 token 可能失败；凭证过期后需要重新运行本技能导出新的 auth.json。脚本会显示有效期，临近过期时提醒用户重新导出。

## 资源

- `scripts/generate_auth_json.py` — Session JSON → auth.json 转换脚本。支持文件/stdin 输入、自定义输出路径、`--install` 直装模式（自动备份原文件）。
