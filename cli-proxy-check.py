"""用原生 Claude Code 和两个回环端口做免登录演练，需要已有 Python 3.8+。
由 Agent 核实二进制和 --bare 等参数后运行。受组织策略强制指定网关或无法确认隔离条件时跳过。
"""

import argparse
import errno
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


class LocalHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # 不保存请求头、正文、地址或凭据。

    def do_POST(self):
        server = self.server
        target = urlsplit(self.path)
        if self.headers.get("x-api-key") != server.test_key:
            self.send_error(404)
            return
        if server.is_origin:
            server.hits += 1
            self.send_error(403)
            return
        if target.path != "/v1/messages" or target.scheme != "http" or target.netloc != server.origin:
            self.send_error(404)
            return
        server.hits += 1
        # 返回本地生成的标记。该服务没有到上游的连接。
        usage = {"input_tokens": 1, "output_tokens": 1}
        msg = dict(type="message", id="msg-local", role="assistant", model="claude-sonnet-4-6",
                   stop_reason=None, stop_sequence=None, content=[], usage=usage)
        events = [
            ("message_start", {"message": msg}),
            ("content_block_start", {"index": 0, "content_block": {"type": "text", "text": ""}}),
            ("content_block_delta", {"index": 0, "delta": {"type": "text_delta", "text": server.marker}}),
            ("content_block_stop", {"index": 0}),
            ("message_delta", {"delta": {"stop_reason": "end_turn", "stop_sequence": None}, "usage": usage}),
            ("message_stop", {}),
        ]
        body = "".join("event: {}\ndata: {}\n\n".format(name, json.dumps(dict(type=name, **data)))
                       for name, data in events).encode("ascii")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@contextmanager
def listener(test_key, port=0, origin=None):
    with ThreadingHTTPServer(("127.0.0.1", port), LocalHandler) as server:
        server.test_key = test_key
        server.is_origin = origin is None
        server.origin = origin
        server.marker = "LOCAL-" + secrets.token_hex(12)
        server.hits = 0
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join()


def run_cli(executable, home, origin, proxy_port, test_key):
    # 只保留启动原生进程所需的系统变量。临时目录同时用作 HOME、配置目录和工作目录。
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "ComSpec", "ProgramFiles",
           "ProgramFiles(x86)", "PROCESSOR_ARCHITECTURE") if k in os.environ}
    env["PATH"] = os.path.join(env["SystemRoot"], "System32") if os.name == "nt" else "/usr/bin:/bin"
    if os.name == "nt":
        bash = Path(env["ProgramFiles"]) / "Git/bin/bash.exe"
        if bash.is_file():
            env["CLAUDE_CODE_GIT_BASH_PATH"] = str(bash)
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "CLAUDE_CONFIG_DIR", "TMPDIR", "TMP", "TEMP"):
        env[key] = home
    proxy = "http://127.0.0.1:{}".format(proxy_port)
    env.update(ANTHROPIC_BASE_URL="http://" + origin, ANTHROPIC_API_KEY=test_key,
               HTTP_PROXY=proxy, HTTPS_PROXY=proxy, NO_PROXY="", DISABLE_AUTOUPDATER="1",
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", API_TIMEOUT_MS="3500",
               CLAUDE_CODE_MAX_RETRIES="0")
    args = [str(executable), "--bare", "--setting-sources", "", "--tools", "", "--strict-mcp-config",
            "--no-session-persistence", "--max-turns", "1", "--model", "claude-sonnet-4-6",
            "-p", "local connectivity check"]
    return subprocess.run(args, cwd=home, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                          encoding="utf-8", errors="replace", timeout=20)


class DirectTestRequest(Exception):
    """带本轮测试标识的请求绕过测试代理到达了回环目标。"""


def check(executable, home):
    test_key = "local-test-" + secrets.token_hex(16)
    with listener(test_key) as trap:
        origin = "127.0.0.1:{}".format(trap.server_port)
        port = 0
        for phase in ("正常", "停止监听", "恢复"):
            if phase == "停止监听":
                # 直接目标始终在线，可观察 CLI 是否改为直接访问。测试代理此时已经关闭。
                with socket.socket() as sock:
                    sock.settimeout(5)
                    if sock.connect_ex(("127.0.0.1", port)) != errno.ECONNREFUSED:
                        raise ValueError("无法确认测试代理端口已拒绝连接。")
                result = run_cli(executable, home, origin, port, test_key)
                diagnostic = (result.stdout + result.stderr).lower()
                unreachable = any(s in diagnostic for s in (
                    "connection refused", "econnrefused", "connection error", "unable to connect"))
                if trap.hits:
                    raise DirectTestRequest("停止监听时，CLI 绕开测试代理访问了本地测试目标。")
                if result.returncode == 0 or not unreachable:
                    raise ValueError("缺少可识别的 CLI 连接错误。")
                print("停止监听：CLI 报连接错误，本地直接目标未收到测试请求。")
                continue
            with listener(test_key, port, origin) as proxy:
                port = proxy.server_port
                result = run_cli(executable, home, origin, port, test_key)
                if trap.hits:
                    raise DirectTestRequest(phase + "阶段，CLI 直接访问了本地测试目标。")
                if result.returncode or not proxy.hits or proxy.marker not in result.stdout:
                    raise ValueError("未同时取得测试代理的请求记录及 CLI 的专属响应。")
                print("{}：测试代理收到 {} 次 CLI 请求，CLI 读到本轮响应。".format(phase, proxy.hits))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("claude", type=Path, help="已核实的原生 Claude Code 可执行文件绝对路径")
    executable = parser.parse_args().claude
    if not executable.is_absolute() or not executable.is_file() or not os.access(executable, os.X_OK):
        parser.error("请提供本机已安装且可执行的原生 CLI 绝对路径。")
    if os.name == "nt" and executable.suffix.lower() != ".exe":
        parser.error("Windows 需要启动器实际调用的 claude.exe。")
    try:
        with executable.open("rb") as src:
            signature = src.read(4)
        # Mach-O 包括 Apple Silicon / Intel 单架构和通用二进制，符号链接会指向实际文件。
        macho = {bytes.fromhex(h) for h in ("feedfacf", "cffaedfe", "cafebabe", "bebafeca",
                                            "cafebabf", "bfbafeca")}
        if os.name == "nt":
            if not signature.startswith(b"MZ"):
                raise ValueError("选中的文件不是 Windows 原生可执行程序。")
        elif sys.platform != "darwin" or signature not in macho:
            raise ValueError("此示例适用于原生 Windows 或 Mac CLI，请先确认本机二进制路径。")
        with tempfile.TemporaryDirectory(prefix="claude-local-probe-") as home:
            check(executable, home)
    except DirectTestRequest as error:
        print("本地模拟观察到绕过测试代理：" + str(error) + " 生产网络仍未验证。", file=sys.stderr)
        return 1
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        reason = "测试 CLI 未在 20 秒内完成。" if isinstance(error, subprocess.TimeoutExpired) else str(error)
        print("本地模拟未验证：" + reason, file=sys.stderr)
        return 2
    print("本地模拟符合预期。生产代理、系统过滤规则和六种真实故障仍需分别验证。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
