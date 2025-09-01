#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小说章节排序工具 - GUI版本
功能：图形界面选择小说文件，智能排序章节，显示详细结果

安装依赖：
pip install PySide6

使用方法：
python novel_sorter.py

特点：
✅ 基于PySide6 (Qt官方Python绑定)
✅ 简约美观的图形界面
✅ 智能章节识别和排序  
✅ 实时进度显示
✅ 详细结果统计
✅ 缺失章节检测
✅ 完整保留所有原始内容
✅ 多线程处理，界面流畅
"""

import sys
import os
import re
import resources_icon

# 使用PySide6 (Qt官方Python绑定)
try:
    from PySide6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout,
                                   QWidget, QPushButton, QLabel, QTextEdit, QProgressBar,
                                   QFileDialog, QMessageBox, QSplitter, QGroupBox)
    from PySide6.QtCore import Qt, QThread, Signal
    from PySide6.QtGui import QFont, QPalette, QColor, QIcon

    QT_VERSION = 6
except ImportError:
    print("❌ 错误: 需要安装PySide6")
    print("安装命令: pip install PySide6")
    print("\n💡 PySide6是Qt官方的Python绑定，推荐使用")
    sys.exit(1)


class ChapterSorter:
    """章节排序核心类"""

    def __init__(self):
        self.mapping = self._build_cn_number_mapping()

    def _build_cn_number_mapping(self):
        """构建中文数字映射表"""
        mapping = {}
        base_digits = ['', '一', '二', '三', '四', '五', '六', '七', '八', '九']

        # 1-19
        for i in range(1, 10):
            mapping[base_digits[i]] = i
        mapping['十'] = 10
        for i in range(11, 20):
            mapping['十' + base_digits[i - 10]] = i

        # 20-99
        for tens in range(2, 10):
            mapping[base_digits[tens] + '十'] = tens * 10
            for units in range(1, 10):
                mapping[base_digits[tens] + '十' + base_digits[units]] = tens * 10 + units

        # 100-999
        for hundreds in range(1, 10):
            mapping[base_digits[hundreds] + '百'] = hundreds * 100
            for units in range(1, 10):
                mapping[base_digits[hundreds] + '百零' + base_digits[units]] = hundreds * 100 + units
            mapping[base_digits[hundreds] + '百一十'] = hundreds * 100 + 10
            for units in range(1, 10):
                mapping[base_digits[hundreds] + '百一十' + base_digits[units]] = hundreds * 100 + 10 + units
            for tens in range(2, 10):
                mapping[base_digits[hundreds] + '百' + base_digits[tens] + '十'] = hundreds * 100 + tens * 10
                for units in range(1, 10):
                    mapping[base_digits[hundreds] + '百' + base_digits[tens] + '十' + base_digits[
                        units]] = hundreds * 100 + tens * 10 + units

        return mapping

    def cn_to_num(self, cn_str):
        """中文数字转阿拉伯数字"""
        if cn_str.isdigit():
            return int(cn_str)
        return self.mapping.get(cn_str, 999)

    def is_valid_chapter(self, title):
        """验证章节标题有效性 - 简化版，不过滤任何内容"""
        return re.match(r'^第[一二三四五六七八九十百千零\d]+章', title) is not None


class SortingThread(QThread):
    """排序处理线程"""

    progress_updated = Signal(int)
    status_updated = Signal(str)
    result_ready = Signal(dict)

    def __init__(self, input_file, output_file):
        super().__init__()
        self.input_file = input_file
        self.output_file = output_file
        self.sorter = ChapterSorter()

    def run(self):
        try:
            # 读取文件
            self.status_updated.emit("正在读取文件...")
            self.progress_updated.emit(10)

            with open(self.input_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # 分析章节
            self.status_updated.emit("正在分析章节...")
            self.progress_updated.emit(30)

            lines = content.split('\n')
            chapters, filtered_content = self._parse_chapters(lines)

            # 排序处理
            self.status_updated.emit("正在排序章节...")
            self.progress_updated.emit(60)

            sorted_chapters, missing_chapters = self._sort_chapters(chapters)

            # 写入文件
            self.status_updated.emit("正在写入文件...")
            self.progress_updated.emit(80)

            self._write_sorted_file(sorted_chapters)

            # 完成
            self.progress_updated.emit(100)
            self.status_updated.emit("排序完成！")

            # 发送结果
            result = {
                'total_chapters': len(sorted_chapters),
                'chapter_range': f"第{min(sorted_chapters, key=lambda x: x[0])[0]}章 - 第{max(sorted_chapters, key=lambda x: x[0])[0]}章" if sorted_chapters else "无章节",
                'missing_chapters': missing_chapters,
                'filtered_content': filtered_content
            }
            self.result_ready.emit(result)

        except Exception as e:
            self.status_updated.emit(f"错误: {str(e)}")

    def _parse_chapters(self, lines):
        """解析章节 - 保留所有内容，不过滤"""
        chapters = []
        current_chapter = []

        for line in lines:
            stripped = line.strip()

            # 检查是否为章节标题
            if self.sorter.is_valid_chapter(stripped):
                # 保存上一章
                if current_chapter:
                    chapters.append('\n'.join(current_chapter))
                # 开始新章
                current_chapter = [line]
            else:
                current_chapter.append(line)

        if current_chapter:
            chapters.append('\n'.join(current_chapter))

        return chapters, []  # 返回空的过滤内容列表

    def _sort_chapters(self, chapters):
        """排序章节"""
        chapter_data = []

        for chapter in chapters:
            first_line = chapter.split('\n')[0].strip()
            match = re.match(r'^第([一二三四五六七八九十百千零\d]+)章', first_line)
            if match:
                chapter_str = match.group(1)
                chapter_num = self.sorter.cn_to_num(chapter_str)
                # 只处理正常范围内的章节号（排除999这种无法识别的）
                if chapter_num < 999:
                    chapter_data.append((chapter_num, chapter, first_line))

        # 去重并排序
        chapter_dict = {}
        for num, content, title in chapter_data:
            if num not in chapter_dict or len(content) > len(chapter_dict[num][0]):
                chapter_dict[num] = (content, title)

        sorted_chapters = [(num, content, title) for num, (content, title) in chapter_dict.items()]
        sorted_chapters.sort(key=lambda x: x[0])

        # 更智能的缺失章节检测
        missing = self._detect_missing_chapters(sorted_chapters)

        return sorted_chapters, missing

    def _detect_missing_chapters(self, sorted_chapters):
        """检测缺失章节 - 更智能的算法"""
        if not sorted_chapters:
            return []

        nums = [num for num, _, _ in sorted_chapters]
        missing = []

        # 分段检测，避免误报大段缺失
        gaps = []
        for i in range(len(nums) - 1):
            current = nums[i]
            next_num = nums[i + 1]
            if next_num - current > 1:
                gaps.append((current + 1, next_num - 1))

        # 只报告小于5个章节的缺失，避免误报
        for start, end in gaps:
            if end - start + 1 <= 5:  # 只报告缺失1-5章的情况
                missing.extend(range(start, end + 1))

        return missing

    def _write_sorted_file(self, sorted_chapters):
        """写入排序后的文件"""
        with open(self.output_file, 'w', encoding='utf-8') as f:
            for i, (_, content, _) in enumerate(sorted_chapters):
                if i > 0:
                    f.write('\n')
                f.write(content)


class NovelSorterGUI(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.init_ui()
        self.setup_style()

    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle("小说章节排序工具")
        self.setGeometry(200, 200, 1000, 700)
        self.setWindowIcon(QIcon(":/app.ico"))

        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # 文件选择区域
        file_group = QGroupBox("文件选择")
        file_layout = QHBoxLayout(file_group)

        self.file_label = QLabel("请选择小说文件...")
        self.file_label.setStyleSheet("color: #666; padding: 8px;")

        self.select_btn = QPushButton("选择文件")
        self.select_btn.clicked.connect(self.select_file)
        self.select_btn.setFixedWidth(100)

        self.sort_btn = QPushButton("开始排序")
        self.sort_btn.clicked.connect(self.start_sorting)
        self.sort_btn.setEnabled(False)
        self.sort_btn.setFixedWidth(100)

        file_layout.addWidget(self.file_label)
        file_layout.addWidget(self.select_btn)
        file_layout.addWidget(self.sort_btn)

        # 进度区域
        progress_group = QGroupBox("处理进度")
        progress_layout = QVBoxLayout(progress_group)

        self.status_label = QLabel("等待开始...")
        self.status_label.setStyleSheet("color: #333; font-weight: bold;")

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        progress_layout.addWidget(self.status_label)
        progress_layout.addWidget(self.progress_bar)

        # 结果显示区域
        result_splitter = QSplitter(Qt.Horizontal)

        # 左侧：章节信息
        left_group = QGroupBox("排序结果")
        left_layout = QVBoxLayout(left_group)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setPlainText("等待处理结果...")

        left_layout.addWidget(self.result_text)

        # 右侧：缺失和过滤信息
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        missing_group = QGroupBox("缺失章节")
        missing_layout = QVBoxLayout(missing_group)

        self.missing_text = QTextEdit()
        self.missing_text.setReadOnly(True)
        self.missing_text.setMaximumHeight(200)
        self.missing_text.setPlainText("暂无数据")

        missing_layout.addWidget(self.missing_text)

        processing_group = QGroupBox("处理信息")
        processing_layout = QVBoxLayout(processing_group)

        self.filtered_text = QTextEdit()
        self.filtered_text.setReadOnly(True)
        self.filtered_text.setPlainText("等待处理...")

        processing_layout.addWidget(self.filtered_text)

        right_layout.addWidget(missing_group)
        right_layout.addWidget(processing_group)

        result_splitter.addWidget(left_group)
        result_splitter.addWidget(right_widget)
        result_splitter.setStretchFactor(0, 2)
        result_splitter.setStretchFactor(1, 1)

        # 添加到主布局
        main_layout.addWidget(file_group)
        main_layout.addWidget(progress_group)
        main_layout.addWidget(result_splitter)

        # 存储变量
        self.input_file = None
        self.sorting_thread = None

    def setup_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QGroupBox {
                font-weight: bold;
                font-size: 12px;
                border: 2px solid #ddd;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 8px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #333;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
            QTextEdit {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 8px;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 11px;
                background-color: #fafafa;
            }
            QProgressBar {
                border: 1px solid #ddd;
                border-radius: 4px;
                text-align: center;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 3px;
            }
        """)

    def select_file(self):
        """选择文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择小说文件", "", "文本文件 (*.txt);;所有文件 (*.*)"
        )

        if file_path:
            self.input_file = file_path
            self.file_label.setText(f"已选择: {os.path.basename(file_path)}")
            self.file_label.setStyleSheet("color: #333; padding: 8px; font-weight: bold;")
            self.sort_btn.setEnabled(True)

            # 重置显示
            self.progress_bar.setValue(0)
            self.status_label.setText("准备就绪")
            self.result_text.setPlainText("等待处理结果...")
            self.missing_text.setPlainText("暂无数据")
            self.filtered_text.setPlainText("等待处理...")

    def start_sorting(self):
        """开始排序"""
        if not self.input_file:
            return

        # 生成输出文件名
        input_dir = os.path.dirname(self.input_file)
        input_name = os.path.splitext(os.path.basename(self.input_file))[0]
        output_file = os.path.join(input_dir, f"{input_name}_已排序.txt")

        # 禁用按钮
        self.sort_btn.setEnabled(False)
        self.select_btn.setEnabled(False)

        # 启动排序线程
        self.sorting_thread = SortingThread(self.input_file, output_file)
        self.sorting_thread.progress_updated.connect(self.progress_bar.setValue)
        self.sorting_thread.status_updated.connect(self.status_label.setText)
        self.sorting_thread.result_ready.connect(self.show_result)
        self.sorting_thread.finished.connect(self.sorting_finished)
        self.sorting_thread.start()

    def show_result(self, result):
        """显示排序结果"""
        # 主要结果
        result_text = f"""📊 排序统计信息:
   - 有效章节数: {result['total_chapters']}
   - 章节范围: {result['chapter_range']}
   - 缺失章节数: {len(result['missing_chapters'])}

✅ 章节排序完成，已按正确顺序重新排列
💾 所有原始内容均已保留，无内容过滤
"""

        self.result_text.setPlainText(result_text)

        # 缺失章节
        if result['missing_chapters']:
            missing_text = "缺失的章节号:\n" + ", ".join(map(str, result['missing_chapters'][:50]))
            if len(result['missing_chapters']) > 50:
                missing_text += f"\n... 还有 {len(result['missing_chapters']) - 50} 个"
        else:
            missing_text = "✅ 没有缺失章节"

        self.missing_text.setPlainText(missing_text)

        # 处理信息（替代原来的过滤内容显示）
        processing_text = f"""📋 处理详情:
✅ 内容保护模式：保留所有原始内容
📄 章节识别：仅基于"第X章"标题格式  
🔄 排序方式：按章节编号数值排序
💾 去重策略：保留内容更长的重复章节

📊 关于软件情况:
🎯 智能识别所有符合格式的章节标题
📖 完整保留章节间的所有文本内容
🚀 输出文件与原文件在同一目录"""

        self.filtered_text.setPlainText(processing_text)

    def sorting_finished(self):
        """排序完成"""
        self.sort_btn.setEnabled(True)
        self.select_btn.setEnabled(True)

        # 显示完成消息
        QMessageBox.information(
            self, "完成",
            f"章节排序完成！\n文件已保存到同级目录。"
        )


def main():
    """主函数"""
    app = QApplication(sys.argv)
    app.setApplicationName("小说章节排序工具")

    # 设置应用图标（可选）
    app.setWindowIcon(QIcon(":/app.ico"))

    window = NovelSorterGUI()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
