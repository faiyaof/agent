#!/usr/bin/env python3
"""
工业数据分析 Agent 系统启动脚本

运行前请确保：
1. 已安装所有依赖：pip install -r requirements.txt
2. 已配置 .env 文件并填入 DeepSeek API Key
3. 已创建必要的目录：uploads/, outputs/, models/
"""

import os
import sys
from pathlib import Path

def check_environment():
    """检查运行环境"""
    print("🔍 检查运行环境...")
    
    # 检查Python版本
    if sys.version_info < (3, 8):
        print("❌ Python版本过低，需要Python 3.8或更高版本")
        return False
    
    # 检查必要目录
    dirs = ['uploads', 'outputs', 'models', 'static', 'templates', 'agent']
    for dir_name in dirs:
        if not os.path.exists(dir_name):
            print(f"❌ 缺少目录: {dir_name}")
            return False
    
    # 检查关键文件
    files = ['app.py', 'config.py', 'requirements.txt']
    for file_name in files:
        if not os.path.exists(file_name):
            print(f"❌ 缺少文件: {file_name}")
            return False
    
    # 检查环境变量或配置
    try:
        from config import Config
        # 获取Config的单例实例来访问配置属性
        app_config = Config()
        if app_config.DEEPSEEK_API_KEY == 'your_deepseek_api_key_here':
            print("⚠️  警告: DeepSeek API Key 尚未配置")
            print("请在 .env 文件中填入您的DeepSeek API密钥")
            print("或设置环境变量 DEEPSEEK_API_KEY")
        else:
            print(f"✅ DeepSeek API 配置正常")
            print(f"📡 API地址: {app_config.DEEPSEEK_BASE_URL}")
            print(f"🤖 使用模型: {app_config.DEEPSEEK_MODEL}")

    except ImportError:
        print("❌ 配置文件导入失败")
        return False
    except Exception as e:
        print(f"❌ 配置检查失败: {str(e)}")
        return False
    
    print("✅ 环境检查完成")
    return True

def install_dependencies():
    """安装依赖"""
    print("📦 检查依赖包...")
    try:
        import flask
        import pandas
        import matplotlib
        print("✅ 主要依赖包已安装")
        return True
    except ImportError:
        print("❌ 缺少必要的依赖包")
        print("请运行: pip install -r requirements.txt")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("🚀 工业数据分析 Agent 系统启动器")
    print("=" * 60)
    
    # 检查环境
    if not check_environment():
        print("❌ 环境检查失败，请修复问题后重试")
        sys.exit(1)
    
    # 检查依赖
    if not install_dependencies():
        print("❌ 依赖检查失败，请安装必要的包")
        sys.exit(1)
    
    # 启动应用
    try:
        print("🌟 启动Flask应用...")
        from app import create_app
        
        app = create_app()
        
        print("=" * 60)
        print("🎉 系统启动成功！")
        print("📊 请在浏览器中访问: http://localhost:5000")
        print("🤖 使用DeepSeek AI进行智能数据分析")
        print("📝 支持上传CSV、Excel、JSON文件")
        print("💡 可以用自然语言描述分析需求")
        print("=" * 60)
        print("按 Ctrl+C 停止服务")
        
        app.run(
            debug=app.config['DEBUG'], 
            host='0.0.0.0', 
            port=5000,
            use_reloader=False  # 避免重复启动
        )
        
    except KeyboardInterrupt:
        print("\n👋 系统已停止")
    except Exception as e:
        print(f"❌ 启动失败: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()
