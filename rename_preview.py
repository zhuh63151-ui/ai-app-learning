# -*- coding: utf-8 -*-
"""
rename_preview.py
功能：预览并实际重命名桌面“脚本测试”文件夹中的 .mp4 和 .jpg 文件。
说明：
1. 执行改名前会先打印完整预览；
2. 若目标新文件名已存在，则跳过该文件并提示，绝不覆盖；
3. 仅执行改名，不删除任何文件。
"""

from pathlib import Path


# ==================== 1. 基本参数配置 ====================
# 获取当前用户的桌面路径（例如：C:\Users\zhuhaojie\Desktop）
DESKTOP_DIR = Path.home() / "Desktop"

# 拼接目标文件夹“脚本测试”的完整路径
TARGET_DIR = DESKTOP_DIR / "脚本测试"

# 需要筛选的扩展名集合（统一写成小写，匹配时忽略原文件扩展名大小写）
ALLOWED_EXTENSIONS = {".mp4", ".jpg"}

# 新文件名的前缀
NEW_NAME_PREFIX = "镜头"


def rename_files() -> None:
    """读取目标文件夹，先打印预览，再执行安全重命名。"""

    # ==================== 2. 检查目标文件夹是否存在 ====================
    # 如果文件夹不存在，或路径对应的不是文件夹，就给出提示并直接结束
    if not TARGET_DIR.exists() or not TARGET_DIR.is_dir():
        print(f"提示：未找到文件夹“{TARGET_DIR}”，请先确认桌面是否存在“脚本测试”文件夹。")
        return

    # ==================== 3. 读取并筛选目标文件 ====================
    # 只读取文件夹下的直接条目（不进入子文件夹），
    # 筛选条件：必须是普通文件（不是子文件夹），且扩展名属于 .mp4 或 .jpg
    matched_files = [
        item
        for item in TARGET_DIR.iterdir()
        if item.is_file() and item.suffix.lower() in ALLOWED_EXTENSIONS
    ]

    # 按文件名排序（忽略大小写），保证每次预览的编号顺序一致
    matched_files.sort(key=lambda path: path.name.lower())

    # 如果没有符合条件的文件，给出提示并结束
    if not matched_files:
        print(f"提示：在“{TARGET_DIR}”中未找到任何 .mp4 或 .jpg 文件。")
        return

    # ==================== 4. 生成重命名计划并先打印预览 ====================
    # 先把“原路径 -> 新路径”的对应关系全部算好，确保预览与实际执行完全一致
    rename_plan: list[tuple[Path, Path]] = []
    for index, file_path in enumerate(matched_files, start=1):
        # :03d 表示至少 3 位数字，不足 3 位前面补 0（超过 999 会自动按实际位数显示）
        # file_path.suffix 会保留文件原本的扩展名（如 .mp4、.jpg 或 .MP4、.JPG）
        new_name = f"{NEW_NAME_PREFIX}_{index:03d}{file_path.suffix}"
        new_path = TARGET_DIR / new_name
        rename_plan.append((file_path, new_path))

    # 改名前先打印完整预览
    print(f"开始预览“{TARGET_DIR}”中的重命名结果（共 {len(rename_plan)} 个文件）：")
    print("-" * 50)
    for file_path, new_path in rename_plan:
        if new_path == file_path:
            print(f"{file_path.name} -> {new_path.name}（名称未变化，将跳过）")
        elif new_path.exists():
            print(f"{file_path.name} -> {new_path.name}（目标已存在，将跳过）")
        else:
            print(f"{file_path.name} -> {new_path.name}")
    print("-" * 50)

    # ==================== 5. 实际执行重命名（跳过已存在目标） ====================
    print("开始执行重命名：")
    renamed_count = 0
    skipped_count = 0

    for file_path, new_path in rename_plan:
        # 如果新旧名称完全相同，无需操作，直接跳过
        if new_path == file_path:
            print(f"跳过：{file_path.name}（新名称与原名称相同）")
            skipped_count += 1
            continue

        # 如果目标新文件名已存在，跳过并提示，避免覆盖已有文件
        if new_path.exists():
            print(f"跳过：{file_path.name} -> {new_path.name}（目标文件已存在，未覆盖）")
            skipped_count += 1
            continue

        try:
            # 仅重命名文件，不删除任何文件
            file_path.rename(new_path)
            print(f"成功：{file_path.name} -> {new_path.name}")
            renamed_count += 1
        except FileExistsError:
            # 再次兜底防止并发等情况导致覆盖
            print(f"跳过：{file_path.name} -> {new_path.name}（目标文件已存在，未覆盖）")
            skipped_count += 1
        except OSError as exc:
            print(f"跳过：{file_path.name} -> {new_path.name}（重命名失败：{exc}）")
            skipped_count += 1

    print("-" * 50)
    print(f"执行完成：成功重命名 {renamed_count} 个，跳过 {skipped_count} 个，未删除任何文件。")


# ==================== 6. 脚本入口 ====================
# 只有直接运行本脚本时，才会调用 rename_files() 函数
if __name__ == "__main__":
    rename_files()
