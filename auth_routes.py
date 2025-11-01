from flask import Blueprint, request, jsonify, session, render_template
from auth import user_manager, login_required, admin_required, get_current_user

# 创建认证相关的蓝图
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面和登录处理"""
    if request.method == 'GET':
        return render_template('login.html')
    
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'success': False, 'error': '用户名和密码不能为空'})
    
    success, message = user_manager.authenticate(username, password)
    
    if success:
        session['username'] = username
        user_info = user_manager.get_user(username)
        return jsonify({
            'success': True,
            'message': message,
            'user': {
                'username': username,
                'role': user_info['role']
            }
        })
    else:
        return jsonify({'success': False, 'error': message})

@auth_bp.route('/logout', methods=['POST'])
def logout():
    """退出登录"""
    session.clear()
    return jsonify({'success': True, 'message': '已退出登录'})

@auth_bp.route('/register', methods=['POST'])
@login_required
@admin_required
def register():
    """注册新用户（仅管理员）"""
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')
    role = data.get('role', 'user')
    
    if not username or not password:
        return jsonify({'success': False, 'error': '用户名和密码不能为空'})
    
    if len(password) < 6:
        return jsonify({'success': False, 'error': '密码长度至少6位'})
    
    if role not in ['user', 'admin']:
        return jsonify({'success': False, 'error': '角色只能是user或admin'})
    
    success, message = user_manager.create_user(username, password, role)
    return jsonify({'success': success, 'message': message})

@auth_bp.route('/users', methods=['GET'])
@login_required
@admin_required
def get_users():
    """获取用户列表（仅管理员）"""
    users = []
    for username in user_manager.get_all_users():
        user_info = user_manager.get_user(username)
        users.append({
            'username': username,
            'role': user_info['role'],
            'created_at': user_info['created_at'],
            'last_login': user_info.get('last_login', '从未登录')
        })
    
    return jsonify({'success': True, 'users': users})

@auth_bp.route('/users/<username>', methods=['DELETE'])
@login_required
@admin_required
def delete_user(username):
    """删除用户（仅管理员）"""
    success, message = user_manager.delete_user(username)
    return jsonify({'success': success, 'message': message})

@auth_bp.route('/user-info', methods=['GET'])
@login_required
def get_user_info():
    """获取当前用户信息"""
    user = get_current_user()
    if user:
        return jsonify({
            'success': True,
            'user': {
                'username': user['username'],
                'role': user['role'],
                'created_at': user['created_at'],
                'last_login': user.get('last_login', '从未登录')
            }
        })
    else:
        return jsonify({'success': False, 'error': '用户信息获取失败'})

@auth_bp.route('/admin', methods=['GET'])
@login_required
@admin_required
def admin_panel():
    """管理员面板"""
    return render_template('admin.html')




