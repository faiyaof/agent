from flask import Flask, request, jsonify, render_template, send_from_directory, session, redirect, url_for
from flask_cors import CORS
import os
import json
from datetime import datetime
from werkzeug.utils import secure_filename
import traceback

from config import Config
from agent.core import AnalysisAgent
from agent.utils import allowed_file, get_file_info
from auth import user_manager, login_required, admin_required, get_current_user
from auth_routes import auth_bp

def create_app():
    """创建Flask应用实例（带认证功能）"""
    app = Flask(__name__)
    
    # 初始化配置（这里会创建Config单例并将其属性加载到app.config）
    Config.init_app(app)
    
    # 设置会话密钥
    app.secret_key = app.config.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # 启用CORS
    CORS(app)
    
    # 注册认证蓝图
    app.register_blueprint(auth_bp, url_prefix='/auth')
    
    # 初始化Agent，确保使用最新的app.config
    agent = AnalysisAgent(app.config)
    
    # 创建默认管理员账户（如果不存在）
    if not user_manager.get_user('admin'):
        user_manager.create_user('admin', 'admin123', 'admin')
        print("✅ 默认管理员账户已创建: admin/admin123")
    
    @app.route('/')
    def index():
        """主页 - 需要登录"""
        if 'username' not in session:
            return redirect(url_for('auth.login'))
        
        user = get_current_user()
        return render_template('index.html', user=user)
    
    @app.route('/api/analyze', methods=['POST'])
    @login_required
    def analyze():
        """
        数据分析API端点（非流式）
        注意：此端点已废弃，前端不再使用，仅保留用于API测试
        """
        try:
            data = request.get_json()
            if not data or 'query' not in data:
                return jsonify({
                    'success': False,
                    'error': '缺少查询参数'
                }), 400
            
            query = data['query']
            files = data.get('files', [])  # 用户指定的文件列表
            
            # 调用Agent进行分析
            result = agent.analyze(query, files)
            
            if result.get("type") == "error":
                return jsonify({
                    'success': False,
                    'error': result.get("content")
                }), 400
            
            return jsonify({
                'success': True,
                'result': result,
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            print(f"分析错误: {str(e)}")
            print(traceback.format_exc())
            return jsonify({
                'success': False,
                'error': f'分析过程中发生错误: {str(e)}'
            }), 500
    
    @app.route('/api/analyze-stream')
    @login_required
    def analyze_stream():
        """
        流式数据分析API端点
        使用Server-Sent Events实现实时分析进度推送
        """
        try:
            query = request.args.get('query')
            files_param = request.args.get('files', '')
            files = files_param.split(',') if files_param else []
            
            if not query:
                return jsonify({
                    'success': False,
                    'error': '缺少查询参数'
                }), 400
            
            def generate_analysis_stream():
                """生成流式分析结果"""
                try:
                    # 发送开始信号
                    yield f"data: {json.dumps({'type': 'start', 'message': '🚀 开始分析任务'})}\n\n"
                    
                    # 立即flush，确保客户端收到开始信号
                    import time
                    time.sleep(0.1)
                    
                    # 调用Agent进行流式分析
                    for chunk in agent.analyze_stream(query, files):
                        yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                        # 添加小延迟确保数据传输
                        time.sleep(0.1)
                    
                    # 发送完成信号
                    yield f"data: {json.dumps({'type': 'complete', 'message': '✅ 分析完成'})}\n\n"
                    
                except Exception as e:
                    import traceback
                    print(f"流式分析错误: {str(e)}")
                    print(traceback.format_exc())
                    
                    error_chunk = {
                        'type': 'error',
                        'message': f'分析过程中发生错误: {str(e)}',
                        'error': str(e)
                    }
                    yield f"data: {json.dumps(error_chunk, ensure_ascii=False)}\n\n"
            
            response = app.response_class(
                generate_analysis_stream(),
                mimetype='text/event-stream',
                headers={
                    'Cache-Control': 'no-cache',
                    'Connection': 'keep-alive',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Headers': 'Cache-Control',
                    'X-Accel-Buffering': 'no'  # 禁用nginx缓冲
                }
            )
            return response
            
        except Exception as e:
            print(f"流式分析错误: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'流式分析失败: {str(e)}'
            }), 500
    
    @app.route('/api/upload', methods=['POST'])
    @login_required
    def upload_file():
        """
        文件上传API端点
        """
        try:
            if 'file' not in request.files:
                return jsonify({
                    'success': False,
                    'error': '没有文件被上传'
                }), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify({
                    'success': False,
                    'error': '没有选择文件'
                }), 400
            
            if file and allowed_file(file.filename, app.config['ALLOWED_EXTENSIONS']):
                filename = secure_filename(file.filename)
                # 避免文件名冲突
                if os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], filename)):
                    name, ext = os.path.splitext(filename)
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    filename = f"{name}_{timestamp}{ext}"
                
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                # 获取文件信息
                file_info = get_file_info(filepath)
                
                return jsonify({
                    'success': True,
                    'filename': filename,
                    'info': file_info,
                    'message': f'文件 {filename} 上传成功'
                })
            else:
                return jsonify({
                    'success': False,
                    'error': '不支持的文件类型'
                }), 400
                
        except Exception as e:
            print(f"上传错误: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'上传过程中发生错误: {str(e)}'
            }), 500
    
    @app.route('/api/files', methods=['GET'])
    @login_required
    def list_files():
        """
        获取上传文件列表
        """
        try:
            files = []
            upload_folder = app.config['UPLOAD_FOLDER']
            
            for filename in os.listdir(upload_folder):
                if allowed_file(filename, app.config['ALLOWED_EXTENSIONS']):
                    filepath = os.path.join(upload_folder, filename)
                    file_info = get_file_info(filepath)
                    files.append({
                        'filename': filename,
                        'info': file_info
                    })
            
            return jsonify({
                'success': True,
                'files': files
            })
            
        except Exception as e:
            print(f"获取文件列表错误: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'获取文件列表时发生错误: {str(e)}'
            }), 500
    
    @app.route('/api/files/<filename>', methods=['DELETE'])
    @login_required
    def delete_file(filename):
        """
        删除文件
        """
        try:
            filename = secure_filename(filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            
            if os.path.exists(filepath):
                os.remove(filepath)
                return jsonify({
                    'success': True,
                    'message': f'文件 {filename} 已删除'
                })
            else:
                return jsonify({
                    'success': False,
                    'error': '文件不存在'
                }), 404
                
        except Exception as e:
            print(f"删除文件错误: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'删除文件时发生错误: {str(e)}'
            }), 500
    
    @app.route('/api/models', methods=['GET'])
    @login_required
    def list_models():
        """
        获取保存的模型列表
        """
        try:
            models = []
            model_folder = app.config['MODEL_FOLDER']
            
            for filename in os.listdir(model_folder):
                if filename.endswith('.joblib') or filename.endswith('.pkl'):
                    filepath = os.path.join(model_folder, filename)
                    stat = os.stat(filepath)
                    models.append({
                        'filename': filename,
                        'size': stat.st_size,
                        'created_time': datetime.fromtimestamp(stat.st_ctime).isoformat()
                    })
            
            return jsonify({
                'success': True,
                'models': models
            })
            
        except Exception as e:
            print(f"获取模型列表错误: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'获取模型列表时发生错误: {str(e)}'
            }), 500
    
    @app.route('/outputs/<filename>')
    @login_required
    def serve_output_file(filename):
        """
        提供生成的输出文件（如图片）
        """
        return send_from_directory(app.config['OUTPUT_FOLDER'], filename)
    
    @app.errorhandler(413)
    def too_large(e):
        return jsonify({
            'success': False,
            'error': '文件大小超出限制'
        }), 413
    
    return app

if __name__ == '__main__':
    app = create_app()
    print("🚀 工业数据分析Agent系统启动中...")
    print("📊 请访问 http://localhost:5000")
    print("🔐 默认管理员账户: admin/admin123")
    print("📝 使用DeepSeek API进行智能分析")
    app.run(debug=app.config['DEBUG'], host='0.0.0.0', port=5000)




