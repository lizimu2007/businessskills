# AI Commerce Studio · 免安装版使用说明

这是 Windows 单文件版（`AICommerceStudio.exe`），内置前端、后端、种子数据与默认配置，**不需要安装 Python、Node.js 或数据库服务**。

## 启动

任选一种：

1. 双击项目根目录的 `AI Commerce Studio.lnk`；
2. 双击 `release\AICommerceStudio.exe`；
3. 双击 `启动 AI Commerce Studio.cmd`。

首次启动需要 2–5 秒解压运行环境；随后会自动打开默认浏览器。

如果浏览器没有自动打开，请手动访问控制台窗口中显示的地址，默认：

- 前端：http://127.0.0.1:8000/
- 接口文档：http://127.0.0.1:8000/docs

如果 8000 端口被占用，程序会自动使用 8001、8002……并在窗口中打印实际地址。

关闭黑色控制台窗口即可退出应用。

## 数据位置

- 数据库：`%LOCALAPPDATA%\AICommerceStudio\app.db`
- 日志：`%LOCALAPPDATA%\AICommerceStudio\app.log`

首次启动会自动建表，写入 30 个中文用户画像、20 个商品、11 个预置智能体、7 个工作目的，并执行一次「新品上市营销」演示。

想恢复干净数据：关闭应用，删除 `%LOCALAPPDATA%\AICommerceStudio\app.db*`，再启动。

## 接入 DeepSeek（可选）

**方式 A：设置页快捷接入（推荐）**

1. 打开「设置」→「快捷接入」；
2. 粘贴 `sk-...`、`https://api.deepseek.com`、JSON 或多行 env 配置；
3. 点击「识别并填入」，再点击「保存并测试」。程序会加密保存 Key、切换到 DeepSeek 模式并测试连接。

Key 在 Windows 下使用 DPAPI 按当前用户加密；接口只返回掩码，不返回明文。若 8000 端口被占用，程序会自动使用 8001、8002……并在窗口中显示实际地址。

**方式 B：环境变量**

在启动前设置环境变量，然后双击 exe：

```powershell
$env:DEEPSEEK_API_KEY="sk-..."
$env:DEEPSEEK_MODEL="deepseek-chat"
.\release\AICommerceStudio.exe
```

未配置 Key 时永远使用 Mock；配置了但调用失败时，会在步骤日志与评分面板中明确标注降级，不会伪造成功。环境变量优先于设置页保存的 Key。

## 从源码构建

```powershell
cd ai-commerce-studio
.\scripts\setup.ps1                       # 安装后端/前端依赖
.\scripts\build-exe.ps1                   # 构建前端 + 打包 exe
```

输出：

- `release\AICommerceStudio.exe`
- `release\AICommerceStudio-portable.zip`
- `release\README.txt`

## 已知限制

- 仅提供 Windows x64 免安装包；macOS/Linux 请按 README 的开发模式启动。
- 可执行文件未做代码签名，首次运行 Windows SmartScreen 可能提示“未知发布者”，选择“更多信息 → 仍要运行”即可。
- PyInstaller 单文件包首次启动需要解压，约 2–5 秒；杀毒软件偶发误报属于单文件打包工具的常见现象。
- 模拟环境：不接真实支付、不真实下单、不发送真实营销消息。
