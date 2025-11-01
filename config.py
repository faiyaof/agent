import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            # DeepSeek API配置
            self.DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', 'your_deepseek_api_key_here')
            self.DEEPSEEK_BASE_URL = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
            self.DEEPSEEK_MODEL = os.getenv('DEEPSEEK_MODEL', 'deepseek-reasoner')
            self.DEEPSEEK_TIMEOUT = int(os.getenv('DEEPSEEK_TIMEOUT', '120'))  # LLM请求超时（秒）
            self.DEEPSEEK_RETRIES = int(os.getenv('DEEPSEEK_RETRIES', '3'))   # LLM重试次数
            
            # DeepSeek Token 配置（针对不同功能调整）
            self.DEEPSEEK_CODE_MAX_TOKENS = int(os.getenv('DEEPSEEK_CODE_MAX_TOKENS', '3072'))  # 代码生成最大token
            self.DEEPSEEK_REPORT_MAX_TOKENS = int(os.getenv('DEEPSEEK_REPORT_MAX_TOKENS', '4096'))  # 报告生成最大token
            self.DEEPSEEK_ERROR_MAX_TOKENS = int(os.getenv('DEEPSEEK_ERROR_MAX_TOKENS', '2048'))  # 错误分析最大token

            # 工业数据分析相关配置
            self.SUPPORTED_ANALYSIS_TYPES = [
                'statistical_analysis',  # 统计分析
                'correlation_analysis',  # 相关性分析  
                'time_lag_analysis',     # 时滞分析
                'anomaly_detection',     # 异常检测
                'machine_learning',      # 机器学习建模
                'data_visualization'     # 数据可视化
            ]
            
            # 支持的机器学习模型
            self.SUPPORTED_ML_MODELS = [
                'linear_regression',     # 线性回归
                'decision_tree',        # 决策树
                'random_forest',        # 随机森林
                'svm',                  # 支持向量机
                'kmeans',               # K-means聚类
                'logistic_regression'   # 逻辑回归
            ]
            
            # Flask配置
            self.SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
            self.FLASK_ENV = os.getenv('FLASK_ENV', 'development')
            self.DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
            
            # 文件配置
            self.UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads')
            self.OUTPUT_FOLDER = os.path.join(os.getcwd(), 'outputs')
            self.MODEL_FOLDER = os.path.join(os.getcwd(), 'models')
            self.MAX_FILE_SIZE = int(os.getenv('MAX_FILE_SIZE', '16777216'))  # 16MB
            
            # 允许上传的文件类型
            self.ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls', 'json'}
            
            # 代码执行配置
            self.CODE_TIMEOUT = 30  # 代码执行超时时间（秒）
            self.ENABLE_SANDBOX = os.getenv('ENABLE_SANDBOX', 'False').lower() == 'true'
            
            self._initialized = True
    
    @staticmethod
    def init_app(app):
        """初始化应用配置"""
        config_instance = Config() # 获取单例实例
        # 将单例实例的所有属性直接赋值给app.config
        for key, value in config_instance.__dict__.items():
            if not key.startswith('_'): # 避免复制内部变量
                app.config[key.upper()] = value
        
        # 确保必要目录存在
        os.makedirs(config_instance.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(config_instance.OUTPUT_FOLDER, exist_ok=True)
        os.makedirs(config_instance.MODEL_FOLDER, exist_ok=True)
