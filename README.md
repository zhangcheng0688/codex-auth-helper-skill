# Codex 认证助手 · Kimi Skill

将 [Codex 认证助手 Chrome 扩展](https://github.com/zhishile/codex-auth-helper) 的核心能力移植为 Kimi 技能：从已登录的 ChatGPT 会话中一键导出凭证，生成符合 Codex CLI 规范的 `auth.json`，可选直接安装到 `~/.codex/auth.json`。

- 🔒 **纯本地处理**：不上传任何数据，全程在本地完成
- ⚡ **一键生成**：Session JSON → synthetic id_token → 标准 auth.json
- 📦 **可选直装**：`--install` 自动备份并写入 `~/.codex/auth.json`

## 技能结构

```
codex-auth-helper/
├── SKILL.md                        # 技能说明与工作流程
└── scripts/
    └── generate_auth_json.py       # Session JSON → auth.json 转换脚本
```

## 安装

方式一：将 `codex-auth-helper/` 目录复制到 Kimi 技能目录（如 `~/.config/agents/skills/`）。

方式二：下载发布包 `codex-auth-helper.skill`（zip 格式），解压后放入技能目录。

安装后在对话中说「生成 Codex 的 auth.json」即可触发。

## 使用流程

1. 通过浏览器自动化（kimi-webbridge）读取 `https://chatgpt.com/api/auth/session`，或手动粘贴该页面 JSON
2. 脚本生成 `auth.json` 并展示账号、套餐、有效期摘要（不显示凭证内容）
3. 确认后可选 `--install` 直接安装到 `~/.codex/auth.json`（自动备份原文件）

## 脚本单独使用

```bash
python scripts/generate_auth_json.py session.json                 # 输出到 ./auth.json
python scripts/generate_auth_json.py session.json -o out/auth.json
python scripts/generate_auth_json.py --install session.json       # 直接写入 ~/.codex/auth.json
cat session.json | python scripts/generate_auth_json.py -         # 从 stdin 读取
```

## 已知限制

`refresh_token` 使用 ChatGPT 的 sessionToken，并非真正的 OAuth2 refresh_token，Codex 自动刷新可能失败；凭证过期后需重新导出。

## 致谢与协议

转换逻辑移植自 [zhishile/codex-auth-helper](https://github.com/zhishile/codex-auth-helper)（MIT License）。本项目同样以 MIT 协议开源。
