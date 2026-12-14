# 把 Python 桌面程序打包成 .app 应用程序

## 安装PyInstaller  
`pip install pyinstaller`

## 假设你的项目结构如下：
```
MyDesktopApp/
├── main.py
├── requirements.txt
├── config.json
├── assets/
│   └── logo.png
└── modules/
    ├── __init__.py
    └── utils.py
```
## 执行打包：
```
pyinstaller \
    --windowed \
    --name "帧界" \
    --icon=assets/icon.png \
    --onedir \
    main.py
```

参数说明：  
--windowed	启动时不显示终端窗口   
--name	指定应用名称  
--onedir	打包为目录形式  
--onefile	打包为单个可执行文件  

## 如果项目有配置文件和资源文件
例如程序依赖 config.json 和 assets，需要一起打包：
```
pyinstaller \
    --windowed \
    --name "帧界" \
    --onedir \
    --add-data "config.json:." \
    --add-data "assets:assets" \
    main.py
```
注意：macOS 下 --add-data 使用冒号 : 分隔源路径和目标路径。  
代码中可以通过下面的方式获取资源路径：  
```
import os
import sys
def resource_path(relative_path):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)
config_path = resource_path("config.json")
```

# 制作DMG

## 创建 Applications 快捷方式
```
mkdir -p dmg_temp
cp -R dist/帧界.app dmg_temp/
ln -s /Applications dmg_temp/Applications
```
现在 dmg_temp 目录结构是：
```
dmg_temp/
├── MyDesktopApp.app
└── Applications -> /Applications
```
## 制作DMG
```
hdiutil create \
    -volname "帧界" \
    -srcfolder dmg_temp \
    -ov \
    -format UDZO \
    帧界.dmg
```
## 安装
点击后，可以直接将app拖到Applications中