import os
import json
from datetime import datetime
import requests
from agent.prompts import (
    SYSTEM_PROMPT, CODE_GENERATION_PROMPT, 
    REPORT_GENERATION_PROMPT, ERROR_HANDLING_PROMPT
)
from agent.utils import format_file_context, extract_code_from_response
from agent.executor import CodeExecutor

class DeepSeekClient:
    """DeepSeek API客户端"""
    
    def __init__(self, api_key, base_url, model="deepseek-coder", timeout=90, retries=2):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')  # 确保base_url没有尾部斜杠
        self.model = model
        self.timeout = timeout
        self.retries = retries
        
    def chat_completion(self, messages, max_tokens=2048, temperature=0.1, stream=False):
        """调用DeepSeek聊天完成API（支持流式和非流式）"""
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': self.model,
            'messages': messages,
            'max_tokens': max_tokens,
            'temperature': temperature,
            'stream': stream
        }
        
        if stream:
            return self._stream_completion(data, headers)
        
        last_err = None
        for attempt in range(self.retries):
            try:
                # 根据base_url判断是否需要添加/v1/chat/completions
                # LM Studio通常直接在根路径提供OpenAI兼容接口，不需要额外加/v1
                # DeepSeek API则需要/v1/chat/completions
                api_endpoint = f'{self.base_url}/chat/completions'
                
                response = requests.post(
                    api_endpoint,
                    headers=headers,
                    json=data,
                    timeout=self.timeout
                )
                response.raise_for_status()
                
                result = response.json()
                if 'choices' in result and result['choices']:
                    return result['choices'][0]['message']['content']
                else:
                    raise Exception(f"API返回格式错误: {json.dumps(result)}")
                    
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
                last_err = e
                import time
                time.sleep(0.5 * (2 ** attempt))
                continue
            except requests.exceptions.HTTPError as e:
                error_detail = e.response.json() if e.response else str(e)
                raise Exception(f"API HTTP错误: {e.response.status_code} - {error_detail}")
            except json.JSONDecodeError as e:
                raise Exception(f"API响应解析失败: {str(e)}")
            except Exception as e:
                raise Exception(f"LLM调用未知错误: {str(e)}")
        
        raise Exception(f"API请求失败，重试 {self.retries} 次后仍失败: {str(last_err) if last_err else '未知错误'}")
    
    def _stream_completion(self, data, headers):
        """处理流式完成（生成器）"""
        try:
            api_endpoint = f'{self.base_url}/chat/completions'
            
            response = requests.post(
                api_endpoint,
                headers=headers,
                json=data,
                timeout=self.timeout,
                stream=True
            )
            response.raise_for_status()
            
            # 逐行读取流式响应
            content_buffer = ""
            for line in response.iter_lines(decode_unicode=True):
                if line:
                    # 流式响应格式通常是 "data: {json}"
                    if line.startswith('data: '):
                        json_str = line[6:]  # 去掉 "data: " 前缀
                        if json_str.strip() == '[DONE]':
                            break
                        
                        try:
                            chunk = json.loads(json_str)
                            if 'choices' in chunk and chunk['choices']:
                                delta = chunk['choices'][0].get('delta', {})
                                if 'content' in delta:
                                    content_chunk = delta['content']
                                    # 修复None值拼接错误
                                    if content_chunk is not None:
                                        content_buffer += content_chunk
                                        yield content_chunk
                        except json.JSONDecodeError:
                            continue
                            
        except requests.exceptions.HTTPError as e:
            error_detail = e.response.json() if e.response else str(e)
            raise Exception(f"流式API HTTP错误: {e.response.status_code} - {error_detail}")
        except Exception as e:
            raise Exception(f"流式LLM调用错误: {str(e)}")

class AnalysisAgent:
    """数据分析Agent核心类"""
    
    def __init__(self, config):
        self.config = config
        
        # 初始化DeepSeek客户端
        self.llm_client = DeepSeekClient(
            api_key=config['DEEPSEEK_API_KEY'],
            base_url=config['DEEPSEEK_BASE_URL'],
            model=config.get('DEEPSEEK_MODEL', 'deepseek-coder'),
            timeout=config.get('DEEPSEEK_TIMEOUT', 90),
            retries=config.get('DEEPSEEK_RETRIES', 2)
        )
        
        # 初始化代码执行器
        self.executor = CodeExecutor(config)
        
        # 对话历史（简单实现）
        self.conversation_history = []
    
    def analyze(self, query, files=None):
        """
        主要分析方法
        
        Args:
            query (str): 用户的自然语言查询
            files (list): 用户指定的文件列表
            
        Returns:
            dict: 分析结果
        """
        try:
            print(f"🔍 开始分析: {query}")
            
            # 第一步：生成代码
            print("📝 正在生成分析代码...")
            code_generation_result = self._generate_code(query, files)
            
            if isinstance(code_generation_result, dict) and code_generation_result.get('type') in ['error_no_code', 'error_llm']:
                print(f"❌ 代码生成失败: {code_generation_result['content']}")
                return code_generation_result # 直接返回错误信息给前端
            
            code = code_generation_result # 如果不是错误字典，那就是代码字符串

            print(f"✅ 生成的代码:\n```python\n{code}\n```")
            
            # 第二步：执行代码
            print("⚡ 执行分析代码...")
            execution_result = self.executor.execute_code(code)
            
            if not execution_result['success']:
                print(f"❌ 代码执行失败: {execution_result['error']}")
                # 尝试错误处理和修复
                return self._handle_execution_error(query, code, execution_result)
            
            print("✅ 代码执行成功")
            print(f"📊 输出: {execution_result['stdout']}")
            print(f"📁 生成文件: {execution_result['files_created']}")
            
            # 第三步：生成报告
            print("📋 正在生成分析报告...")
            report = self._generate_report(query, code, execution_result)
            
            # 保存到对话历史
            self._add_to_history(query, code, execution_result, report)
            
            return {
                'type': 'success',
                'query': query,
                'code': code,
                'execution_result': execution_result,
                'report': report,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"❌ 分析过程发生错误: {str(e)}")
            return {
                'type': 'error',
                'content': f'分析过程中发生错误: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }
    
    def _generate_code(self, query, files):
        """生成Python分析代码"""
        try:
            # 准备文件上下文
            file_context = format_file_context(self.config['UPLOAD_FOLDER'], files)
            
            # 构建提示
            prompt = CODE_GENERATION_PROMPT.format(
                query=query,
                file_context=file_context
            )
            
            # 构建消息
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ]
            
            # 调用LLM (增加token限制以避免代码截断)
            response_content = self.llm_client.chat_completion(
                messages, 
                max_tokens=self.config.get('DEEPSEEK_CODE_MAX_TOKENS', 3072)
            )
            
            # 提取代码
            code = extract_code_from_response(response_content)
            
            if code and code.strip():
                return code
            
            # 如果LLM返回了内容但未提取到代码，也应该作为错误信息返回
            return {
                'type': 'error_no_code',
                'content': 'LLM未能生成有效的代码块。请尝试更具体的问题。' ,
                'llm_raw_response': response_content
            }
            
        except Exception as e:
            print(f"代码生成错误: {str(e)}")
            return {
                'type': 'error_llm',
                'content': f'LLM调用失败: {str(e)}',
                'llm_raw_response': '' # 错误时没有LLM原始响应
            }
    
    def _generate_code_stream(self, query, files):
        """生成Python分析代码（流式）"""
        try:
            # 准备文件上下文
            file_context = format_file_context(self.config['UPLOAD_FOLDER'], files)
            
            # 构建提示
            prompt = CODE_GENERATION_PROMPT.format(
                query=query,
                file_context=file_context
            )
            
            # 构建消息
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ]
            
            # 调用流式LLM (增加token限制以避免代码截断)
            response_stream = self.llm_client.chat_completion(
                messages, 
                max_tokens=self.config.get('DEEPSEEK_CODE_MAX_TOKENS', 3072), 
                stream=True
            )
            
            full_response = ""
            for chunk in response_stream:
                # 修复None值拼接错误
                if chunk is not None:
                    full_response += chunk
                    yield {
                        'type': 'deepseek_thinking',
                        'step': '2/4',
                        'message': '🤖 AI正在生成分析代码...',
                        'chunk': chunk,
                        'accumulated': full_response
                    }
            
            # 提取代码
            code = extract_code_from_response(full_response)
            
            if code and code.strip():
                yield {
                    'type': 'deepseek_complete',
                    'step': '2/4',
                    'message': '✅ 代码生成完成',
                    'code': code,
                    'full_response': full_response
                }
                return code
            
            # 如果未提取到代码
            yield {
                'type': 'deepseek_error',
                'step': '2/4',
                'message': '❌ 未能生成有效代码',
                'full_response': full_response
            }
            return {
                'type': 'error_no_code',
                'content': 'LLM未能生成有效的代码块。请尝试更具体的问题。',
                'llm_raw_response': full_response
            }
            
        except Exception as e:
            print(f"流式代码生成错误: {str(e)}")
            yield {
                'type': 'deepseek_error',
                'step': '2/4',
                'message': f'❌ LLM调用失败: {str(e)}',
                'error': str(e)
            }
            return {
                'type': 'error_llm',
                'content': f'LLM调用失败: {str(e)}',
                'llm_raw_response': ''
            }
    
    def _generate_report(self, query, code, execution_result):
        """生成分析报告"""
        try:
            # 格式化生成的文件（兼容Windows分隔符）
            files_info = []
            for file_path in execution_result['files_created']:
                norm_path = file_path.replace('\\', '/') # 规范化路径
                if norm_path.startswith('outputs/'):
                    # 生成图片的相对URL
                    filename = os.path.basename(norm_path)
                    files_info.append(f"![{filename}](/outputs/{filename})")
                else:
                    files_info.append(f"- {norm_path}")
            
            files_str = '\n'.join(files_info) if files_info else '无'
            
            # 构建提示
            prompt = REPORT_GENERATION_PROMPT.format(
                query=query,
                code=code,
                execution_result=execution_result['stdout'] + 
                               ('\n错误信息:\n' + execution_result['stderr'] if execution_result['stderr'] else ''),
                generated_files=files_str
            )
            
            # 构建消息
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ]
            
            # 调用LLM生成报告 (增加token限制)
            report = self.llm_client.chat_completion(
                messages, 
                max_tokens=self.config.get('DEEPSEEK_REPORT_MAX_TOKENS', 4096), 
                temperature=0.2
            )
            
            return report
            
        except Exception as e:
            print(f"报告生成错误: {str(e)}")
            # 返回基础报告
            return self._generate_basic_report(query, execution_result)
    
    def _generate_report_stream(self, query, code, execution_result):
        """生成分析报告（流式）"""
        try:
            # 格式化生成的文件（兼容Windows分隔符）
            files_info = []
            for file_path in execution_result['files_created']:
                norm_path = file_path.replace('\\', '/') # 规范化路径
                if norm_path.startswith('outputs/'):
                    # 生成图片的相对URL
                    filename = os.path.basename(norm_path)
                    files_info.append(f"![{filename}](/outputs/{filename})")
                else:
                    files_info.append(f"- {norm_path}")
            
            files_str = '\n'.join(files_info) if files_info else '无'
            
            # 构建提示
            prompt = REPORT_GENERATION_PROMPT.format(
                query=query,
                code=code,
                execution_result=execution_result['stdout'] + 
                               ('\n错误信息:\n' + execution_result['stderr'] if execution_result['stderr'] else ''),
                generated_files=files_str
            )
            
            # 构建消息
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ]
            
            # 调用流式LLM生成报告 (增加token限制)
            response_stream = self.llm_client.chat_completion(
                messages, 
                max_tokens=self.config.get('DEEPSEEK_REPORT_MAX_TOKENS', 4096), 
                temperature=0.2, 
                stream=True
            )
            
            full_report = ""
            for chunk in response_stream:
                # 修复None值拼接错误
                if chunk is not None:
                    full_report += chunk
                    yield {
                        'type': 'deepseek_thinking',
                        'step': '4/4',
                        'message': ' AI正在生成分析报告...',
                        'chunk': chunk,
                        'accumulated': full_report
                    }
            
            yield {
                'type': 'deepseek_complete',
                'step': '4/4',
                'message': ' 报告生成完成',
                'report': full_report
            }
            
            return full_report
            
        except Exception as e:
            print(f"流式报告生成错误: {str(e)}")
            yield {
                'type': 'deepseek_error',
                'step': '4/4',
                'message': f'❌ 报告生成失败: {str(e)}',
                'error': str(e)
            }
            # 返回基础报告
            return self._generate_basic_report(query, execution_result)
    
    def _generate_basic_report(self, query, execution_result):
        """生成基础报告（当LLM调用失败时）"""
        report = f"""# 数据分析结果

## 分析请求
{query}

## 执行结果
```
{execution_result['stdout']}
```

## 生成的文件
"""
        for file_path in execution_result['files_created']:
            norm_path = file_path.replace('\\', '/') # 规范化路径
            if norm_path.startswith('outputs/'):
                filename = os.path.basename(norm_path)
                report += f"![{filename}](/outputs/{filename})\n\n"
            else:
                report += f"- {norm_path}\n"
        
        if execution_result['stderr']:
            report += f"\n## 注意事项\n```\n{execution_result['stderr']}\n```"
        
        return report
    
    def _handle_execution_error(self, query, code, execution_result):
        """处理代码执行错误"""
        try:
            # 构建错误处理提示
            prompt = ERROR_HANDLING_PROMPT.format(
                query=query,
                code=code,
                error=execution_result['error'] + '\n' + execution_result['stderr']
            )
            
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ]
            
            # 调用LLM分析错误 (增加token限制)
            error_analysis = self.llm_client.chat_completion(
                messages, 
                max_tokens=self.config.get('DEEPSEEK_ERROR_MAX_TOKENS', 2048)
            )
            
            return {
                'type': 'error',
                'query': query,
                'failed_code': code,
                'execution_error': execution_result,
                'error_analysis': error_analysis,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'type': 'error',
                'content': f'代码执行失败: {execution_result["error"]}\n\n错误分析也失败了: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }
    
    def _add_to_history(self, query, code, execution_result, report):
        """添加到对话历史"""
        self.conversation_history.append({
            'timestamp': datetime.now().isoformat(),
            'query': query,
            'code': code,
            'execution_result': execution_result,
            'report': report
        })
        
        # 限制历史记录长度
        if len(self.conversation_history) > 10:
            self.conversation_history = self.conversation_history[-10:]
    
    def analyze_stream(self, query, files=None):
        """
        流式分析方法
        将分析过程分解为多个步骤，实时推送进度
        
        Args:
            query (str): 用户的自然语言查询
            files (list): 用户指定的文件列表
            
        Yields:
            dict: 分析步骤结果
        """
        try:
            print(f"🔍 开始流式分析: {query}")
            
            # 步骤1: 准备文件上下文
            yield {
                'type': 'progress',
                'step': '1/4',
                'message': '📂 准备文件上下文...',
                'details': '正在分析可用数据文件'
            }
            
            file_context = format_file_context(self.config['UPLOAD_FOLDER'], files)
            
            yield {
                'type': 'progress',
                'step': '1/4',
                'message': '✅ 文件上下文准备完成',
                'details': f'找到 {len(files) if files else 0} 个数据文件'
            }
            
            # 步骤2: 生成代码（流式）
            yield {
                'type': 'progress',
                'step': '2/4', 
                'message': '🤖 AI正在生成分析代码...',
                'details': '基于您的需求生成Python代码'
            }
            
            code = None
            code_stream = self._generate_code_stream(query, files)
            
            for stream_data in code_stream:
                if stream_data.get('type') == 'deepseek_thinking':
                    # 直接转发DeepSeek的实时响应
                    yield stream_data
                elif stream_data.get('type') == 'deepseek_complete':
                    code = stream_data.get('code')
                    yield {
                        'type': 'progress',
                        'step': '2/4',
                        'message': '✅ 代码生成完成',
                        'details': f'生成了 {len(code.split(chr(10))) if code else 0} 行Python代码',
                        'code': code
                    }
                    break
                elif stream_data.get('type') == 'deepseek_error':
                    yield {
                        'type': 'error',
                        'step': '2/4',
                        'message': '❌ 代码生成失败',
                        'error': stream_data
                    }
                    return
            
            # 检查代码生成结果
            if isinstance(code, dict) and code.get('type') in ['error_no_code', 'error_llm']:
                yield {
                    'type': 'error',
                    'step': '2/4',
                    'message': '❌ 代码生成失败',
                    'error': code
                }
                return
                
            if not code:
                yield {
                    'type': 'error',
                    'step': '2/4',
                    'message': '❌ 代码生成失败',
                    'error': {'type': 'error', 'content': '未能生成有效代码'}
                }
                return
            
            # 步骤3: 执行代码
            yield {
                'type': 'progress',
                'step': '3/4',
                'message': '⚡ 执行分析代码...',
                'details': '正在运行数据分析和可视化'
            }
            
            execution_result = self.executor.execute_code(code)
            
            if not execution_result['success']:
                yield {
                    'type': 'execution_error',
                    'step': '3/4',
                    'message': '❌ 代码执行失败',
                    'error': execution_result,
                    'code': code,  # 包含生成的代码
                    'query': query
                }
                # 尝试错误处理和修复
                error_result = self._handle_execution_error(query, code, execution_result)
                yield {
                    'type': 'error_analysis',
                    'step': '3/4',
                    'message': '🔍 错误分析完成',
                    'analysis': error_result,
                    'code': code,  # 包含生成的代码
                    'execution_error': execution_result
                }
                return
            
            # 准备执行结果描述
            files_count = len(execution_result["files_created"])
            stdout_lines = len(execution_result["stdout"].split('\n')) if execution_result["stdout"] else 0
            
            yield {
                'type': 'progress',
                'step': '3/4',
                'message': '✅ 代码执行成功',
                'details': f'生成了 {files_count} 个输出文件，产生 {stdout_lines} 行输出',
                'execution_result': execution_result
            }
            
            # 步骤4: 生成报告（流式）
            yield {
                'type': 'progress',
                'step': '4/4',
                'message': '📋 AI正在生成分析报告...',
                'details': '整合分析结果，生成专业报告'
            }
            
            report = None
            report_stream = self._generate_report_stream(query, code, execution_result)
            
            for stream_data in report_stream:
                if stream_data.get('type') == 'deepseek_thinking':
                    # 直接转发DeepSeek的实时响应
                    yield stream_data
                elif stream_data.get('type') == 'deepseek_complete':
                    report = stream_data.get('report')
                    # 保存到对话历史
                    self._add_to_history(query, code, execution_result, report)
                    
                    yield {
                        'type': 'result',
                        'step': '4/4',
                        'message': '🎉 分析报告生成完成',
                        'data': {
                            'query': query,
                            'code': code,
                            'execution_result': execution_result,
                            'report': report,
                            'timestamp': datetime.now().isoformat()
                        }
                    }
                    break
                elif stream_data.get('type') == 'deepseek_error':
                    # 如果报告生成失败，使用基础报告
                    report = self._generate_basic_report(query, execution_result)
                    self._add_to_history(query, code, execution_result, report)
                    
                    yield {
                        'type': 'result',
                        'step': '4/4',
                        'message': '⚠️ 使用基础报告模板',
                        'data': {
                            'query': query,
                            'code': code,
                            'execution_result': execution_result,
                            'report': report,
                            'timestamp': datetime.now().isoformat()
                        }
                    }
                    break
            
        except Exception as e:
            print(f"❌ 流式分析过程发生错误: {str(e)}")
            yield {
                'type': 'error',
                'message': f'分析过程中发生错误: {str(e)}',
                'error': str(e)
            }

    def get_conversation_history(self):
        """获取对话历史"""
        return self.conversation_history
    
    def clear_history(self):
        """清空对话历史"""
        self.conversation_history = []
