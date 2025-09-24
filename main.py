import sys
import tomllib
from pathlib import Path
from loguru import logger
from package.get_token import get_token
from package.recordings import search_recordings, download_recording_file


BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = Path("recordings")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 从文件读取
with open(BASE_DIR / "config.toml", "rb") as f:
    config_data = tomllib.load(f)
    logs_config = config_data["logs"]

# 移除默认配置
logger.remove()

# 添加控制台输出
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
           "<level>{level: <8}</level> | "
           "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
           "<level>{message}</level>",
    level="DEBUG",
    colorize=True  # 启用颜色
)

# 添加文件输出
logger.add(
    BASE_DIR / "logs" / "app_{time:YYYY-MM-DD}.log",  # 按日期分割日志文件
    rotation="00:00",  # 每天午夜轮转
    retention=logs_config["retention"],  # 默认保留30天
    compression="zip",  # 压缩旧日志
    encoding="utf-8",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} | {message}"
)

def main():
    # 测试获取token
    try:
        token = get_token()
        print(f"Token: {token}")
    except Exception as e:
        logger.error(f"Failed to get token: {e}")

    # 测试搜索录音记录
    try:
        recordings = search_recordings(token=token)
        transaction_id = recordings['Sessions'][1]['transaction_id']
        logger.info(f"Transaction ID: {transaction_id}")
    except Exception as e:
        logger.error(f"Failed to search recordings: {e}")

    # 测试下载录音文件
    try:
        recording_bytes = download_recording_file(token=token, transaction_id=transaction_id)
        output_file = OUTPUT_DIR / f"{transaction_id}.mp4"

        with open(output_file, "wb") as f:
            f.write(recording_bytes)
        logger.info(f"Downloaded recording file for transaction ID: {transaction_id} to {output_file}")
    except Exception as e:
        logger.error(f"Failed to download recording file: {e}")


if __name__ == "__main__":
    main()