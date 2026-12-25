# 导入 Python 标准库（无需安装任何第三方包）
import json          # 用于把字典编码成 JSON 字符串，以及解析接口返回的 JSON
import os            # 用于读取系统环境变量
import sys           # 用于在出错时返回非零退出码
import time          # 用于在触发 429 重试时等待退避时间
import urllib.error  # 用于捕获 HTTP 错误和网络错误
import urllib.request  # 用于构建并发送 HTTP 请求

# 接口地址、模型名称及 429 重试配置
API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
MODEL_NAME = "glm-4-flash-250414"
MAX_RETRIES = 3        # 遇到 429 最多重试 3 次（不含首次请求）
INITIAL_DELAY = 5      # 首次重试等待 5 秒，之后每次翻倍（5、10、20 秒）


def safe_text(text: str, api_key: str) -> str:
    """兜底脱敏函数：防止任何错误信息意外包含 API Key。"""
    if api_key and api_key in text:
        return text.replace(api_key, "***")
    return text


def main() -> None:
    # 1. 从环境变量读取 API Key，避免把密钥写死在代码里
    api_key = os.environ.get("ZHIPU_API_KEY", "").strip()
    if not api_key:
        print("错误：未检测到环境变量 ZHIPU_API_KEY，请先设置后再运行。", file=sys.stderr)
        sys.exit(1)

    # 2. 组装请求体（包含模型名和两条对话消息）
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": '你是一个AI视频分镜助手。只输出JSON，不要输出任何其他文字，不要用代码块包裹。格式：{"场景":"...","镜头":"...","光线":"...","时长":15}',
            },
            {"role": "user", "content": "给便利店门口场景写一句15秒分镜描述，光线自然克制"},
        ],
    }
    # 把字典序列化为 UTF-8 编码的字节流，urllib 发送 POST 数据需要 bytes 类型
    request_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    # 3. 构造 HTTP POST 请求对象和请求头
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    request = urllib.request.Request(
        url=API_URL,
        data=request_body,
        headers=headers,
        method="POST",
    )

    # 4. 发送请求并读取响应（遇到 HTTP 429 时按 5/10/20 秒指数退避最多重试 3 次）
    for attempt in range(MAX_RETRIES + 1):
        try:
            # 使用 with 确保连接正确关闭
            with urllib.request.urlopen(request, timeout=60) as response:
                status_code = response.getcode()
                raw_body = response.read().decode("utf-8", errors="replace")
            break  # 请求成功，跳出重试循环
        except urllib.error.HTTPError as e:
            # 服务端返回了 4xx / 5xx 状态码，读取错误响应体但不打印请求头和 Key
            error_body = e.read().decode("utf-8", errors="replace")
            # 仅对 429 且未用完重试次数时执行自动重试
            if e.code == 429 and attempt < MAX_RETRIES:
                delay = INITIAL_DELAY * (2 ** attempt)
                retry_num = attempt + 1
                print(
                    f"收到 HTTP 429（{safe_text(error_body or e.reason, api_key)}），"
                    f"{delay} 秒后进行第 {retry_num}/{MAX_RETRIES} 次重试..."
                )
                time.sleep(delay)
                continue
            print(f"请求失败，HTTP 状态码：{e.code}", file=sys.stderr)
            print(f"错误信息：{safe_text(error_body or e.reason, api_key)}", file=sys.stderr)
            sys.exit(1)
        except urllib.error.URLError as e:
            # 网络层错误不重试，直接报错退出
            print("请求失败，HTTP 状态码：无（网络连接异常）", file=sys.stderr)
            print(f"错误信息：{safe_text(str(e.reason), api_key)}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            # 其他未预期异常不重试，直接报错退出
            print("请求失败，HTTP 状态码：无（未知异常）", file=sys.stderr)
            print(f"错误信息：{safe_text(str(e), api_key)}", file=sys.stderr)
            sys.exit(1)

    # 5. 解析服务端返回的 JSON 数据
    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError as e:
        print(f"响应解析失败（HTTP 状态码：{status_code}）", file=sys.stderr)
        print(f"错误信息：{safe_text(str(e), api_key)}", file=sys.stderr)
        sys.exit(1)

    # 6. 提取并打印模型回复的正文
    choices = data.get("choices") or []
    if not choices:
        print(f"响应缺少 choices 字段（HTTP 状态码：{status_code}）", file=sys.stderr)
        print(f"错误信息：{safe_text(raw_body, api_key)}", file=sys.stderr)
        sys.exit(1)

    # 6. 提取模型回复并解析结构化 JSON（解析失败时不崩溃，打印原始回复）
    content = choices[0].get("message", {}).get("content", "")
    print("=== 结构化分镜结果 ===")
    try:
        storyboard = json.loads(content)
        if not isinstance(storyboard, dict):
            raise ValueError("返回的 JSON 不是对象格式")
        print(f"场景：{storyboard.get('场景', '')}")
        print(f"镜头：{storyboard.get('镜头', '')}")
        print(f"光线：{storyboard.get('光线', '')}")
        print(f"时长：{storyboard.get('时长', '')}")
    except (json.JSONDecodeError, ValueError) as e:
        print(f"解析失败（{e}），以下为模型原始回复：")
        print(content)

    # 7. 提取并打印 token 用量（usage）
    usage = data.get("usage", {})
    print("\n=== Usage 用量 ===")
    print(json.dumps(usage, ensure_ascii=False, indent=2))


# 仅当直接运行本脚本时执行 main()
if __name__ == "__main__":
    main()
