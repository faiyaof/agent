// 应用状态管理
class AppState {
    constructor() {
        this.files = [];
        this.isAnalyzing = false;
        this.results = [];
    }
}

const appState = new AppState();

// DOM 元素
const elements = {
    fileInput: null,
    uploadArea: null,
    fileList: null,
    queryInput: null,
    analyzeBtn: null,
    clearBtn: null,
    loadingIndicator: null,
    resultsContainer: null,
    toast: null,
    // 新增：用于显示LLM原始响应或代码的容器
    codeDisplayContainer: null
};

// 初始化应用
document.addEventListener('DOMContentLoaded', function() {
    initializeElements();
    setupEventListeners();
    refreshFileList();
    updateAnalyzeButton(false); // 确保初始状态按钮可用
    loadUserInfo(); // 加载用户信息
});

function initializeElements() {
    elements.fileInput = document.getElementById('fileInput');
    elements.uploadArea = document.getElementById('uploadArea');
    elements.fileList = document.getElementById('fileList');
    elements.queryInput = document.getElementById('queryInput');
    elements.analyzeBtn = document.getElementById('analyzeBtn');
    elements.clearBtn = document.getElementById('clearBtn');
    elements.loadingIndicator = document.getElementById('loadingIndicator');
    elements.resultsContainer = document.getElementById('resultsContainer');
    elements.toast = document.getElementById('toast');
    elements.codeDisplayContainer = document.getElementById('codeDisplayContainer'); // 获取新元素
}

function setupEventListeners() {
    // 文件上传相关
    elements.uploadArea.addEventListener('click', () => elements.fileInput.click());
    elements.fileInput.addEventListener('change', handleFileSelect);
    
    // 拖拽上传
    elements.uploadArea.addEventListener('dragover', handleDragOver);
    elements.uploadArea.addEventListener('dragleave', handleDragLeave);
    elements.uploadArea.addEventListener('drop', handleDrop);
    
    // 查询相关
    elements.analyzeBtn.addEventListener('click', handleAnalyze);
    elements.clearBtn.addEventListener('click', clearQuery);
    elements.queryInput.addEventListener('keydown', handleKeyDown);
    
    // Toast关闭
    const toastClose = elements.toast.querySelector('.toast-close');
    toastClose.addEventListener('click', hideToast);
}

// 文件上传处理
function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        uploadFile(file);
    }
}

function handleDragOver(event) {
    event.preventDefault();
    elements.uploadArea.classList.add('dragover');
}

function handleDragLeave(event) {
    event.preventDefault();
    elements.uploadArea.classList.remove('dragover');
}

function handleDrop(event) {
    event.preventDefault();
    elements.uploadArea.classList.remove('dragover');
    
    const file = event.dataTransfer.files[0];
    if (file) {
        uploadFile(file);
    }
}

async function uploadFile(file) {
    // 检查文件类型
    const allowedTypes = ['csv', 'xlsx', 'xls', 'json'];
    const fileExtension = file.name.split('.').pop().toLowerCase();
    
    if (!allowedTypes.includes(fileExtension)) {
        showToast('不支持的文件类型，请上传 CSV、Excel 或 JSON 文件', 'error');
        return;
    }
    
    // 检查文件大小（16MB限制）
    if (file.size > 16 * 1024 * 1024) {
        showToast('文件大小超出限制（最大16MB）', 'error');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        showToast('正在上传文件...', 'info');
        
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast(result.message, 'success');
            refreshFileList();
            elements.fileInput.value = ''; // 清空文件输入
        } else {
            showToast(result.error || '上传失败', 'error');
        }
    } catch (error) {
        console.error('Upload error:', error);
        showToast('上传过程中发生错误', 'error');
    }
}

// 刷新文件列表
async function refreshFileList() {
    try {
        const response = await fetch('/api/files');
        const result = await response.json();
        
        if (result.success) {
            appState.files = result.files;
            renderFileList();
        } else {
            console.error('Failed to load files:', result.error);
            elements.fileList.innerHTML = '<div class="loading">加载文件列表失败</div>';
        }
    } catch (error) {
        console.error('Error loading files:', error);
        elements.fileList.innerHTML = '<div class="loading">加载文件列表失败</div>';
    }
}

function renderFileList() {
    if (appState.files.length === 0) {
        elements.fileList.innerHTML = '<div class="loading">暂无文件</div>';
        return;
    }
    
    const html = appState.files.map(file => {
        const sizeStr = formatFileSize(file.info.size);
        const columnsInfo = file.info.columns 
            ? `${file.info.column_count} 列: ${file.info.columns.slice(0, 3).join(', ')}${file.info.columns.length > 3 ? '...' : ''}` 
            : '';
        
        return `
            <div class="file-item">
                <div class="file-info">
                    <div class="file-name">${file.filename}</div>
                    <div class="file-meta">${sizeStr} ${columnsInfo}</div>
                </div>
                <div class="file-actions">
                    <button class="btn btn-sm btn-danger" onclick="deleteFile('${file.filename}')">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        `;
    }).join('');
    
    elements.fileList.innerHTML = html;
}

// 删除文件
async function deleteFile(filename) {
    if (!confirm(`确定要删除文件 "${filename}" 吗？`)) {
        return;
    }
    
    try {
        const response = await fetch(`/api/files/${encodeURIComponent(filename)}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast(result.message, 'success');
            refreshFileList();
        } else {
            showToast(result.error || '删除失败', 'error');
        }
    } catch (error) {
        console.error('Delete error:', error);
        showToast('删除过程中发生错误', 'error');
    }
}

// 查询处理
function handleKeyDown(event) {
    if (event.ctrlKey && event.key === 'Enter') {
        handleAnalyze();
    }
}

async function handleAnalyze() {
    const query = elements.queryInput.value.trim();
    
    if (!query) {
        showToast('请输入分析需求', 'error');
        return;
    }
    
    if (appState.isAnalyzing) {
        return;
    }
    
    // 专注使用流式分析模式
    if (typeof(EventSource) === "undefined") {
        showToast('您的浏览器不支持流式分析，请升级到现代浏览器', 'error');
        return;
    }
    handleAnalyzeStream();
}

async function handleAnalyzeStream() {
    const query = elements.queryInput.value.trim();
    
    appState.isAnalyzing = true;
    updateAnalyzeButton(true);
    elements.loadingIndicator.style.display = 'none'; // 使用自定义进度显示
    elements.resultsContainer.innerHTML = ''; // 清空旧结果
    elements.codeDisplayContainer.innerHTML = ''; // 清空旧代码
    
    // 创建进度容器
    createProgressContainer();
    
    try {
        // 获取选中的文件（如果文件选择器可用）
        let selectedFiles = [];
        if (window.fileSelector && window.fileSelector.getSelectedFiles) {
            selectedFiles = window.fileSelector.getSelectedFiles();
        }
        
        // 如果没有选择文件，使用所有文件（保持原有行为）
        if (selectedFiles.length === 0) {
            selectedFiles = appState.files.map(f => f.filename);
        }
        
        // 准备URL参数
        const params = new URLSearchParams({
            query: query,
            files: selectedFiles.join(',')
        });
        
        // 创建EventSource来接收流式数据
        const eventSource = new EventSource('/api/analyze-stream?' + params.toString());
        
        let currentResult = {
            query: query,
            code: '',
            execution_result: null,
            report: '',
            timestamp: new Date().toISOString()
        };
        
        eventSource.onmessage = function(event) {
            try {
                const data = JSON.parse(event.data);
                handleStreamData(data, currentResult);
            } catch (error) {
                console.error('Error parsing stream data:', error, event.data);
            }
        };
        
        eventSource.onopen = function(event) {
            console.log('EventSource connected successfully');
        };
        
        eventSource.onerror = function(event) {
            console.error('EventSource failed:', event);
            if (eventSource.readyState === EventSource.CLOSED) {
                console.log('EventSource connection closed');
            }
            eventSource.close();
            appState.isAnalyzing = false;
            updateAnalyzeButton(false);
            showToast('流式连接失败，请重新尝试分析', 'error');
        };
        
        // 设置超时关闭
        setTimeout(() => {
            if (eventSource.readyState !== EventSource.CLOSED) {
                eventSource.close();
                appState.isAnalyzing = false;
                updateAnalyzeButton(false);
                showToast('分析超时，请尝试简化您的分析需求', 'warning');
            }
        }, 600000); // 10分钟超时（给DeepSeek Reasoner更多思考时间）
        
    } catch (error) {
        console.error('Stream analysis error:', error);
        appState.isAnalyzing = false;
        updateAnalyzeButton(false);
        showToast('启动流式分析失败，请检查网络连接后重试', 'error');
    }
}

function updateAnalyzeButton(isLoading) {
    if (isLoading) {
        elements.analyzeBtn.disabled = true;
        elements.analyzeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 分析中...';
    } else {
        elements.analyzeBtn.disabled = false;
        elements.analyzeBtn.innerHTML = '<i class="fas fa-search"></i> 开始分析';
    }
}

function clearQuery() {
    elements.queryInput.value = '';
    elements.queryInput.focus();
}

// 结果渲染
function renderResults() {
    if (appState.results.length === 0) {
        elements.resultsContainer.innerHTML = '<div class="loading">暂无分析结果</div>';
        return;
    }
    
    const latestResult = appState.results[0]; // 只渲染最新的结果
    elements.resultsContainer.innerHTML = ''; // 清空容器，只显示最新结果
    elements.codeDisplayContainer.innerHTML = ''; // 每次渲染新结果时清空代码显示区

    const timestamp = new Date(latestResult.timestamp).toLocaleString('zh-CN');
    let resultHtml = '';
    let codeHtml = '';

    if (latestResult.type === 'success') {
        resultHtml = `
            <div class="result-item">
                <div class="result-header">
                    <div class="result-title">
                        <i class="fas fa-check-circle" style="color: #48bb78; margin-right: 8px;"></i>
                        分析结果
                    </div>
                    <div class="result-timestamp">${timestamp}</div>
                </div>
                <div class="result-content">
                    <div style="margin-bottom: 15px; padding: 10px; background: #f0f4f8; border-radius: 6px; font-size: 0.9rem; color: #4a5568;">
                        <strong>查询:</strong> ${escapeHtml(latestResult.query)}
                    </div>
                    ${parseMarkdown(latestResult.report)}
                </div>
            </div>
        `;
        codeHtml = `
            <div class="panel">
                <div class="panel-header">
                    <h3><i class="fas fa-code"></i> 生成代码</h3>
                </div>
                <div class="code-block-container">
                    <pre><code class="language-python">${escapeHtml(latestResult.code || '无代码')}</code></pre>
                    <div class="code-execution-output">
                        <h4><i class="fas fa-terminal"></i> 代码执行输出</h4>
                        <pre>${escapeHtml(latestResult.execution_result?.stdout || '无标准输出')}</pre>
                        ${latestResult.execution_result?.stderr ? `<h4 style="color: #e53e3e;"><i class="fas fa-exclamation-circle"></i> 错误输出</h4><pre style="color: #e53e3e;">${escapeHtml(latestResult.execution_result.stderr)}</pre>` : ''}
                        ${latestResult.execution_result?.files_created && latestResult.execution_result.files_created.length > 0 ? `<h4><i class="fas fa-file"></i> 生成文件</h4><ul>${latestResult.execution_result.files_created.map(f => `<li><a href="/${f}" target="_blank">${f.replace('outputs/','').replace('models/','')}</a></li>`).join('')}</ul>` : ''}
                    </div>
                </div>
            </div>
        `;

    } else if (latestResult.type === 'error') {
        resultHtml = `
            <div class="result-item">
                <div class="result-header">
                    <div class="result-title">
                        <i class="fas fa-exclamation-triangle" style="color: #ed8936; margin-right: 8px;"></i>
                        分析错误
                    </div>
                    <div class="result-timestamp">${timestamp}</div>
                </div>
                <div class="result-content">
                    <div style="margin-bottom: 15px; padding: 10px; background: #fed7d7; border-radius: 6px; font-size: 0.9rem; color: #c53030;">
                        <strong>查询:</strong> ${escapeHtml(latestResult.query)}
                    </div>
                    <p style="color: #e53e3e;"><strong>错误信息:</strong> ${escapeHtml(latestResult.content)}</p>
                    ${latestResult.error_analysis ? `<h4><i class="fas fa-lightbulb"></i> 错误分析与建议</h4>${parseMarkdown(latestResult.error_analysis)}` : ''}
                </div>
            </div>
        `;
        // 如果有失败的代码或原始LLM响应，也显示出来
        if (latestResult.failed_code || latestResult.llm_raw_response) {
             codeHtml = `
                <div class="panel">
                    <div class="panel-header">
                        <h3><i class="fas fa-code"></i> 失败的代码或LLM响应</h3>
                    </div>
                    <div class="code-block-container">
                        ${latestResult.failed_code ? `<h4><i class="fas fa-bug"></i> 尝试执行的代码</h4><pre><code class="language-python">${escapeHtml(latestResult.failed_code)}</code></pre>` : ''}
                        ${latestResult.execution_error?.stderr ? `<h4 style="color: #e53e3e;"><i class="fas fa-exclamation-circle"></i> 执行错误输出</h4><pre style="color: #e53e3e;">${escapeHtml(latestResult.execution_error.stderr)}</pre>` : ''}
                        ${latestResult.llm_raw_response ? `<h4><i class="fas fa-comment"></i> LLM原始响应 (可能包含未提取的代码)</h4><pre>${escapeHtml(latestResult.llm_raw_response)}</pre>` : ''}
                    </div>
                </div>
             `;
        }
    } else if (latestResult.type === 'error_llm') { // LLM调用失败
        resultHtml = `
            <div class="result-item">
                <div class="result-header">
                    <div class="result-title">
                        <i class="fas fa-robot" style="color: #ef4444; margin-right: 8px;"></i>
                        AI 模型调用失败
                    </div>
                    <div class="result-timestamp">${timestamp}</div>
                </div>
                <div class="result-content">
                    <div style="margin-bottom: 15px; padding: 10px; background: #fed7d7; border-radius: 6px; font-size: 0.9rem; color: #c53030;">
                        <strong>查询:</strong> ${escapeHtml(latestResult.query)}
                    </div>
                    <p style="color: #e53e3e;"><strong>错误信息:</strong> ${escapeHtml(latestResult.content)}</p>
                </div>
            </div>
        `;
    } else if (latestResult.type === 'error_no_code') { // LLM未能生成代码
         resultHtml = `
            <div class="result-item">
                <div class="result-header">
                    <div class="result-title">
                        <i class="fas fa-code-branch" style="color: #f6ad55; margin-right: 8px;"></i>
                        AI 未能生成有效代码
                    </div>
                    <div class="result-timestamp">${timestamp}</div>
                </div>
                <div class="result-content">
                    <div style="margin-bottom: 15px; padding: 10px; background: #fff8e1; border-radius: 6px; font-size: 0.9rem; color: #b78c2e;">
                        <strong>查询:</strong> ${escapeHtml(latestResult.query)}
                    </div>
                    <p style="color: #d69e2e;"><strong>提示:</strong> ${escapeHtml(latestResult.content)}</p>
                    ${latestResult.llm_raw_response ? `<h4><i class="fas fa-comment"></i> LLM原始响应 (可能包含未提取的代码)</h4><pre>${escapeHtml(latestResult.llm_raw_response)}</pre>` : ''}
                </div>
            </div>
        `;
    } else if (latestResult.type === 'execution_error') { // 代码执行失败但生成了代码
        resultHtml = `
            <div class="result-item">
                <div class="result-header">
                    <div class="result-title">
                        <i class="fas fa-exclamation-circle" style="color: #e53e3e; margin-right: 8px;"></i>
                        代码执行失败
                    </div>
                    <div class="result-timestamp">${timestamp}</div>
                </div>
                <div class="result-content">
                    <div style="margin-bottom: 15px; padding: 10px; background: #fed7d7; border-radius: 6px; font-size: 0.9rem; color: #c53030;">
                        <strong>查询:</strong> ${escapeHtml(latestResult.query)}
                    </div>
                    <p style="color: #e53e3e;"><strong>执行错误:</strong> ${escapeHtml(latestResult.content)}</p>
                    ${latestResult.error_analysis ? `<h4><i class="fas fa-lightbulb"></i> 错误分析与建议</h4><div style="background: #f7fafc; padding: 10px; border-radius: 6px;">${parseMarkdown(latestResult.error_analysis.content || latestResult.error_analysis)}</div>` : ''}
                </div>
            </div>
        `;
        
        // 显示生成的代码
        if (latestResult.code) {
            codeHtml = `
                <div class="panel">
                    <div class="panel-header">
                        <h3><i class="fas fa-code"></i> AI生成的代码（执行失败）</h3>
                    </div>
                    <div class="code-block-container">
                        <pre><code class="language-python">${escapeHtml(latestResult.code)}</code></pre>
                        <div class="code-execution-output">
                            <h4 style="color: #e53e3e;"><i class="fas fa-exclamation-triangle"></i> 执行错误信息</h4>
                            <pre style="color: #e53e3e;">${escapeHtml(latestResult.execution_error?.error || latestResult.execution_error?.stderr || '未知执行错误')}</pre>
                            ${latestResult.execution_error?.stdout ? `<h4><i class="fas fa-terminal"></i> 部分输出</h4><pre>${escapeHtml(latestResult.execution_error.stdout)}</pre>` : ''}
                        </div>
                    </div>
                </div>
            `;
        }
    }

    elements.resultsContainer.innerHTML = resultHtml;
    if (codeHtml) {
        elements.codeDisplayContainer.innerHTML = codeHtml;
    }
}

// 工具函数
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function parseMarkdown(markdown) {
    // 简单的 Markdown 解析器
    let html = escapeHtml(markdown);
    
    // 标题
    html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>');
    html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>');
    html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>');
    
    // 粗体
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    
    // 代码块
    html = html.replace(/```[\s\S]*?```/g, function(match) {
        const code = match.slice(3, -3).trim();
        return `<pre><code>${escapeHtml(code)}</code></pre>`;
    });
    
    // 行内代码
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
    
    // 图片
    html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" />');
    
    // 链接
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank">$1</a>');
    
    // 段落
    html = html.replace(/\n\n/g, '</p><p>');
    html = '<p>' + html + '</p>';
    
    // 列表
    html = html.replace(/<p>-\s(.+?)<\/p>/g, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>');
    
    return html;
}

function setQuery(text) {
    elements.queryInput.value = text;
    elements.queryInput.focus();
}

function showToast(message, type = 'info') {
    const toastMessage = elements.toast.querySelector('.toast-message');
    toastMessage.textContent = message;
    
    // 清除旧的类型类
    elements.toast.classList.remove('success', 'error', 'info');
    elements.toast.classList.add(type, 'show');
    
    // 自动隐藏
    setTimeout(() => {
        hideToast();
    }, 4000);
}

function hideToast() {
    elements.toast.classList.remove('show');
}

// 流式分析相关函数
function createProgressContainer() {
    const progressHtml = `
        <div id="streamProgress" class="stream-progress">
            <div class="progress-header">
                <h4><i class="fas fa-tasks"></i> 实时分析进度</h4>
            </div>
            <div class="progress-steps">
                <div class="progress-step" id="step-1">
                    <div class="step-icon"><i class="fas fa-circle-notch"></i></div>
                    <div class="step-content">
                        <div class="step-title">准备数据文件</div>
                        <div class="step-details">等待中...</div>
                    </div>
                </div>
                <div class="progress-step" id="step-2">
                    <div class="step-icon"><i class="fas fa-circle-notch"></i></div>
                    <div class="step-content">
                        <div class="step-title">AI生成代码</div>
                        <div class="step-details">等待中...</div>
                        <div class="deepseek-thinking" id="deepseek-thinking-2" style="display: none;">
                            <div class="thinking-header">🤖 DeepSeek AI 正在思考...</div>
                            <div class="thinking-content"></div>
                        </div>
                    </div>
                </div>
                <div class="progress-step" id="step-3">
                    <div class="step-icon"><i class="fas fa-circle-notch"></i></div>
                    <div class="step-content">
                        <div class="step-title">执行分析</div>
                        <div class="step-details">等待中...</div>
                    </div>
                </div>
                <div class="progress-step" id="step-4">
                    <div class="step-icon"><i class="fas fa-circle-notch"></i></div>
                    <div class="step-content">
                        <div class="step-title">生成报告</div>
                        <div class="step-details">等待中...</div>
                        <div class="deepseek-thinking" id="deepseek-thinking-4" style="display: none;">
                            <div class="thinking-header">🤖 DeepSeek AI 正在思考...</div>
                            <div class="thinking-content"></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    elements.resultsContainer.innerHTML = progressHtml;
}

function updateProgressStep(stepNum, status, message, details) {
    const stepElement = document.getElementById(`step-${stepNum}`);
    if (!stepElement) return;
    
    const iconElement = stepElement.querySelector('.step-icon i');
    const titleElement = stepElement.querySelector('.step-title');
    const detailsElement = stepElement.querySelector('.step-details');
    
    // 更新状态样式
    stepElement.className = `progress-step ${status}`;
    
    // 更新图标
    switch(status) {
        case 'active':
            iconElement.className = 'fas fa-spinner fa-spin';
            break;
        case 'completed':
            iconElement.className = 'fas fa-check-circle';
            break;
        case 'error':
            iconElement.className = 'fas fa-exclamation-circle';
            break;
        default:
            iconElement.className = 'fas fa-circle-notch';
    }
    
    // 更新文本
    if (message) titleElement.textContent = message;
    if (details) detailsElement.textContent = details;
}

function handleStreamData(data, currentResult) {
    console.log('Stream data received:', data);
    
    switch(data.type) {
        case 'start':
            showToast(data.message, 'info');
            break;
            
        case 'deepseek_thinking':
            handleDeepSeekThinking(data);
            break;
            
        case 'deepseek_complete':
            handleDeepSeekComplete(data);
            break;
            
        case 'deepseek_error':
            handleDeepSeekError(data);
            break;
            
        case 'progress':
            const stepNum = data.step ? data.step.split('/')[0] : 1;
            updateProgressStep(stepNum, 'active', data.message, data.details);
            
            // 保存数据到当前结果
            if (data.code) {
                currentResult.code = data.code;
            }
            if (data.execution_result) {
                currentResult.execution_result = data.execution_result;
            }
            break;
            
        case 'result':
            const finalStepNum = data.step ? data.step.split('/')[0] : 4;
            updateProgressStep(finalStepNum, 'completed', data.message, data.details);
            
            // 保存最终结果
            Object.assign(currentResult, data.data);
            
            // 显示最终结果
            setTimeout(() => {
                appState.results.unshift({
                    type: 'success',
                    ...currentResult
                });
                renderResults();
                showToast('✅ 分析完成！', 'success');
                
                // 清理
                appState.isAnalyzing = false;
                updateAnalyzeButton(false);
            }, 1000);
            break;
            
        case 'error':
            const errorStepNum = data.step ? data.step.split('/')[0] : 1;
            updateProgressStep(errorStepNum, 'error', '❌ ' + data.message, '发生错误');
            
            showToast(data.message, 'error');
            
            // 显示错误结果，但保持步骤显示
            setTimeout(() => {
                appState.results.unshift({
                    type: 'error',
                    query: currentResult.query,
                    content: data.message,
                    error: data.error,
                    timestamp: new Date().toISOString()
                });
                renderResults();
                
                // 清理
                appState.isAnalyzing = false;
                updateAnalyzeButton(false);
            }, 1000);
            break;
            
        case 'execution_error':
            const execErrorStepNum = data.step ? data.step.split('/')[0] : 3;
            updateProgressStep(execErrorStepNum, 'error', '❌ ' + data.message, '代码执行失败');
            
            showToast(data.message, 'error');
            
            // 保存代码到当前结果，但不立即清空步骤
            if (data.code) {
                currentResult.code = data.code;
            }
            
            // 不立即跳转，让用户能看到生成的代码
            break;
            
        case 'error_analysis':
            showToast('🔍 错误分析完成', 'info');
            
            // 保存分析结果和代码
            if (data.code) {
                currentResult.code = data.code;
            }
            
            // 不清空进度显示，而是在下方添加错误信息和生成的代码
            setTimeout(() => {
                showExecutionErrorWithCode({
                    query: currentResult.query,
                    content: data.message,
                    error_analysis: data.analysis,
                    code: currentResult.code,
                    execution_error: data.execution_error
                });
                
                // 清理
                appState.isAnalyzing = false;
                updateAnalyzeButton(false);
            }, 1000);
            break;
            
        case 'complete':
            showToast(data.message, 'success');
            break;
    }
}

// DeepSeek 实时响应处理函数
function handleDeepSeekThinking(data) {
    const stepNum = data.step ? data.step.split('/')[0] : 2;
    const thinkingElement = document.getElementById(`deepseek-thinking-${stepNum}`);
    
    if (thinkingElement) {
        const contentElement = thinkingElement.querySelector('.thinking-content');
        
        // 显示思考框
        thinkingElement.style.display = 'block';
        
        // 更新内容（累积显示）
        if (data.accumulated) {
            // 显示累积的完整内容，但限制显示长度避免UI卡顿
            const maxLength = 500;
            let displayText = data.accumulated;
            if (displayText.length > maxLength) {
                displayText = displayText.substring(displayText.length - maxLength) + '...';
            }
            contentElement.textContent = displayText;
        } else if (data.chunk) {
            // 追加新的内容块
            contentElement.textContent += data.chunk;
        }
        
        // 自动滚动到底部
        contentElement.scrollTop = contentElement.scrollHeight;
    }
}

function handleDeepSeekComplete(data) {
    const stepNum = data.step ? data.step.split('/')[0] : 2;
    const thinkingElement = document.getElementById(`deepseek-thinking-${stepNum}`);
    
    if (thinkingElement) {
        const headerElement = thinkingElement.querySelector('.thinking-header');
        headerElement.innerHTML = '✅ DeepSeek AI 思考完成';
        
        // 可选：几秒后隐藏思考框
        setTimeout(() => {
            thinkingElement.style.display = 'none';
        }, 3000);
    }
    
    // 显示完成提示
    if (data.message) {
        showToast(data.message, 'success');
    }
}

function handleDeepSeekError(data) {
    const stepNum = data.step ? data.step.split('/')[0] : 2;
    const thinkingElement = document.getElementById(`deepseek-thinking-${stepNum}`);
    
    if (thinkingElement) {
        const headerElement = thinkingElement.querySelector('.thinking-header');
        const contentElement = thinkingElement.querySelector('.thinking-content');
        
        headerElement.innerHTML = '❌ DeepSeek AI 遇到错误';
        contentElement.textContent = data.error || data.message || '未知错误';
        
        // 显示错误样式
        thinkingElement.classList.add('error');
    }
    
    // 显示错误提示
    if (data.message) {
        showToast(data.message, 'error');
    }
}

// 显示执行错误和生成的代码（保持步骤进度可见）
function showExecutionErrorWithCode(errorData) {
    const timestamp = new Date().toISOString();
    
    // 在进度条下方添加错误信息区域
    const errorHtml = `
        <div class="execution-error-section" style="margin-top: 20px;">
            <div class="panel" style="border: 2px solid #f56565; background: #fed7d7;">
                <div class="panel-header" style="background: #f56565; color: white;">
                    <h3><i class="fas fa-exclamation-circle"></i> 代码执行失败</h3>
                </div>
                <div style="padding: 15px;">
                    <div style="margin-bottom: 15px; padding: 10px; background: #fff5f5; border-radius: 6px; border-left: 4px solid #e53e3e;">
                        <strong style="color: #e53e3e;">查询:</strong> ${escapeHtml(errorData.query)}
                    </div>
                    <p style="color: #e53e3e; margin-bottom: 15px;"><strong>执行错误:</strong> ${escapeHtml(errorData.content)}</p>
                    ${errorData.error_analysis ? `
                        <div style="background: #f7fafc; padding: 15px; border-radius: 8px; border-left: 4px solid #3182ce;">
                            <h4 style="color: #3182ce; margin-bottom: 10px;"><i class="fas fa-lightbulb"></i> 错误分析与建议</h4>
                            <div>${parseMarkdown(errorData.error_analysis.content || errorData.error_analysis)}</div>
                        </div>
                    ` : ''}
                </div>
            </div>
            
            ${errorData.code ? `
                <div class="panel" style="margin-top: 15px;">
                    <div class="panel-header">
                        <h3><i class="fas fa-code"></i> AI生成的代码（可复制调试）</h3>
                    </div>
                    <div class="code-block-container">
                        <pre><code class="language-python" style="background: #f7fafc;">${escapeHtml(errorData.code)}</code></pre>
                        <div class="code-execution-output">
                            <h4 style="color: #e53e3e;"><i class="fas fa-exclamation-triangle"></i> 执行错误详情</h4>
                            <pre style="color: #e53e3e; background: #fed7d7; padding: 10px; border-radius: 4px;">${escapeHtml(errorData.execution_error?.error || errorData.execution_error?.stderr || '未知执行错误')}</pre>
                            ${errorData.execution_error?.stdout ? `<h4><i class="fas fa-terminal"></i> 部分执行输出</h4><pre style="background: #f0fff4; padding: 10px; border-radius: 4px;">${escapeHtml(errorData.execution_error.stdout)}</pre>` : ''}
                        </div>
                    </div>
                </div>
            ` : ''}
        </div>
    `;
    
    // 将错误信息添加到进度容器下方
    elements.resultsContainer.insertAdjacentHTML('beforeend', errorHtml);
}

// 用户相关功能
async function loadUserInfo() {
    try {
        const response = await fetch('/auth/user-info');
        const result = await response.json();
        
        if (result.success) {
            const user = result.user;
            document.getElementById('currentUser').textContent = user.username;
            
            // 如果是管理员，显示管理按钮
            if (user.role === 'admin') {
                document.getElementById('adminBtn').style.display = 'inline-block';
            }
        } else {
            // 如果获取用户信息失败，重定向到登录页面
            window.location.href = '/auth/login';
        }
    } catch (error) {
        console.error('Load user info error:', error);
        window.location.href = '/auth/login';
    }
}

async function logout() {
    try {
        const response = await fetch('/auth/logout', {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.success) {
            window.location.href = '/auth/login';
        } else {
            showToast('退出登录失败', 'error');
        }
    } catch (error) {
        console.error('Logout error:', error);
        showToast('网络错误，请重试', 'error');
    }
}

function goToAdmin() {
    window.location.href = '/auth/admin';
}

// 暴露全局函数供HTML使用
window.refreshFileList = refreshFileList;
window.deleteFile = deleteFile;
window.setQuery = setQuery;
window.logout = logout;
window.goToAdmin = goToAdmin;
