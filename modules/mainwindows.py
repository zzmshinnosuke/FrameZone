"""
视频分析可视化工具主程序
"""
import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, 
                             QVBoxLayout, QMenuBar, QStatusBar, QFileDialog, 
                             QMessageBox, QToolBar, QLabel)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence, QIcon
from pathlib import Path

from .video_player import VideoPlayer

class MainWindow(QMainWindow):
    """
    主窗口类
    """
    def __init__(self):
        super().__init__()
        self.gt_annotations = []
        self.predictions = []
        self.video_duration = 0.0
        
        self.init_ui()
        self.create_menus()
        self.create_toolbar()
        self.create_status_bar()
        
        # 键盘快捷键
        self.setup_shortcuts()
        
    def init_ui(self):
        """
        初始化用户界面
        """
        self.setWindowTitle("帧界")
        self.setGeometry(100, 100, 1360, 900)
        self.setMinimumSize(960, 700)
        
        # 创建中央小部件
        central_widget = QWidget()
        central_widget.setObjectName("centralWidget")
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(16, 14, 16, 14)
        main_layout.setSpacing(12)

        self.video_player = VideoPlayer()
        main_layout.addWidget(self.video_player, 1)
        
    def create_menus(self):
        """
        创建菜单栏
        """
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件(&F)')
        
        # 打开视频
        open_video_action = QAction('打开视频(&V)', self)
        open_video_action.setShortcut(QKeySequence.StandardKey.Open)
        open_video_action.setStatusTip('打开视频文件')
        open_video_action.triggered.connect(self.open_video)
        file_menu.addAction(open_video_action)
        
        file_menu.addSeparator()
        
        
        # 退出
        exit_action = QAction('退出(&X)', self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.setStatusTip('退出应用程序')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 播放菜单
        play_menu = menubar.addMenu('播放(&P)')
        
        # 播放/暂停
        play_pause_action = QAction('播放/暂停(&P)', self)
        play_pause_action.setShortcut(Qt.Key.Key_Space)
        play_pause_action.setStatusTip('播放或暂停视频')
        play_pause_action.triggered.connect(self.video_player.toggle_play)
        play_menu.addAction(play_pause_action)
        
        # 停止
        stop_action = QAction('停止(&S)', self)
        stop_action.setShortcut('Ctrl+S')
        stop_action.setStatusTip('停止播放')
        stop_action.triggered.connect(self.video_player.stop)
        play_menu.addAction(stop_action)
        
        play_menu.addSeparator()
        
        # 快进/快退
        forward_action = QAction('快进(&F)', self)
        forward_action.setShortcut(Qt.Key.Key_Right)
        forward_action.setStatusTip('快进5秒')
        forward_action.triggered.connect(self.seek_forward)
        play_menu.addAction(forward_action)
        
        backward_action = QAction('快退(&B)', self)
        backward_action.setShortcut(Qt.Key.Key_Left)
        backward_action.setStatusTip('快退5秒')
        backward_action.triggered.connect(self.seek_backward)
        play_menu.addAction(backward_action)
        
        play_menu.addSeparator()
        
        # 逐帧控制
        step_forward_action = QAction('前进帧(&>)', self)
        step_forward_action.setShortcut(Qt.Key.Key_Period)
        step_forward_action.setStatusTip('前进指定步长的帧数')
        step_forward_action.triggered.connect(self.video_player.step_forward)
        play_menu.addAction(step_forward_action)
        
        step_backward_action = QAction('后退帧(&<)', self)
        step_backward_action.setShortcut(Qt.Key.Key_Comma)
        step_backward_action.setStatusTip('后退指定步长的帧数')
        step_backward_action.triggered.connect(self.video_player.step_backward)
        play_menu.addAction(step_backward_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助(&H)')
        
        about_action = QAction('关于(&A)', self)
        about_action.setStatusTip('关于此应用程序')
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_toolbar(self):
        """
        创建工具栏
        """
        toolbar = QToolBar("主工具栏")
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.addToolBar(toolbar)
        
        toolbar.addAction("打开视频", self.open_video)
    
    def create_status_bar(self):
        """
        创建状态栏
        """
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # 添加状态标签
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)
        
        # 添加视频信息标签
        self.video_info_label = QLabel("")
        self.status_bar.addPermanentWidget(self.video_info_label)
    
    
    def setup_shortcuts(self):
        """
        设置键盘快捷键
        """
        # 播放/暂停
        self.video_player.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    
    def open_video(self):
        """
        打开视频文件
        """
        file_dialog = QFileDialog()
        video_path, _ = file_dialog.getOpenFileName(
            self,
            "打开视频文件",
            "",
            "视频文件 (*.mp4 *.avi *.mov *.mkv *.wmv *.flv);;所有文件 (*)"
        )
        
        if video_path:
            if self.video_player.load_video(video_path):
                self.status_label.setText(f"已加载视频: {Path(video_path).name}")
                self.update_video_info()
            else:
                QMessageBox.critical(self, "错误", "无法加载视频文件")
    
    def update_video_info(self):
        """
        更新视频信息显示
        """
        duration = self.video_player.get_duration()
        fps = self.video_player.fps
        total_frames = self.video_player.total_frames
        
        if duration > 0:
            minutes = int(duration // 60)
            seconds = int(duration % 60)
            info_text = f"时长: {minutes:02d}:{seconds:02d} | FPS: {fps:.1f} | 帧数: {total_frames}"
            self.video_info_label.setText(info_text)
    
    def seek_to_time(self, time: float):
        """
        跳转到指定时间
        """
        self.video_player.seek_to_time(time)
    
    def seek_forward(self):
        """
        快进5秒
        """
        current_time = self.video_player.get_current_time()
        new_time = min(current_time + 5.0, self.video_player.get_duration())
        self.video_player.seek_to_time(new_time)
    
    def seek_backward(self):
        """
        快退5秒
        """
        current_time = self.video_player.get_current_time()
        new_time = max(current_time - 5.0, 0.0)
        self.video_player.seek_to_time(new_time)
    
    def show_about(self):
        """
        显示关于对话框
        """
        about_text = """
        <h3>视频分析可视化工具</h3>
        <p>版本: 1.0</p>
        <p>此工具用于可视化视频分析中的Ground Truth和模型预测结果对比。</p>
        <p>支持滑动窗口推理结果的实时显示。</p>
        <p><b>功能特点:</b></p>
        <ul>
        <li>视频播放和控制（支持逐帧控制）</li>
        <li>实时显示GT vs Top-5预测对比</li>
        <li>可交互的时间轴</li>
        <li>类别过滤</li>
        <li>键盘快捷键支持</li>
        <li>精确的帧级别控制</li>
        </ul>
        """
        QMessageBox.about(self, "关于", about_text)
    
    def keyPressEvent(self, event):
        """
        键盘事件处理
        """
        key = event.key()
        
        if key == Qt.Key.Key_Space:
            self.video_player.toggle_play()
        elif key == Qt.Key.Key_Left:
            self.seek_backward()
        elif key == Qt.Key.Key_Right:
            self.seek_forward()
        elif key == Qt.Key.Key_Comma:
            # 后退帧
            self.video_player.step_backward()
        elif key == Qt.Key.Key_Period:
            # 前进帧
            self.video_player.step_forward()
        else:
            super().keyPressEvent(event)
    
    def closeEvent(self, event):
        """
        窗口关闭事件
        """
        # 确保视频播放器正确关闭
        if hasattr(self.video_player, 'video_capture') and self.video_player.video_capture:
            self.video_player.video_capture.release()
        event.accept()

def main():
    """
    主函数
    """
    app = QApplication(sys.argv)
    app.setApplicationName("帧界")
    app.setApplicationVersion("1.0")
    
    # 设置应用样式
    app.setStyleSheet("""
        QMainWindow {
            background-color: #181a1d;
        }
        QWidget#centralWidget {
            background-color: #202327;
            color: #e2e6eb;
        }
        QFrame#controlsFrame {
            background-color: #282c31;
            border-top: 1px solid #383d43;
        }
        QLabel {
            color: #d7dce2;
        }
        QGroupBox {
            font-weight: bold;
            border: 1px solid #454b53;
            border-radius: 5px;
            margin-top: 1ex;
            padding-top: 10px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
        }
        QPushButton {
            background-color: #363c44;
            color: #edf0f3;
            border: 1px solid #4b535d;
            border-radius: 3px;
            padding: 3px 8px;
            min-width: 0;
        }
        QPushButton:disabled {
            color: #858b92;
            background-color: #2b2f34;
        }
        QPushButton:hover {
            background-color: #454d57;
        }
        QPushButton:pressed {
            background-color: #2b3036;
        }
        QToolBar, QStatusBar, QMenuBar {
            background-color: #23272b;
            color: #e2e6eb;
        }
        QMenuBar::item:selected, QToolButton:hover {
            background-color: #363c44;
        }
        QMenu {
            background-color: #282c31;
            color: #e2e6eb;
            border: 1px solid #454b53;
        }
        QMenu::item:selected {
            background-color: #3b4652;
        }
        QToolButton {
            color: #e2e6eb;
            border-radius: 3px;
            padding: 4px 7px;
        }
        QSpinBox {
            color: #e2e6eb;
            background-color: #30353b;
            border: 1px solid #4b535d;
            border-radius: 3px;
            padding: 2px 4px;
        }
        QComboBox {
            color: #e2e6eb;
            background-color: #30353b;
            border: 1px solid #4b535d;
            border-radius: 3px;
            padding: 2px 6px;
        }
        QComboBox QAbstractItemView {
            color: #e2e6eb;
            background-color: #282c31;
            selection-background-color: #3b4652;
            selection-color: #ffffff;
        }
        QSlider::groove:horizontal {
            height: 4px;
            background-color: #454b53;
            border-radius: 2px;
        }
        QSlider::handle:horizontal {
            width: 12px;
            margin: -4px 0;
            background-color: #53a6f5;
            border-radius: 6px;
        }
        QSlider::sub-page:horizontal {
            background-color: #53a6f5;
            border-radius: 2px;
        }
    """)
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用
    sys.exit(app.exec())

if __name__ == "__main__":
    main() 