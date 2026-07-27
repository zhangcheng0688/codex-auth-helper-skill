#!/usr/bin/env python3
"""generate_auth_json.py — 将 ChatGPT Session JSON 转换为 Codex 规范的 auth.json

逻辑移植自 Codex 认证助手 Chrome 扩展（popup.js 的 generateCodexAuthJson），
保持输出结构完全一致。纯本地处理，不发起任何网络请求。

用法：
    python generate_auth_json.py session.json                 # 输出到 ./auth.json
    python generate_auth_json.py session.json -o out/auth.json
    python generate_auth_json.py --install session.json       # 直接写入 ~/.codex/auth.json
    cat session.json | python generate_auth_json.py -         # 从 stdin 读取
"""

import argparse
import base64
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


def b64url(obj) -> str:
    raw = json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("utf-8")


def parse_expires(expires: str | None, iat: int) -> int:
    """解析 session.expires（ISO 8601），失败时默认 30 天有效期。"""
    if not expires:
        return iat + 30 * 24 * 3600
    try:
        dt = datetime.fromisoformat(expires.replace("Z", "+00:00"))
        return int(dt.timestamp())
    except (ValueError, AttributeError):
        return iat + 30 * 24 * 3600


def generate_auth_json(session: dict) -> dict:
    account = session.get("account") or {}
    user = session.get("user") or {}

    account_id = account.get("id") or ""
    email = user.get("email") or ""
    plan_type = account.get("planType") or "free"
    user_id = user.get("id") or ""

    iat = int(datetime.now(timezone.utc).timestamp())
    exp = parse_expires(session.get("expires"), iat)

    # 构建 Synthetic id_token（无签名 JWT）
    jwt_header = {"alg": "none", "typ": "JWT", "cpa_synthetic": True}
    jwt_payload = {
        "iat": iat,
        "exp": exp,
        "https://api.openai.com/auth": {
            "chatgpt_account_id": account_id,
            "chatgpt_plan_type": plan_type,
            "chatgpt_user_id": user_id,
            "user_id": user_id,
        },
        "email": email,
    }
    synthetic_id_token = f"{b64url(jwt_header)}.{b64url(jwt_payload)}.synthetic"

    return {
        "auth_mode": "chatgpt",
        "OPENAI_API_KEY": None,
        "tokens": {
            "id_token": synthetic_id_token,
            "access_token": session.get("accessToken"),
            "refresh_token": session.get("sessionToken") or "placeholder",
            "account_id": account_id,
        },
        "last_refresh": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="ChatGPT Session → Codex auth.json")
    parser.add_argument("session", help="ChatGPT session JSON 文件路径，'-' 表示从 stdin 读取")
    parser.add_argument("-o", "--output", default="auth.json", help="输出路径（默认 ./auth.json）")
    parser.add_argument("--install", action="store_true",
                        help="同时复制到 ~/.codex/auth.json（覆盖现有文件，自动备份原文件）")
    args = parser.parse_args()

    if args.session == "-":
        session = json.load(sys.stdin)
    else:
        session = json.loads(Path(args.session).read_text(encoding="utf-8"))

    if not session.get("accessToken"):
        print("错误：session JSON 中没有 accessToken，请确认已登录 ChatGPT 后重新获取。", file=sys.stderr)
        return 1

    auth = generate_auth_json(session)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(auth, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.install:
        codex_dir = Path.home() / ".codex"
        codex_dir.mkdir(parents=True, exist_ok=True)
        target = codex_dir / "auth.json"
        if target.exists():
            backup = codex_dir / f"auth.json.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            shutil.copy2(target, backup)
            print(f"已备份原文件：{backup}")
        shutil.copy2(out_path, target)
        print(f"已安装到：{target}")

    # 只输出非敏感摘要，绝不打印 token 内容
    user = session.get("user") or {}
    account = session.get("account") or {}
    exp_ts = (json.loads(base64.urlsafe_b64decode(
        auth["tokens"]["id_token"].split(".")[1] + "=="))["exp"])
    exp_str = datetime.fromtimestamp(exp_ts, timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")

    print("✅ auth.json 生成成功")
    print(f"   账号邮箱：{user.get('email') or '未知'}")
    print(f"   订阅计划：{(account.get('planType') or 'free').upper()}")
    print(f"   有效期至：{exp_str}")
    print(f"   输出文件：{out_path.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
