import os
import sys
import io
import contextlib
import traceback
import subprocess
import tempfile
from datetime import datetime
import signal
import threading

class CodeExecutor:
    """工业数据分析代码执行器 - 增强版本"""
    
    def __init__(self, config):
        self.config = config
        self.timeout = config.get('CODE_TIMEOUT', 30)
        self.enable_sandbox = config.get('ENABLE_SANDBOX', False)
        
        # 定义危险操作的黑名单
        self.dangerous_patterns = [
            '__import__', 'eval(', 'exec(',
            'subprocess', 'system(', 'popen(', 'shell=True',
            'input(', 'raw_input(',
            'shutil.rmtree', 'os.remove', 'os.rmdir', 'os.unlink',
            'urllib', 'socket', 'ftplib', 'http.server',
            '__builtins__', 'globals()', 'locals()',
            'reload(', 'compile(', 'exit()', 'quit()',
            'os.system', 'os.popen', 'os.spawn'
        ]
        
        # 允许的安全操作
        self.allowed_patterns = [
            'pd.read_csv', 'plt.savefig', 'joblib.dump', 'joblib.load',
            'np.', 'sns.', 'sklearn.', 'scipy.', 'plt.', 'warnings.',
            'import os', 'os.path', 'os.makedirs', 'os.getcwd', 'os.chdir',
            'os.listdir', 'os.path.exists', 'os.path.join',
            'open(', 'with open(', '.read(', '.write('
        ]
        
    def execute_code(self, code, working_dir=None):
        """
        执行Python代码
        
        Args:
            code (str): 要执行的Python代码
            working_dir (str): 工作目录
            
        Returns:
            dict: 执行结果，包含stdout, stderr, files_created等
        """
        # 预安全检查
        security_check = self._security_check(code)
        if not security_check['safe']:
            return {
                'success': False,
                'stdout': '',
                'stderr': '',
                'error': f'代码安全检查失败: {security_check["reason"]}',
                'files_created': [],
                'execution_time': None
            }
        
        if self.enable_sandbox:
            return self._execute_in_docker(code, working_dir)
        else:
            return self._execute_simple(code, working_dir)
    
    def _security_check(self, code):
        """
        对代码进行安全检查
        
        Args:
            code (str): 要检查的Python代码
            
        Returns:
            dict: 检查结果，包含safe和reason
        """
        code_lower = code.lower()
        
        # 首先检查是否有明确允许的操作
        has_allowed_operations = any(allowed.lower() in code_lower for allowed in self.allowed_patterns)
        
        # 检查危险操作
        for pattern in self.dangerous_patterns:
            if pattern.lower() in code_lower:
                # 如果发现危险操作但有允许的操作，进行更详细的检查
                if has_allowed_operations:
                    # 对于特定的危险操作，检查上下文
                    if pattern in ['__import__', 'eval(', 'exec(']:
                        return {
                            'safe': False,
                            'reason': f'检测到禁止的危险操作: {pattern}'
                        }
                    # 对于其他操作，如果有允许的模式则通过
                    continue
                else:
                    return {
                        'safe': False,
                        'reason': f'检测到潜在危险操作: {pattern}'
                    }
        
        return {'safe': True, 'reason': ''}
    
    def _check_file_operations(self, code):
        """检查文件操作是否安全"""
        import re
        
        # 查找所有的文件操作
        file_patterns = [
            r"open\s*\(\s*['\"]([^'\"]*)['\"]",
            r"pd\.read_csv\s*\(\s*['\"]([^'\"]*)['\"]",
            r"plt\.savefig\s*\(\s*['\"]([^'\"]*)['\"]",
            r"joblib\.dump\s*\([^,]*,\s*['\"]([^'\"]*)['\"]"
        ]
        
        allowed_dirs = ['uploads/', 'outputs/', 'models/']
        
        for pattern in file_patterns:
            matches = re.findall(pattern, code, re.IGNORECASE)
            for file_path in matches:
                # 检查文件路径是否以允许的目录开头
                if not any(file_path.startswith(allowed_dir) for allowed_dir in allowed_dirs):
                    # 允许相对路径，但不允许向上级目录访问
                    if '..' in file_path or file_path.startswith('/') or ':' in file_path:
                        return False
        
        return True
    
    def _execute_simple(self, code, working_dir=None):
        """简化版代码执行（第一阶段）"""
        # 导入os模块到当前作用域
        import os
        
        try:
            # 保存当前工作目录
            original_cwd = os.getcwd()
            if working_dir:
                os.chdir(working_dir)
            
            # 记录执行前的文件
            outputs_dir = self.config['OUTPUT_FOLDER']
            models_dir = self.config['MODEL_FOLDER']
            files_before = self._list_files_in_dirs([outputs_dir, models_dir])
            
            # 捕获stdout和stderr
            old_stdout = sys.stdout
            old_stderr = sys.stderr
            
            stdout_capture = io.StringIO()
            stderr_capture = io.StringIO()
            
            sys.stdout = stdout_capture
            sys.stderr = stderr_capture
            
            # 准备执行环境，预导入工业数据分析常用库
            exec_globals = {
                '__builtins__': __builtins__,
                '__name__': '__main__',
                '__doc__': None,
            }
            
            # 预导入常用库以提高执行效率和稳定性
            try:
                import pandas as pd
                import numpy as np
                import matplotlib
                matplotlib.use('Agg')  # 使用无GUI后端
                import matplotlib.pyplot as plt
                import seaborn as sns
                import scipy
                import sklearn
                import joblib
                import warnings
                import os
                
                # 设置matplotlib中文支持和样式
                plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
                plt.rcParams['axes.unicode_minus'] = False
                plt.rcParams['figure.facecolor'] = 'white'
                plt.rcParams['axes.facecolor'] = 'white'
                
                # 抑制常见的警告信息
                warnings.filterwarnings('ignore', category=UserWarning)
                warnings.filterwarnings('ignore', category=FutureWarning)
                warnings.filterwarnings('ignore', category=DeprecationWarning)
                
                # 确保输出目录存在
                os.makedirs('outputs', exist_ok=True)
                os.makedirs('models', exist_ok=True)
                
                # 将常用库添加到执行环境
                exec_globals.update({
                    'pd': pd,
                    'np': np,
                    'plt': plt,
                    'sns': sns,
                    'scipy': scipy,
                    'sklearn': sklearn,
                    'joblib': joblib,
                    'warnings': warnings,
                    'os': os
                })
            except ImportError as e:
                # 如果某些库未安装，记录但不中断执行
                print(f"警告：某些库未安装: {e}")
            
            # 执行代码
            success = True
            error_msg = ""
            
            print("开始执行代码...")  # 调试输出
            
            try:
                # 使用超时执行
                self._execute_with_timeout(code, exec_globals)
                print("代码执行完成")  # 调试输出
            except TimeoutError:
                success = False
                error_msg = f"代码执行超时（{self.timeout}秒）"
                print(f"执行超时: {error_msg}")
            except Exception as e:
                success = False
                error_msg = f"{type(e).__name__}: {str(e)}"
                print(f"执行异常: {error_msg}")
                # 捕获详细错误信息
                stderr_capture.write(traceback.format_exc())
            
            # 恢复stdout和stderr
            sys.stdout = old_stdout
            sys.stderr = old_stderr
            
            # 获取输出
            stdout_output = stdout_capture.getvalue()
            stderr_output = stderr_capture.getvalue()
            
            # 检查新生成的文件
            files_after = self._list_files_in_dirs([outputs_dir, models_dir])
            files_created = list(set(files_after) - set(files_before))
            
            # 恢复工作目录
            os.chdir(original_cwd)
            
            return {
                'success': success,
                'stdout': stdout_output,
                'stderr': stderr_output,
                'error': error_msg,
                'files_created': files_created,
                'execution_time': None  # 简化版不计时
            }
            
        except Exception as e:
            # 确保恢复工作目录和输出流
            os.chdir(original_cwd)
            sys.stdout = old_stdout
            sys.stderr = old_stderr
            
            return {
                'success': False,
                'stdout': '',
                'stderr': '',
                'error': f'执行环境错误: {str(e)}',
                'files_created': [],
                'execution_time': None
            }
    
    def _execute_with_timeout(self, code, exec_globals):
        """带超时的代码执行"""
        # 使用线程实现简单的超时机制
        result = {'exception': None}
        
        def target():
            try:
                exec(code, exec_globals)
            except Exception as e:
                result['exception'] = e
        
        thread = threading.Thread(target=target)
        thread.daemon = True
        thread.start()
        thread.join(timeout=self.timeout)
        
        if thread.is_alive():
            # 线程仍在运行，表示超时
            raise TimeoutError()
        
        if result['exception']:
            raise result['exception']
    
    def _execute_in_docker(self, code, working_dir=None):
        """在Docker容器中执行代码（第二阶段实现）"""
        # TODO: 第二阶段实现Docker沙箱
        raise NotImplementedError("Docker沙箱将在第二阶段实现")
    
    def _list_files_in_dirs(self, directories):
        """列出多个目录中的所有文件"""
        files = []
        for directory in directories:
            if os.path.exists(directory):
                for root, dirs, filenames in os.walk(directory):
                    for filename in filenames:
                        rel_path = os.path.relpath(os.path.join(root, filename), os.getcwd())
                        files.append(rel_path)
        return files


class SecureCodeExecutor(CodeExecutor):
    """安全代码执行器 - 第二阶段Docker版本（占位）"""
    
    def __init__(self, config):
        super().__init__(config)
        self.docker_image = config.get('DOCKER_IMAGE', 'python:3.9-slim')
    
    def _execute_in_docker(self, code, working_dir=None):
        """在Docker容器中安全执行代码"""
        # 创建临时脚本文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            script_path = f.name
        
        try:
            # 构建Docker命令
            docker_cmd = [
                'docker', 'run', '--rm',
                '--network=none',  # 无网络访问
                '--memory=512m',   # 限制内存
                '--cpus=1.0',      # 限制CPU
                f'--timeout={self.timeout}',
                '-v', f'{os.getcwd()}:/workspace',
                '-v', f'{script_path}:/script.py',
                '-w', '/workspace',
                self.docker_image,
                'python', '/script.py'
            ]
            
            # 执行Docker命令
            start_time = datetime.now()
            process = subprocess.run(
                docker_cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout + 10  # Docker自己的超时 + 额外缓冲
            )
            end_time = datetime.now()
            
            # 检查新生成的文件
            outputs_dir = self.config['OUTPUT_FOLDER']
            models_dir = self.config['MODEL_FOLDER']
            files_created = self._get_recent_files([outputs_dir, models_dir], start_time)
            
            return {
                'success': process.returncode == 0,
                'stdout': process.stdout,
                'stderr': process.stderr,
                'error': process.stderr if process.returncode != 0 else '',
                'files_created': files_created,
                'execution_time': (end_time - start_time).total_seconds()
            }
            
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'stdout': '',
                'stderr': '',
                'error': f'Docker执行超时（{self.timeout}秒）',
                'files_created': [],
                'execution_time': self.timeout
            }
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': '',
                'error': f'Docker执行错误: {str(e)}',
                'files_created': [],
                'execution_time': None
            }
        finally:
            # 清理临时文件
            try:
                os.unlink(script_path)
            except:
                pass
    
    def _get_recent_files(self, directories, after_time):
        """获取指定时间之后创建的文件"""
        files = []
        for directory in directories:
            if os.path.exists(directory):
                for root, dirs, filenames in os.walk(directory):
                    for filename in filenames:
                        filepath = os.path.join(root, filename)
                        if datetime.fromtimestamp(os.path.getctime(filepath)) > after_time:
                            rel_path = os.path.relpath(filepath, os.getcwd())
                            files.append(rel_path)
        return files
