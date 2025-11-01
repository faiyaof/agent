import os
import pandas as pd
from datetime import datetime

def allowed_file(filename, allowed_extensions):
    """检查文件类型是否允许"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

def get_file_info(filepath):
    """获取文件信息"""
    try:
        stat = os.stat(filepath)
        info = {
            'size': stat.st_size,
            'created_time': datetime.fromtimestamp(stat.st_ctime).isoformat(),
            'modified_time': datetime.fromtimestamp(stat.st_mtime).isoformat()
        }
        
        # 如果是CSV文件，获取列信息
        if filepath.lower().endswith('.csv'):
            try:
                df = pd.read_csv(filepath, nrows=0)  # 只读取列名
                info['columns'] = df.columns.tolist()
                info['column_count'] = len(df.columns)
                
                # 获取数据类型信息（读取少量数据推断）
                df_sample = pd.read_csv(filepath, nrows=100)
                info['row_count_sample'] = len(df_sample)
                info['dtypes'] = df_sample.dtypes.astype(str).to_dict()
                
            except Exception as e:
                info['csv_error'] = str(e)
        
        return info
        
    except Exception as e:
        return {'error': str(e)}

def format_file_context(upload_folder, files=None):
    """格式化文件上下文信息，用于LLM提示（包含列名和前3行数据样本）"""
    context = []
    
    def get_csv_sample(filepath, filename):
        """获取CSV文件的列名和前3行数据样本"""
        try:
            # 只读取前4行（1行列名 + 3行数据）来节约token
            df = pd.read_csv(filepath, nrows=3)
            
            # 格式化文件信息
            file_context = f"\n文件 {filename}:\n"
            file_context += f"- 列数: {len(df.columns)}\n"
            file_context += f"- 列名: {', '.join(df.columns.tolist())}\n"
            file_context += f"- 数据样本（前3行）:\n"
            
            # 添加数据样本，使用更紧凑的格式
            for i, row in df.iterrows():
                row_data = []
                for col in df.columns:
                    value = row[col]
                    # 简化数值显示
                    if pd.isna(value):
                        row_data.append("NaN")
                    elif isinstance(value, (int, float)):
                        if isinstance(value, float) and abs(value) < 1000:
                            row_data.append(f"{value:.2f}")
                        else:
                            row_data.append(str(value))
                    else:
                        # 字符串类型，限制长度避免太长
                        str_val = str(value)
                        if len(str_val) > 20:
                            str_val = str_val[:20] + "..."
                        row_data.append(str_val)
                
                file_context += f"  第{i+1}行: {', '.join(row_data)}\n"
            
            return file_context
            
        except Exception as e:
            # 如果读取CSV失败，回退到基本信息
            file_info = get_file_info(filepath)
            if 'columns' in file_info:
                return f"\n文件 {filename}: 包含 {file_info['column_count']} 列: {', '.join(file_info['columns'])}"
            else:
                return f"\n文件 {filename}: {file_info.get('size', 0)} 字节 (读取失败: {str(e)})"
    
    if files:
        # 用户指定了特定文件
        for filename in files:
            filepath = os.path.join(upload_folder, filename)
            if os.path.exists(filepath):
                if filename.lower().endswith('.csv'):
                    context.append(get_csv_sample(filepath, filename))
                else:
                    file_info = get_file_info(filepath)
                    context.append(f"\n文件 {filename}: {file_info.get('size', 0)} 字节")
    else:
        # 列出所有可用文件
        context.append("可用的数据文件:")
        for filename in os.listdir(upload_folder):
            if allowed_file(filename, {'csv', 'xlsx', 'xls', 'json'}):
                filepath = os.path.join(upload_folder, filename)
                if filename.lower().endswith('.csv'):
                    context.append(get_csv_sample(filepath, filename))
                else:
                    file_info = get_file_info(filepath)
                    context.append(f"\n- {filename}: {file_info.get('size', 0)} 字节")
    
    return "\n".join(context) if context else "当前没有可用的数据文件"

def extract_code_from_response(response_text):
    """从LLM响应中提取Python代码"""
    # 查找代码块
    lines = response_text.split('\n')
    code_lines = []
    in_code_block = False
    code_block_start_marker = '```python'
    code_block_end_marker = '```'
    
    for line in lines:
        if line.strip().startswith(code_block_start_marker):
            in_code_block = True
            continue
        if line.strip() == code_block_end_marker and in_code_block:
            break
        
        if in_code_block:
            code_lines.append(line)
    
    if code_lines:
        return '\n'.join(code_lines).strip()
    
    # 如果没有找到```python```块，尝试查找任何```代码块
    code_lines = []
    in_code_block = False
    for line in lines:
        if line.strip() == code_block_end_marker:
            if not in_code_block:
                in_code_block = True
                continue
            else:
                break
        
        if in_code_block:
            code_lines.append(line)
    
    if code_lines:
        return '\n'.join(code_lines).strip()
    
    # 如果仍然没有，尝试查找包含关键库的行作为启发式提取
    potential_code_lines = []
    for line in lines:
        line_stripped = line.strip()
        # 查找import语句或pandas/matplotlib/seaborn/sklearn等库的使用
        if any(keyword in line_stripped for keyword in [
            'import pandas', 'import numpy', 'import matplotlib', 'import seaborn',
            'from sklearn', 'pd.', 'np.', 'plt.', 'sns.', 'df.', 'model.',
            'joblib.'
        ]):
            # 找到了，开始收集这一段的代码
            start_idx = lines.index(line)
            for i in range(start_idx, len(lines)):
                current_line = lines[i]
                # 停止条件：连续空行，或者遇到 Markdown 标题、列表等非代码内容
                if not current_line.strip() and potential_code_lines and lines[i-1].strip():
                    if i + 1 < len(lines) and not lines[i+1].strip(): # 连续两个空行
                        break
                if current_line.strip().startswith(tuple(['# ', '## ', '### ', '* ', '- '])): # 避免匹配Markdown列表和标题
                    break
                potential_code_lines.append(current_line)
            break
    
    return '\n'.join(potential_code_lines).strip() if potential_code_lines else ""

def sanitize_filename(filename):
    """清理文件名，确保安全"""
    # 移除路径分隔符和危险字符
    filename = filename.replace('..', '').replace('/', '').replace('\\', '')
    filename = ''.join(c for c in filename if c.isalnum() or c in '.-_')
    return filename
