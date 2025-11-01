#!/usr/bin/env python3
"""
一键安装和配置脚本
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(command, description):
    """运行命令并处理错误"""
    print(f"🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description}完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description}失败: {e.stderr}")
        return False

def check_python_version():
    """检查Python版本"""
    print("🐍 检查Python版本...")
    if sys.version_info >= (3, 8):
        print(f"✅ Python版本: {sys.version}")
        return True
    else:
        print(f"❌ Python版本过低: {sys.version}")
        print("需要Python 3.8或更高版本")
        return False

def create_virtual_env():
    """创建虚拟环境"""
    if os.path.exists('.venv'):
        print("📁 虚拟环境已存在，跳过创建")
        return True
    
    return run_command(f"{sys.executable} -m venv .venv", "创建虚拟环境")

def install_dependencies():
    """安装依赖"""
    # 根据操作系统选择激活脚本
    if os.name == 'nt':  # Windows
        activate_script = '.venv\\Scripts\\activate.bat &&'
        pip_cmd = f'{activate_script} pip install -r requirements.txt'
    else:  # Linux/Mac
        activate_script = 'source .venv/bin/activate &&'
        pip_cmd = f'{activate_script} pip install -r requirements.txt'
    
    return run_command(pip_cmd, "安装Python依赖包")

def setup_directories():
    """设置必要的目录"""
    print("📁 创建项目目录...")
    dirs = ['uploads', 'outputs', 'models', 'static/css', 'static/js', 'templates', 'agent']
    
    for dir_path in dirs:
        os.makedirs(dir_path, exist_ok=True)
    
    print("✅ 目录创建完成")
    return True

def setup_config():
    """设置配置文件"""
    print("⚙️ 设置配置文件...")
    
    if not os.path.exists('.env'):
        if os.path.exists('env_template.txt'):
            shutil.copy('env_template.txt', '.env')
            print("✅ 已创建.env配置文件")
            print("⚠️  请编辑.env文件，填入您的DeepSeek API Key")
        else:
            # 创建基本的.env文件
            env_content = """# DeepSeek API配置
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-coder

# Flask配置
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=dev-secret-key-change-in-production

# 其他配置
MAX_FILE_SIZE=16777216
ENABLE_SANDBOX=False
"""
            with open('.env', 'w') as f:
                f.write(env_content)
            print("✅ 已创建.env配置文件")
            print("⚠️  请编辑.env文件，填入您的DeepSeek API Key")
    else:
        print("📄 .env文件已存在")
    
    return True

def check_docker():
    """检查Docker是否可用（用于第二阶段）"""
    print("🐳 检查Docker...")
    try:
        subprocess.run(['docker', '--version'], check=True, capture_output=True)
        print("✅ Docker已安装")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️  Docker未安装或不可用")
        print("   第二阶段的安全沙箱功能需要Docker")
        print("   当前将使用简化版代码执行器")
        return False

def generate_test_data():
    """生成测试数据"""
    print("📊 生成测试数据...")
    try:
        from test_data_generator import main as generate_data
        generate_data()
        return True
    except Exception as e:
        print(f"⚠️  测试数据生成失败: {e}")
        print("   您可以稍后手动运行: python test_data_generator.py")
        return False

def main():
    """主安装流程"""
    print("=" * 60)
    print("🚀 工业数据分析 Agent 系统 - 一键安装")
    print("=" * 60)
    
    steps = [
        ("检查Python版本", check_python_version),
        ("设置项目目录", setup_directories),
        ("创建虚拟环境", create_virtual_env),
        ("安装依赖包", install_dependencies),
        ("设置配置文件", setup_config),
        ("检查Docker", check_docker),
        ("生成测试数据", generate_test_data),
    ]
    
    failed_steps = []
    
    for description, func in steps:
        if not func():
            failed_steps.append(description)
    
    print("\n" + "=" * 60)
    
    if not failed_steps:
        print("🎉 安装完成！")
        print("\n📋 下一步:")
        print("1. 编辑 .env 文件，填入您的 DeepSeek API Key")
        print("2. 运行系统: python run.py")
        print("3. 在浏览器中访问: http://localhost:5000")
        print("\n💡 提示:")
        print("• 可以运行 python test_data_generator.py 生成更多测试数据")
        print("• 第二阶段需要安装Docker以启用安全沙箱")
    else:
        print("⚠️  安装完成，但有以下步骤失败:")
        for step in failed_steps:
            print(f"   • {step}")
        print("\n请手动完成失败的步骤，然后运行 python run.py")
    
    print("=" * 60)

if __name__ == '__main__':
    main()
