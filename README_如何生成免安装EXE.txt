千川视频工作台｜Windows 免安装 EXE 构建包

重要说明
本压缩包是用于 GitHub 自动构建 Windows EXE 的构建包，不是已经编译好的 EXE。
当前执行环境无法原生编译并验证 Windows 程序，因此不把源码冒充成免安装成品。

如何取得真正的免安装 EXE（只需在 GitHub 操作一次）
1. 登录 GitHub，新建一个空仓库（Public 或 Private 均可）。
2. 解压本压缩包，把里面所有文件和 .github 文件夹上传到仓库根目录。
   注意：必须保留 .github/workflows/build-windows.yml 的目录结构。
3. 打开仓库的 Actions 页面。
4. 左侧选择 “Build Windows Portable EXE”。
5. 点击 “Run workflow”，再点击绿色的 “Run workflow”。
6. 等待构建完成，打开最新一次运行记录，在 Artifacts 区域下载
   “千川视频工作台-Windows免安装版”。
7. 解压后双击 千川视频工作台.exe 即可运行，不需要安装 Python 或单独安装 FFmpeg。

注意
- 首次构建需要 GitHub Actions 能访问 gyan.dev 下载 FFmpeg。
- Windows SmartScreen 可能对未签名的自编译程序显示提示；只运行自己构建、确认来源的文件。
- 本程序用于授权素材的批量转码、音频编码统一和文件管理，不用于规避平台同质化识别。
- 建议先用少量视频测试；原始视频请保留备份。
