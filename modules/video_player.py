"""
视频播放器组件 - 最简单版本，正常速度播放
"""
import cv2
import numpy as np
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QSlider, QFrame, QSpinBox,
                             QGridLayout, QComboBox)
from PyQt6.QtCore import QTimer, pyqtSignal, Qt, QSettings
from PyQt6.QtGui import QPixmap, QImage, QFont
from typing import Optional
import time


class VideoFrame(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._source_pixmap = QPixmap()

    def set_source_pixmap(self, pixmap: QPixmap):
        self._source_pixmap = pixmap
        self._update_scaled_pixmap()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_scaled_pixmap()

    def _update_scaled_pixmap(self):
        if self._source_pixmap.isNull():
            return

        size = self.contentsRect().size()
        if size.isEmpty():
            return

        scaled_pixmap = self._source_pixmap.scaled(
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        super().setPixmap(scaled_pixmap)


class VideoPlayer(QWidget):
    """
    视频播放器组件 - 按照demo项目方式实现
    """
    # 信号定义
    position_changed = pyqtSignal(float)  # 播放位置改变
    duration_changed = pyqtSignal(float)  # 视频时长改变
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.video_path = ""
        self.current_frame = 0
        self.total_frames = 0
        self.fps = 25.0
        self.duration = 0.0
        self.current_time = 0.0
        
        # 播放状态
        self.is_playing = False
        
        # OpenCV视频捕获对象
        self.video_capture = None
        
        # 时间控制 - 按照demo项目方式
        self.last_update_time = 0.0
        self.playback_start_time = 0.0
        self.playback_start_frame = 0
        
        # 播放定时器 - 改为快速循环检查
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_playback)
        self.update_timer.start(1)  # 1ms检查一次，就像demo项目的time.sleep(0.001)
        
        # 进度条状态
        self.slider_pressed = False
        
        # 逐帧步长设置
        self.settings = QSettings("VideoAnalyzer", "Settings")
        self.frame_step = self.settings.value("frame_step", 1, type=int)
        self.playback_speed = self.settings.value(
            "playback_speed", 1.0, type=float
        )
        self.playback_fps = self.settings.value("playback_fps", 0, type=int)
        
        self.init_ui()
        
    def init_ui(self):
        """
        初始化UI
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 视频显示区域
        self.video_frame = VideoFrame()
        self.video_frame.setStyleSheet("""
            QLabel {
                background-color: #000000;
                border: 1px solid #333333;
            }
        """)
        self.video_frame.setMinimumSize(480, 270)
        self.video_frame.setScaledContents(False)
        self.video_frame.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_frame.setText("未加载视频")
        layout.addWidget(self.video_frame)
        
        # 控制面板
        controls_frame = QFrame()
        controls_frame.setObjectName("controlsFrame")
        controls_frame.setFixedHeight(58)
        controls_layout = QVBoxLayout(controls_frame)
        controls_layout.setContentsMargins(8, 2, 8, 3)
        controls_layout.setSpacing(2)
        
        # 进度条
        self.progress_slider = QSlider(Qt.Orientation.Horizontal)
        self.progress_slider.setMinimum(0)
        self.progress_slider.setMaximum(1000)
        self.progress_slider.setValue(0)
        self.progress_slider.setMaximumHeight(18)
        self.progress_slider.sliderPressed.connect(self.on_slider_pressed)
        self.progress_slider.sliderReleased.connect(self.on_slider_released)
        self.progress_slider.valueChanged.connect(self.on_slider_changed)
        controls_layout.addWidget(self.progress_slider)
        
        # 播放控制按钮
        controls_layout_row = QGridLayout()
        controls_layout_row.setContentsMargins(8, 2, 8, 2)
        controls_layout_row.setHorizontalSpacing(8)
        controls_layout_row.setVerticalSpacing(0)
        controls_layout_row.setColumnStretch(0, 1)
        controls_layout_row.setColumnStretch(2, 1)
        
        # 逐帧后退按钮
        self.step_backward_button = QPushButton("◀◀")
        self.step_backward_button.clicked.connect(self.step_backward)
        self.step_backward_button.setFixedWidth(50)
        self.step_backward_button.setFixedHeight(28)
        
        self.play_button = QPushButton("播放")
        self.play_button.clicked.connect(self.toggle_play)
        self.play_button.setFixedWidth(80)
        self.play_button.setFixedHeight(28)
        
        self.stop_button = QPushButton("重播")
        self.stop_button.clicked.connect(self.stop)
        self.stop_button.setFixedWidth(80)
        self.stop_button.setFixedHeight(28)
        
        # 逐帧前进按钮
        self.step_forward_button = QPushButton("▶▶")
        self.step_forward_button.clicked.connect(self.step_forward)
        self.step_forward_button.setFixedWidth(50)
        self.step_forward_button.setFixedHeight(28)

        transport_widget = QWidget()
        transport_layout = QHBoxLayout(transport_widget)
        transport_layout.setContentsMargins(0, 0, 0, 0)
        transport_layout.setSpacing(6)
        transport_layout.addWidget(self.step_backward_button)
        transport_layout.addWidget(self.play_button)
        transport_layout.addWidget(self.stop_button)
        transport_layout.addWidget(self.step_forward_button)
        controls_layout_row.addWidget(
            transport_widget, 0, 1, Qt.AlignmentFlag.AlignCenter
        )

        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setFixedWidth(120)
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        controls_layout_row.addWidget(
            self.time_label, 0, 0, Qt.AlignmentFlag.AlignLeft
        )
        
        # 步长设置
        step_label = QLabel("步长:")
        step_label.setFont(QFont("Arial", 9))
        
        self.step_spinbox = QSpinBox()
        self.step_spinbox.setMinimum(1)
        self.step_spinbox.setMaximum(100)
        self.step_spinbox.setValue(self.frame_step)
        self.step_spinbox.setFixedWidth(80)
        self.step_spinbox.setToolTip("设置逐帧控制的步长")
        self.step_spinbox.valueChanged.connect(self.on_step_changed)

        speed_label = QLabel("倍速:")
        speed_label.setFont(QFont("Arial", 9))
        self.speed_combo = QComboBox()
        for speed in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0):
            self.speed_combo.addItem(f"{speed:g}x", speed)
        speed_index = self.speed_combo.findData(self.playback_speed)
        if speed_index < 0:
            self.playback_speed = 1.0
            speed_index = self.speed_combo.findData(self.playback_speed)
        self.speed_combo.setCurrentIndex(speed_index)
        self.speed_combo.setFixedWidth(76)
        self.speed_combo.setToolTip("设置视频播放速度")
        self.speed_combo.currentIndexChanged.connect(
            self.on_playback_speed_changed
        )

        fps_label = QLabel("FPS:")
        fps_label.setFont(QFont("Arial", 9))
        self.fps_spinbox = QSpinBox()
        self.fps_spinbox.setRange(0, 120)
        self.fps_spinbox.setSpecialValueText("原始")
        self.fps_spinbox.setValue(self.playback_fps)
        self.fps_spinbox.setFixedWidth(72)
        self.fps_spinbox.setToolTip(
            "设置源视频时间轴上的采样帧率；实际显示间隔会随倍速变化；"
            "原始表示按源视频帧率采样"
        )
        self.fps_spinbox.valueChanged.connect(self.on_playback_fps_changed)
        
        # 初始化时更新工具提示
        self.update_step_tooltips()
        
        # 帧数显示
        self.frame_label = QLabel("帧: 0 / 0")
        self.frame_label.setFixedWidth(100)
        self.frame_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.frame_label.setFont(QFont("Arial", 9))

        right_controls = QWidget()
        right_controls_layout = QHBoxLayout(right_controls)
        right_controls_layout.setContentsMargins(0, 0, 0, 0)
        right_controls_layout.setSpacing(6)
        right_controls_layout.addWidget(self.frame_label)
        right_controls_layout.addWidget(step_label)
        right_controls_layout.addWidget(self.step_spinbox)
        right_controls_layout.addWidget(speed_label)
        right_controls_layout.addWidget(self.speed_combo)
        right_controls_layout.addWidget(fps_label)
        right_controls_layout.addWidget(self.fps_spinbox)
        controls_layout_row.addWidget(
            right_controls, 0, 2, Qt.AlignmentFlag.AlignRight
        )

        controls_layout.addLayout(controls_layout_row)
        layout.addWidget(controls_frame)
        
    def load_video(self, video_path: str) -> bool:
        """
        加载视频文件
        """
        try:
            # 关闭之前的视频
            if self.video_capture:
                self.video_capture.release()
            
            # 打开新视频
            self.video_capture = cv2.VideoCapture(video_path)
            if not self.video_capture.isOpened():
                print("无法打开视频文件")
                return False
            
            # 获取视频信息
            self.video_path = video_path
            self.total_frames = int(self.video_capture.get(cv2.CAP_PROP_FRAME_COUNT))
            self.fps = self.video_capture.get(cv2.CAP_PROP_FPS)
            self.duration = self.total_frames / self.fps if self.fps > 0 else 0
            
            if self.fps <= 0:
                self.fps = 25.0
            
            print(f"视频加载成功: {self.total_frames}帧, FPS={self.fps}, 时长={self.duration:.1f}秒")
            
            # 重置状态
            self.current_frame = 0
            self.current_time = 0.0
            self.is_playing = False
            self.play_button.setText("播放")
            
            # 显示第一帧
            self.show_frame(0)
            
            # 发射时长改变信号
            self.duration_changed.emit(self.duration)
            
            return True
            
        except Exception as e:
            print(f"加载视频错误: {e}")
            return False
    
    def show_frame(self, frame_number: int):
        """
        显示指定帧（仅用于初始化）
        """
        self.seek_to_frame(frame_number)
    
    def get_view_interval(self):
        """
        获取采样显示间隔时间（秒）
        """
        sample_fps = self.playback_fps or self.fps
        display_fps = sample_fps * self.playback_speed
        return 1.0 / display_fps
    
    def update_playback(self):
        """
        更新播放状态 - 按照demo项目的update_view方式
        """
        if not self.is_playing or not self.video_capture:
            return
        
        cur_t = time.monotonic()
        
        if cur_t - self.last_update_time < self.get_view_interval():
            return

        elapsed = cur_t - self.playback_start_time
        target_frame = self.playback_start_frame + int(
            elapsed * self.fps * self.playback_speed
        )
        target_frame = min(target_frame, self.total_frames - 1)
        self.last_update_time = cur_t

        if target_frame > self.current_frame:
            self.seek_to_frame(target_frame)
            if target_frame >= self.total_frames - 1:
                self.pause()
    
    def toggle_play(self):
        """
        切换播放/暂停状态
        """
        if self.is_playing:
            self.pause()
        else:
            self.play()
    
    def play(self):
        """
        开始播放
        """
        if not self.video_capture:
            return
        
        self.is_playing = True
        self.play_button.setText("暂停")
        
        # 重置时间 - 按照demo项目方式
        self.reset_playback_clock()
        
        print(f"开始播放，FPS={self.fps}, 预期间隔={self.get_view_interval():.3f}s")
    
    def pause(self):
        """
        暂停播放
        """
        self.is_playing = False
        self.play_button.setText("播放")
        print("暂停播放")
    
    def stop(self):
        """
        停止播放
        """
        self.pause()
        self.show_frame(0)
    
    def seek_to_time(self, time_seconds: float):
        """
        跳转到指定时间
        """
        frame_number = int(time_seconds * self.fps)
        self.seek_to_frame(frame_number)
    
    def seek_to_frame(self, frame_number: int):
        """
        跳转到指定帧
        """
        if not self.video_capture:
            return
        
        frame_number = max(0, min(frame_number, self.total_frames - 1))
        
        # 跳转到指定帧
        self.video_capture.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        
        # 读取并显示该帧
        ret, frame = self.video_capture.read()
        if ret:
            try:
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb_frame.shape
                bytes_per_line = ch * w
                
                # 创建QImage
                qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
                
                # 转换为QPixmap并显示
                pixmap = QPixmap.fromImage(qt_image)
                self.video_frame.set_source_pixmap(pixmap)
                
                # 更新状态
                self.current_frame = frame_number
                self.current_time = frame_number / self.fps
                
                # 更新进度条
                if not self.slider_pressed:
                    progress = int((frame_number / max(1, self.total_frames - 1)) * 1000)
                    self.progress_slider.setValue(progress)
                
                # 更新时间显示
                self.update_time_display()
                
                # 发射位置改变信号
                self.position_changed.emit(self.current_time)
                
            except Exception as e:
                print(f"显示帧错误: {e}")
    
    def step_forward(self):
        """
        前进指定步长的帧数
        """
        if not self.video_capture:
            return
        
        # 暂停播放（如果正在播放）
        was_playing = self.is_playing
        if self.is_playing:
            self.pause()
        
        # 前进指定步长帧数
        new_frame = min(self.current_frame + self.frame_step, self.total_frames - 1)
        self.seek_to_frame(new_frame)
        
        print(f"前进{self.frame_step}帧到帧 {new_frame}")
    
    def step_backward(self):
        """
        后退指定步长的帧数
        """
        if not self.video_capture:
            return
        
        # 暂停播放（如果正在播放）
        was_playing = self.is_playing
        if self.is_playing:
            self.pause()
        
        # 后退指定步长帧数
        new_frame = max(self.current_frame - self.frame_step, 0)
        self.seek_to_frame(new_frame)
        
        print(f"后退{self.frame_step}帧到帧 {new_frame}")
    
    def on_step_changed(self, value):
        """
        步长设置改变事件
        """
        self.frame_step = value
        # 保存设置
        self.settings.setValue("frame_step", value)
        
        # 更新按钮工具提示
        self.update_step_tooltips()
        
        print(f"逐帧步长设置为: {value}")

    def on_playback_speed_changed(self, index):
        self.playback_speed = self.speed_combo.itemData(index)
        self.settings.setValue("playback_speed", self.playback_speed)
        if self.is_playing:
            self.reset_playback_clock()

    def on_playback_fps_changed(self, value):
        self.playback_fps = value
        self.settings.setValue("playback_fps", value)
        if self.is_playing:
            self.reset_playback_clock()

    def reset_playback_clock(self):
        now = time.monotonic()
        self.last_update_time = now
        self.playback_start_time = now
        self.playback_start_frame = self.current_frame
    
    def update_step_tooltips(self):
        """
        更新逐帧控制按钮的工具提示
        """
        self.step_forward_button.setToolTip(f"前进{self.frame_step}帧 (.)")
        self.step_backward_button.setToolTip(f"后退{self.frame_step}帧 (,)")
    
    def save_settings(self):
        """
        保存设置
        """
        self.settings.setValue("frame_step", self.frame_step)
        self.settings.setValue("playback_speed", self.playback_speed)
        self.settings.setValue("playback_fps", self.playback_fps)
    
    def on_slider_pressed(self):
        """
        滑块被按下
        """
        self.slider_pressed = True
        self.was_playing = self.is_playing
        if self.is_playing:
            self.pause()
    
    def on_slider_released(self):
        """
        滑块被释放
        """
        self.slider_pressed = False
        if self.video_capture and self.total_frames > 0:
            frame_number = int(
                (self.progress_slider.value() / 1000.0) * (self.total_frames - 1)
            )
            self.seek_to_frame(frame_number)

        was_playing = getattr(self, "was_playing", False)
        self.was_playing = False
        if was_playing:
            self.play()
    
    def on_slider_changed(self, value):
        """
        滑块值改变
        """
        if not self.video_capture or not self.slider_pressed:
            return
        
        # 计算对应的帧数
        frame_number = int((value / 1000.0) * (self.total_frames - 1))
        self.seek_to_frame(frame_number)
    
    def update_time_display(self):
        """
        更新时间显示
        """
        current_min = int(self.current_time // 60)
        current_sec = int(self.current_time % 60)
        
        total_min = int(self.duration // 60)
        total_sec = int(self.duration % 60)
        
        time_text = f"{current_min:02d}:{current_sec:02d} / {total_min:02d}:{total_sec:02d}"
        self.time_label.setText(time_text)
        
        # 更新帧数显示
        frame_text = f"帧: {self.current_frame} / {self.total_frames}"
        self.frame_label.setText(frame_text)
    
    def get_current_time(self) -> float:
        """
        获取当前播放时间
        """
        return self.current_time
    
    def get_duration(self) -> float:
        """
        获取视频总时长
        """
        return self.duration
    
    def get_frame_step(self) -> int:
        """
        获取当前逐帧步长
        """
        return self.frame_step
    
    def closeEvent(self, event):
        """
        关闭事件
        """
        # 保存设置
        self.save_settings()
        
        # 释放视频资源
        if self.video_capture:
            self.video_capture.release()
        super().closeEvent(event) 