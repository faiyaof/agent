// 文件选择器功能
class FileSelector {
    constructor() {
        this.selectedFiles = [];
        this.init();
    }
    
    init() {
        this.createFileSelector();
        this.bindEvents();
    }
    
    createFileSelector() {
        // 在文件列表区域添加文件选择器
        const fileListSection = document.querySelector('.file-list-section');
        if (fileListSection) {
            const fileSelectorHTML = `
                <div class="file-selector-section">
                    <div class="section-header">
                        <h4>选择分析文件</h4>
                        <button class="btn btn-sm btn-secondary" onclick="fileSelector.clearSelection()">
                            <i class="fas fa-times"></i> 清空选择
                        </button>
                    </div>
                    <div class="file-selector">
                        <div class="selected-files" id="selectedFiles">
                            <div class="no-files">请选择要分析的数据文件</div>
                        </div>
                        <div class="file-actions">
                            <button class="btn btn-primary" onclick="fileSelector.selectAllFiles()">
                                <i class="fas fa-check-square"></i> 全选
                            </button>
                            <button class="btn btn-secondary" onclick="fileSelector.selectNone()">
                                <i class="fas fa-square"></i> 全不选
                            </button>
                        </div>
                    </div>
                </div>
            `;
            
            fileListSection.insertAdjacentHTML('afterbegin', fileSelectorHTML);
        }
    }
    
    bindEvents() {
        // 监听文件列表更新
        const originalRefreshFileList = window.refreshFileList;
        if (originalRefreshFileList) {
            window.refreshFileList = () => {
                originalRefreshFileList();
                this.updateFileSelector();
            };
        }
    }
    
    updateFileSelector() {
        const selectedFilesDiv = document.getElementById('selectedFiles');
        if (!selectedFilesDiv) return;
        
        // 获取所有可用文件
        const fileItems = document.querySelectorAll('.file-item');
        const availableFiles = Array.from(fileItems).map(item => {
            const fileName = item.querySelector('.file-name').textContent;
            const fileInfo = item.querySelector('.file-meta').textContent;
            return { fileName, fileInfo };
        });
        
        if (availableFiles.length === 0) {
            selectedFilesDiv.innerHTML = '<div class="no-files">暂无可用文件，请先上传数据文件</div>';
            return;
        }
        
        // 渲染文件选择器
        const fileSelectorHTML = availableFiles.map(file => {
            const isSelected = this.selectedFiles.includes(file.fileName);
            return `
                <div class="file-selector-item ${isSelected ? 'selected' : ''}" onclick="fileSelector.toggleFile('${file.fileName}')">
                    <div class="file-checkbox">
                        <i class="fas fa-${isSelected ? 'check-square' : 'square'}"></i>
                    </div>
                    <div class="file-info">
                        <div class="file-name">${file.fileName}</div>
                        <div class="file-meta">${file.fileInfo}</div>
                    </div>
                </div>
            `;
        }).join('');
        
        selectedFilesDiv.innerHTML = fileSelectorHTML;
    }
    
    toggleFile(fileName) {
        const index = this.selectedFiles.indexOf(fileName);
        if (index > -1) {
            this.selectedFiles.splice(index, 1);
        } else {
            this.selectedFiles.push(fileName);
        }
        this.updateFileSelector();
        this.updateAnalysisButton();
    }
    
    selectAllFiles() {
        const fileItems = document.querySelectorAll('.file-item');
        this.selectedFiles = Array.from(fileItems).map(item => 
            item.querySelector('.file-name').textContent
        );
        this.updateFileSelector();
        this.updateAnalysisButton();
    }
    
    selectNone() {
        this.selectedFiles = [];
        this.updateFileSelector();
        this.updateAnalysisButton();
    }
    
    clearSelection() {
        this.selectedFiles = [];
        this.updateFileSelector();
        this.updateAnalysisButton();
    }
    
    updateAnalysisButton() {
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn) {
            if (this.selectedFiles.length > 0) {
                analyzeBtn.disabled = false;
                analyzeBtn.innerHTML = `<i class="fas fa-search"></i> 开始分析 (${this.selectedFiles.length}个文件)`;
            } else {
                analyzeBtn.disabled = false;
                analyzeBtn.innerHTML = '<i class="fas fa-search"></i> 开始分析';
            }
        }
    }
    
    getSelectedFiles() {
        return this.selectedFiles;
    }
}

// 创建全局文件选择器实例
window.fileSelector = new FileSelector();

// 添加CSS样式
const style = document.createElement('style');
style.textContent = `
    .file-selector-section {
        margin-bottom: 20px;
        padding: 15px;
        background: #f7fafc;
        border-radius: 8px;
        border: 1px solid #e2e8f0;
    }
    
    .file-selector-section .section-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 15px;
    }
    
    .file-selector-section h4 {
        margin: 0;
        color: #2d3748;
        font-size: 14px;
    }
    
    .file-selector {
        background: white;
        border-radius: 6px;
        border: 1px solid #e2e8f0;
    }
    
    .selected-files {
        max-height: 200px;
        overflow-y: auto;
        padding: 10px;
    }
    
    .file-selector-item {
        display: flex;
        align-items: center;
        padding: 8px 12px;
        border-radius: 6px;
        cursor: pointer;
        transition: all 0.2s ease;
        margin-bottom: 5px;
    }
    
    .file-selector-item:hover {
        background: #f7fafc;
    }
    
    .file-selector-item.selected {
        background: #e6fffa;
        border: 1px solid #81e6d9;
    }
    
    .file-checkbox {
        margin-right: 10px;
        color: #4a5568;
    }
    
    .file-selector-item.selected .file-checkbox {
        color: #319795;
    }
    
    .file-info {
        flex: 1;
    }
    
    .file-info .file-name {
        font-weight: 500;
        color: #2d3748;
        font-size: 14px;
    }
    
    .file-info .file-meta {
        color: #718096;
        font-size: 12px;
        margin-top: 2px;
    }
    
    .file-actions {
        display: flex;
        gap: 10px;
        padding: 10px;
        border-top: 1px solid #e2e8f0;
        background: #f7fafc;
    }
    
    .file-actions .btn {
        padding: 6px 12px;
        font-size: 12px;
    }
    
    .no-files {
        text-align: center;
        color: #718096;
        padding: 20px;
        font-style: italic;
    }
`;
document.head.appendChild(style);




