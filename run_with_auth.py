#!/usr/bin/env python3
"""
带认证功能的工业数据分析Agent系统启动脚本
"""

from app_with_auth import create_app

if __name__ == '__main__':
    app = create_app()
    print("🚀 工业数据分析Agent系统启动中...")
    print("📊 请访问 http://localhost:5000")
    print("🔐 默认管理员账户: admin/admin123")
    print("📝 使用DeepSeek API进行智能分析")
    print("👥 支持用户登录和权限管理")
    print("📁 支持文件选择功能")
    app.run(debug=app.config['DEBUG'], host='0.0.0.0', port=5000)




