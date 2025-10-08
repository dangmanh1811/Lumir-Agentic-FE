// ===========================
// Global Variables
// ===========================
let currentMode = 'agent'; // 'agent' or 'chat'
let currentSessionId = null; // Stable per conversation
let userInfo = null;
let isStreaming = false;
let messageHistory = [];
let conversations = [];
let activeConversationId = null; // Track active conversation
let favorites = [];
let currentTheme = 'light'; // 'light' or 'dark'

// ===========================
// Initialize App
// ===========================
document.addEventListener('DOMContentLoaded', async function() {
    // Load theme preference
    loadThemePreference();
    
    // Check if user info exists in localStorage
    userInfo = loadUserInfo();
    
    if (userInfo) {
        // User info exists, show main app
        showMainApp();
        updateUserDisplay();
        loadConversations();
        // Ensure we always have an active conversation with a stable session id
        await ensureActiveConversation();
    } else {
        // Show welcome modal
        showWelcomeModal();
    }
    
    // Check API connection
    checkAPIConnection();
});

// ===========================
// Welcome Modal Functions
// ===========================
function showWelcomeModal() {
    document.getElementById('welcomeModal').style.display = 'flex';
    document.getElementById('appContainer').style.display = 'none';
}

function showMainApp() {
    document.getElementById('welcomeModal').style.display = 'none';
    document.getElementById('appContainer').style.display = 'flex';
}

async function startChat() {
    const name = document.getElementById('userName').value.trim();
    const birthday = document.getElementById('userBirthday').value;
    const account = document.getElementById('userAccount').value.trim();
    
    // Validate inputs
    if (!name || !birthday || !account) {
        showNotification('Vui lòng điền đầy đủ thông tin', 'error');
        return;
    }
    
    // Save user info
    userInfo = {
        name: name,
        birthday: birthday,
        account: account,
        createdAt: new Date().toISOString()
    };
    
    saveUserInfo(userInfo);
    
    // Show main app
    showMainApp();
    updateUserDisplay();
    
    // Ensure a default conversation/session exists tied to this user
    loadConversations();
    await ensureActiveConversation(true);
    
    showNotification(`Chào mừng ${name}!`, 'success');
}

// ===========================
// User Info Management
// ===========================
function saveUserInfo(info) {
    try {
        localStorage.setItem('lumir_user_info', JSON.stringify(info));
    } catch (error) {
        console.error('Failed to save user info:', error);
    }
}

function loadUserInfo() {
    try {
        const saved = localStorage.getItem('lumir_user_info');
        return saved ? JSON.parse(saved) : null;
    } catch (error) {
        console.error('Failed to load user info:', error);
        return null;
    }
}

function updateUserDisplay() {
    if (userInfo) {
        document.getElementById('userNameDisplay').textContent = userInfo.name;
        
        // Update settings panel if it exists
        const settingsUserInfo = document.getElementById('settingsUserInfo');
        if (settingsUserInfo) {
            settingsUserInfo.textContent = `${userInfo.name} - ${userInfo.account}`;
        }
        
        const settingsSessionId = document.getElementById('settingsSessionId');
        if (settingsSessionId && currentSessionId) {
            settingsSessionId.textContent = currentSessionId.substring(0, 16) + '...';
        }
    }
}

function resetApp() {
    if (confirm('Bạn có chắc muốn đăng xuất? Lịch sử trò chuyện sẽ bị xóa.')) {
        localStorage.removeItem('lumir_user_info');
        messageHistory = [];
        conversations = [];
        favorites = [];
        currentSessionId = null;
        userInfo = null;
        
        // Clear messages
        const messagesContainer = document.getElementById('messagesContainer');
        if (messagesContainer) {
            messagesContainer.innerHTML = '';
        }
        showEmptyState();
        
        // Close settings if open
        closeSettings();
        
        // Show welcome modal
        showWelcomeModal();
        
        showNotification('Đã đăng xuất thành công', 'success');
    }
}

// ===========================
// Mode Switching
// ===========================
function switchMode(mode) {
    currentMode = mode;
    
    // Update button states
    const agentBtn = document.getElementById('agentModeBtn');
    const chatBtn = document.getElementById('chatModeBtn');
    
    if (mode === 'agent') {
        agentBtn.classList.add('active');
        chatBtn.classList.remove('active');
    } else {
        chatBtn.classList.add('active');
        agentBtn.classList.remove('active');
    }
    
    showNotification(`Đã chuyển sang ${mode === 'agent' ? 'Agent Mode' : 'Chat Mode'}`, 'info');
}

// ===========================
// Conversations Management
// ===========================
function loadConversations() {
    // Load from localStorage or API
    const saved = localStorage.getItem('lumir_conversations');
    if (saved) {
        try {
            conversations = JSON.parse(saved);
            renderConversations();
        } catch (error) {
            console.error('Failed to load conversations:', error);
        }
    }
}

function saveConversations() {
    try {
        localStorage.setItem('lumir_conversations', JSON.stringify(conversations));
    } catch (error) {
        console.error('Failed to save conversations:', error);
    }
}

async function ensureActiveConversation(forceCreate = false) {
    if (!Array.isArray(conversations)) {
        conversations = [];
    }
    if (conversations.length === 0 || forceCreate) {
        const convId = `conv_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
        // Create session via backend API
        let sessionId = null;
        try {
            const userId = userInfo && userInfo.account ? `user_${userInfo.account}` : `user_${Date.now()}`;
            const sessionData = await API.createSession(userId);
            sessionId = sessionData.session_id;
            console.log('Created session via API:', sessionId);
        } catch (error) {
            console.error('Failed to create session via API, using fallback:', error);
            // Fallback to local generation if API fails
            sessionId = generateSessionId();
        }
        const conv = { id: convId, title: 'New conversation', sessionId: sessionId, createdAt: Date.now() };
        conversations.unshift(conv);
        saveConversations();
    }
    if (!activeConversationId && conversations.length > 0) {
        activeConversationId = conversations[0].id;
        currentSessionId = conversations[0].sessionId;
    }
}

function renderConversations() {
    const recentsList = document.getElementById('recentsList');
    if (!recentsList) return;
    
    recentsList.innerHTML = '';
    
    conversations.slice(0, 10).forEach(conv => {
        const item = document.createElement('div');
        item.className = 'conversation-item';
        
        // Add active class if this is the active conversation
        if (conv.id === activeConversationId) {
            item.classList.add('active');
        }
        
        // Create title span
        const titleSpan = document.createElement('span');
        titleSpan.className = 'conversation-title';
        titleSpan.textContent = conv.title || 'New conversation';
        titleSpan.onclick = () => loadConversation(conv.id);
        
        // Create delete button
        const deleteBtn = document.createElement('button');
        deleteBtn.className = 'conversation-delete-btn';
        deleteBtn.innerHTML = '<i class="fas fa-trash"></i>';
        deleteBtn.title = 'Xóa cuộc trò chuyện';
        deleteBtn.onclick = (e) => {
            e.stopPropagation();
            deleteConversation(conv.id, conv.sessionId);
        };
        
        item.appendChild(titleSpan);
        item.appendChild(deleteBtn);
        recentsList.appendChild(item);
    });
}

async function createNewConversation() {
    // Clear current messages
    const messagesContainer = document.getElementById('messagesContainer');
    if (messagesContainer) {
        messagesContainer.innerHTML = '';
    }
    
    // Show empty state
    showEmptyState();
    
    // Create new conversation with session created via backend API
    const convId = `conv_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    let sessionId = null;
    
    try {
        const userId = userInfo && userInfo.account ? `user_${userInfo.account}` : `user_${Date.now()}`;
        const sessionData = await API.createSession(userId);
        sessionId = sessionData.session_id;
        console.log('Created new session via API:', sessionId);
        showNotification('Cuộc trò chuyện mới đã được tạo', 'success');
    } catch (error) {
        console.error('Failed to create session via API, using fallback:', error);
        sessionId = generateSessionId();
        showNotification('Cuộc trò chuyện mới đã được tạo (offline mode)', 'warning');
    }
    
    const conversation = { id: convId, title: 'New conversation', sessionId: sessionId, createdAt: Date.now() };
    conversations.unshift(conversation);
    saveConversations();
    
    activeConversationId = convId;
    currentSessionId = sessionId;
    messageHistory = [];
    renderConversations();
}

function loadConversation(convId) {
    // Switch to an existing conversation and reuse its stable session id
    const conv = conversations.find(c => c.id === convId);
    if (!conv) return;
    
    activeConversationId = convId;
    currentSessionId = conv.sessionId;
    
    // Clear current messages
    const messagesContainer = document.getElementById('messagesContainer');
    if (messagesContainer) {
        messagesContainer.innerHTML = '';
    }
    
    // Show empty state
    showEmptyState();
    
    // Update UI
    renderConversations();
    updateUserDisplay();
    
    showNotification('Đã chuyển cuộc trò chuyện', 'info');
}

async function deleteConversation(convId, sessionId) {
    // Confirm deletion
    if (!confirm('Bạn có chắc muốn xóa cuộc trò chuyện này?')) {
        return;
    }
    
    try {
        // Find conversation index
        const convIndex = conversations.findIndex(c => c.id === convId);
        if (convIndex === -1) {
            showNotification('Không tìm thấy cuộc trò chuyện', 'error');
            return;
        }
        
        // Call backend API to delete session
        if (sessionId && userInfo) {
            try {
                const userId = userInfo.account ? `user_${userInfo.account}` : `user_${Date.now()}`;
                await API.deleteSession(userId, sessionId);
                console.log('Deleted session from backend:', sessionId);
            } catch (error) {
                console.error('Failed to delete session from backend:', error);
                // Continue with local deletion even if backend fails
            }
        }
        
        // Remove from conversations array
        conversations.splice(convIndex, 1);
        saveConversations();
        
        // If deleted conversation was active, switch to another or create new
        if (activeConversationId === convId) {
            if (conversations.length > 0) {
                // Switch to the most recent conversation
                activeConversationId = conversations[0].id;
                currentSessionId = conversations[0].sessionId;
            } else {
                // Create a new conversation
                await createNewConversation();
            }
            
            // Clear messages
            const messagesContainer = document.getElementById('messagesContainer');
            if (messagesContainer) {
                messagesContainer.innerHTML = '';
            }
            showEmptyState();
        }
        
        // Update UI
        renderConversations();
        updateUserDisplay();
        
        showNotification('Đã xóa cuộc trò chuyện', 'success');
        
    } catch (error) {
        console.error('Error deleting conversation:', error);
        showNotification('Không thể xóa cuộc trò chuyện', 'error');
    }
}

// ===========================
// Message Handling
// ===========================
function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

function autoResize(textarea) {
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 150) + 'px';
}

async function sendMessage() {
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    
    if (!message || isStreaming) {
        return;
    }
    
    // Hide empty state if visible
    hideEmptyState();
    
    // Add user message to UI
    addMessageToUI(message, 'user');
    
    // Clear input
    input.value = '';
    input.style.height = 'auto';
    
    // Show typing indicator
    showTypingIndicator();
    
    // Disable send button
    isStreaming = true;
    updateSendButton(true);
    
    try {
        if (currentMode === 'agent') {
            await sendMessageToAgentAPI(message);
        } else {
            await sendMessageToChatAPI(message);
        }
    } catch (error) {
        console.error('Error sending message:', error);
        hideTypingIndicator();
        
        // Show error message
        addMessageToUI('Xin lỗi, đã có lỗi xảy ra. Vui lòng thử lại sau.', 'assistant');
        showNotification('Không thể kết nối với API. Vui lòng kiểm tra cấu hình.', 'error');
    } finally {
        isStreaming = false;
        updateSendButton(false);
    }
}

async function sendMessageToAgentAPI(message) {
    try {
        // Ensure we have a valid session ID before sending
        if (!currentSessionId) {
            console.warn('No session ID available, creating new session...');
            await ensureActiveConversation(true);
        }
        
        console.log('Sending message with session_id:', currentSessionId);
        
        const response = await fetch(`${API_CONFIG.baseUrl}/api/v1/agent/call/stream`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${API_CONFIG.llm.apiKey}`
            },
            body: JSON.stringify({
                message: message,
                session_id: currentSessionId,
                user_info: {
                    name: userInfo.name,
                    account_number: userInfo.account,
                    date_of_birth: formatDateForAPI(userInfo.birthday),
                    language: 'vi'
                }
            })
        });

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        // Handle streaming response
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let assistantMessage = '';
        let messageElement = null;

        while (true) {
            const { done, value } = await reader.read();
            
            if (done) {
                break;
            }

            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.substring(6));
                        
                        if (data.type === 'metadata') {
                            // Update session ID if it was created or changed by backend
                            if (data.data.session_id && data.data.session_id !== currentSessionId) {
                                console.log('Session ID updated from backend:', currentSessionId, '->', data.data.session_id);
                                currentSessionId = data.data.session_id;
                                
                                // Update the active conversation with the correct session ID
                                if (activeConversationId) {
                                    const conv = conversations.find(c => c.id === activeConversationId);
                                    if (conv) {
                                        conv.sessionId = currentSessionId;
                                        saveConversations();
                                    }
                                }
                                
                                updateUserDisplay();
                            }
                            
                            // Hide typing indicator and create message element
                            hideTypingIndicator();
                            messageElement = addMessageToUI('', 'assistant', true);
                            
                        } else if (data.type === 'status') {
                            // Show thinking/processing status with three dots
                            console.log('Status received:', data.content);
                            if (messageElement) {
                                updateMessageWithThinking(messageElement, data.content);
                            }
                            
                        } else if (data.type === 'content') {
                            // Append content to message
                            assistantMessage += data.content;
                            if (messageElement) {
                                updateMessageContent(messageElement, assistantMessage, true);
                            }
                            
                        } else if (data.type === 'tool_call') {
                            // Show tool usage
                            console.log('Tool used:', data.tool_name);
                            
                        } else if (data.type === 'final_metadata') {
                            // Final metadata received - remove cursor
                            if (messageElement && assistantMessage) {
                                updateMessageContent(messageElement, assistantMessage, false);
                            }
                            console.log('Final metadata:', data.data);
                            
                        } else if (data.type === 'done') {
                            // Stream completed - ensure cursor is removed
                            if (messageElement && assistantMessage) {
                                updateMessageContent(messageElement, assistantMessage, false);
                            }
                            console.log('Stream completed');
                            
                        } else if (data.type === 'error') {
                            throw new Error(data.content);
                        }
                    } catch (parseError) {
                        console.error('Error parsing stream data:', parseError);
                    }
                }
            }
        }

        // Save to message history
        messageHistory.push({
            role: 'user',
            content: message
        });
        messageHistory.push({
            role: 'assistant',
            content: assistantMessage
        });

    } catch (error) {
        console.error('Error in agent API call:', error);
        throw error;
    }
}

async function sendMessageToChatAPI(message) {
    // For chat mode, simple response
    hideTypingIndicator();
    
    // Simulate API delay
    await new Promise(resolve => setTimeout(resolve, 1000));
    
    const response = `Đây là Chat Mode. Bạn đã nói: "${message}". 
    
Chat Mode cung cấp phản hồi nhanh và đơn giản hơn. Để có câu trả lời chi tiết hơn với khả năng sử dụng công cụ, vui lòng chuyển sang Agent Mode.`;
    
    addMessageToUI(response, 'assistant');
    
    // Save to message history
    messageHistory.push({
        role: 'user',
        content: message
    });
    messageHistory.push({
        role: 'assistant',
        content: response
    });
}

// ===========================
// UI Helper Functions
// ===========================
function addMessageToUI(content, role, streaming = false) {
    const messagesContainer = document.getElementById('messagesContainer');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    const avatar = document.createElement('div');
    avatar.className = role === 'user' ? 'message-avatar user-avatar' : 'message-avatar assistant-avatar';
    avatar.innerHTML = role === 'user' ? '<i class="fas fa-user"></i>' : '<i class="fas fa-sparkles"></i>';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    if (streaming) {
        contentDiv.innerHTML = '<span class="streaming-cursor">▊</span>';
    } else {
        contentDiv.innerHTML = formatMessage(content);
    }
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    
    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
    
    return messageDiv;
}

function updateMessageContent(messageElement, content, isStreaming = true) {
    const contentDiv = messageElement.querySelector('.message-content');
    if (contentDiv) {
        if (isStreaming) {
            contentDiv.innerHTML = formatMessage(content) + '<span class="streaming-cursor">▊</span>';
        } else {
            contentDiv.innerHTML = formatMessage(content);
        }
        scrollToBottom();
    }
}

function updateMessageWithThinking(messageElement, thinkingText) {
    const contentDiv = messageElement.querySelector('.message-content');
    if (contentDiv) {
        // Display only the three dots for thinking status
        contentDiv.innerHTML = `<span class="typing-dots"><span></span><span></span><span></span></span>`;
        scrollToBottom();
    }
}

function formatMessage(text) {
    // Simple markdown-like formatting
    text = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    text = text.replace(/\*(.*?)\*/g, '<em>$1</em>');
    text = text.replace(/`(.*?)`/g, '<code>$1</code>');
    text = text.replace(/\n/g, '<br>');
    return text;
}

function showEmptyState() {
    const emptyState = document.getElementById('emptyState');
    if (emptyState) {
        emptyState.style.display = 'flex';
    }
}

function hideEmptyState() {
    const emptyState = document.getElementById('emptyState');
    if (emptyState) {
        emptyState.style.display = 'none';
    }
}

function showTypingIndicator() {
    document.getElementById('typingIndicator').classList.remove('hidden');
    scrollToBottom();
}

function hideTypingIndicator() {
    document.getElementById('typingIndicator').classList.add('hidden');
}

function updateSendButton(disabled) {
    const sendBtn = document.getElementById('sendBtn');
    sendBtn.disabled = disabled;
    
    if (disabled) {
        sendBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    } else {
        sendBtn.innerHTML = '<i class="fas fa-paper-plane"></i>';
    }
}

function scrollToBottom() {
    const messagesArea = document.getElementById('messagesArea');
    if (messagesArea) {
        messagesArea.scrollTop = messagesArea.scrollHeight;
    }
}

// ===========================
// Settings Functions
// ===========================
function openSettings() {
    const modal = document.getElementById('settingsModal');
    if (modal) {
        modal.classList.remove('hidden');
        updateUserDisplay();
    }
}

function closeSettings() {
    const modal = document.getElementById('settingsModal');
    if (modal) {
        modal.classList.add('hidden');
    }
}

function toggleModelMenu() {
    // TODO: Implement model menu
    showNotification('Model selector coming soon', 'info');
}

// ===========================
// Notification System
// ===========================
function showNotification(message, type = 'info') {
    const toast = document.getElementById('notificationToast');
    const text = document.getElementById('notificationText');
    
    // Remove previous type classes
    toast.classList.remove('success', 'error', 'warning', 'info');
    
    // Add new type class
    toast.classList.add(type);
    
    // Update icon
    const icon = toast.querySelector('i');
    switch (type) {
        case 'success':
            icon.className = 'fas fa-check-circle';
            break;
        case 'error':
            icon.className = 'fas fa-exclamation-circle';
            break;
        case 'warning':
            icon.className = 'fas fa-exclamation-triangle';
            break;
        default:
            icon.className = 'fas fa-info-circle';
    }
    
    text.textContent = message;
    toast.classList.remove('hidden');
    
    // Auto hide after 3 seconds
    setTimeout(() => {
        toast.classList.add('hidden');
    }, 3000);
}

// ===========================
// Utility Functions
// ===========================
function generateSessionId() {
    return `session_${Date.now()}_${Math.random().toString(36).substring(2, 15)}`;
}

function formatDateForAPI(dateString) {
    // Convert from YYYY-MM-DD to DD/MM/YYYY
    const [year, month, day] = dateString.split('-');
    return `${day}/${month}/${year}`;
}

function getCurrentTime() {
    const now = new Date();
    return now.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
}

// ===========================
// API Connection Check
// ===========================
async function checkAPIConnection() {
    try {
        const response = await fetch(`${API_CONFIG.baseUrl}/api/v1/health`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        if (!response.ok) {
            throw new Error('API health check failed');
        }
        
        const data = await response.json();
        console.log('API health check:', data);
        
        if (data.status !== 'healthy') {
            showNotification('API không ổn định. Một số tính năng có thể không hoạt động.', 'warning');
        }
    } catch (error) {
        console.error('API connection check failed:', error);
        console.log('⚠️ Cannot connect to API. Check if backend is running.');
    }
}

// ===========================
// Error Handling
// ===========================
window.addEventListener('error', function(event) {
    console.error('Global error:', event.error);
});

window.addEventListener('unhandledrejection', function(event) {
    console.error('Unhandled promise rejection:', event.reason);
});

// ===========================
// Theme Management
// ===========================
function toggleTheme() {
    currentTheme = currentTheme === 'light' ? 'dark' : 'light';
    applyTheme(currentTheme);
    saveThemePreference(currentTheme);
    showNotification(`Đã chuyển sang ${currentTheme === 'light' ? 'Light' : 'Dark'} Mode`, 'info');
}

function applyTheme(theme) {
    const body = document.body;
    const themeIcon = document.querySelector('#themeToggleBtn i');
    
    if (theme === 'dark') {
        body.classList.add('dark-theme');
        if (themeIcon) {
            themeIcon.className = 'fas fa-sun';
        }
    } else {
        body.classList.remove('dark-theme');
        if (themeIcon) {
            themeIcon.className = 'fas fa-moon';
        }
    }
}

function saveThemePreference(theme) {
    try {
        localStorage.setItem('lumir_theme', theme);
    } catch (error) {
        console.error('Failed to save theme preference:', error);
    }
}

function loadThemePreference() {
    try {
        const savedTheme = localStorage.getItem('lumir_theme');
        if (savedTheme) {
            currentTheme = savedTheme;
            applyTheme(currentTheme);
        }
    } catch (error) {
        console.error('Failed to load theme preference:', error);
    }
}
