// Global variables
let conversations = [];
let currentConversationId = null;
let currentSessionId = null;
let isStreaming = false;
let userInfo = null;

// API Configuration
const API_BASE_URL = window.location.origin;
const STREAM_ENDPOINT = `${API_BASE_URL}/api/v1/agent/call/stream`;

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    // Check if user info exists
    userInfo = loadUserInfo();
    
    if (userInfo) {
        // User info exists, show main app
        showMainApp();
        loadConversations(true);
        loadUserSettings();
        setupEventListeners();
        
        // Create first conversation if none exist (after loadConversations has run)
        if (conversations.length === 0) {
            createNewConversation();
        } else {
            // Select first conversation if not already selected
            if (!currentConversationId) {
                selectConversation(conversations[0].id);
            }
        }
    } else {
        // Show welcome screen
        showWelcomeScreen();
    }
});

// Welcome Screen Functions
function showWelcomeScreen() {
    document.getElementById('welcomeScreen').style.display = 'flex';
    document.getElementById('appContainer').style.display = 'none';
}

function showMainApp() {
    document.getElementById('welcomeScreen').style.display = 'none';
    document.getElementById('appContainer').style.display = 'flex';
}

function startChat() {
    const name = document.getElementById('userName').value.trim();
    const birthday = document.getElementById('userBirthday').value;
    const account = document.getElementById('userAccount').value.trim();
    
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
    loadConversations(true);
    loadUserSettings();
    setupEventListeners();
    
    // Create first conversation if none exist
    if (conversations.length === 0) {
        createNewConversation();
    } else {
        // Select first conversation if not already selected
        if (!currentConversationId) {
            selectConversation(conversations[0].id);
        }
    }
    
    // Update user display
    updateUserDisplay({
        name: name,
        accountNumber: account,
        dateOfBirth: formatDateForDisplay(birthday)
    });
    
    showNotification(`Chào mừng ${name}! Hãy bắt đầu trò chuyện.`, 'success');
}

function loadUserInfo() {
    try {
        const saved = localStorage.getItem('lumir_user_info');
        return saved ? JSON.parse(saved) : null;
    } catch (error) {
        console.error('Error loading user info:', error);
        return null;
    }
}

function saveUserInfo(info) {
    try {
        localStorage.setItem('lumir_user_info', JSON.stringify(info));
    } catch (error) {
        console.error('Error saving user info:', error);
    }
}

function formatDateForDisplay(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('vi-VN');
}

function formatDateForAPI(dateString) {
    const date = new Date(dateString);
    const day = String(date.getDate()).padStart(2, '0');
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const year = date.getFullYear();
    return `${day}/${month}/${year}`;
}

// Event listeners
function setupEventListeners() {
    // Auto-resize textarea
    const messageInput = document.getElementById('messageInput');
    if (messageInput) {
        messageInput.addEventListener('input', function() {
            autoResize(this);
        });
        
        // Handle Enter key
        messageInput.addEventListener('keydown', handleKeyDown);
    }
}

// Conversation management
function createNewConversation() {
    const conversationId = generateId();
    const sessionId = generateId(); // Tạo session ID mới cho mỗi conversation
    console.log('Creating new conversation with sessionId:', sessionId);
    
    const conversation = {
        id: conversationId,
        title: 'Cuộc trò chuyện mới',
        messages: [],
        createdAt: new Date().toISOString(),
        sessionId: sessionId
    };
    
    conversations.unshift(conversation);
    saveConversations();
    renderConversations();
    
    // Select the new conversation (this will handle clearing messages and input)
    selectConversation(conversationId);
}

function selectConversation(conversationId) {
    currentConversationId = conversationId;
    const conversation = conversations.find(c => c.id === conversationId);
    
    if (conversation) {
        console.log('Switching to conversation with sessionId:', conversation.sessionId);
        currentSessionId = conversation.sessionId;
        
        // Update chat title if element exists
        const chatTitle = document.getElementById('chatTitle');
        if (chatTitle) {
            chatTitle.textContent = conversation.title;
        }
        
        // Always render messages (empty array will show empty state)
        renderMessages(conversation.messages);
        
        // Clear input field when selecting conversation
        const messageInput = document.getElementById('messageInput');
        if (messageInput) {
            messageInput.value = '';
            autoResize(messageInput); // Reset textarea height
        }
        
        // Update active state
        document.querySelectorAll('.conversation-item').forEach(item => {
            item.classList.remove('active');
        });
        document.querySelector(`[data-conversation-id="${conversationId}"]`)?.classList.add('active');
    }
}

function deleteConversation(conversationId) {
    if (confirm('Bạn có chắc chắn muốn xóa cuộc trò chuyện này?')) {
        conversations = conversations.filter(c => c.id !== conversationId);
        saveConversations();
        renderConversations();
        
        if (currentConversationId === conversationId) {
            if (conversations.length > 0) {
                selectConversation(conversations[0].id);
            } else {
                createNewConversation();
            }
        }
    }
}

function renameConversation(conversationId) {
    const conversation = conversations.find(c => c.id === conversationId);
    if (!conversation) return;
    
    const newTitle = prompt('Nhập tên mới cho cuộc trò chuyện:', conversation.title);
    if (newTitle && newTitle.trim()) {
        conversation.title = newTitle.trim();
        saveConversations();
        renderConversations();
        
        if (currentConversationId === conversationId) {
            const chatTitle = document.getElementById('chatTitle');
            if (chatTitle) {
                chatTitle.textContent = conversation.title;
            }
        }
    }
}

function renderConversations() {
    const container = document.getElementById('conversations');
    container.innerHTML = '';
    
    conversations.forEach(conversation => {
        const item = document.createElement('div');
        item.className = 'conversation-item';
        item.setAttribute('data-conversation-id', conversation.id);
        item.onclick = () => selectConversation(conversation.id);
        
        item.innerHTML = `
            <div class="conversation-title">${conversation.title}</div>
            <div class="conversation-actions">
                <button class="conversation-action" onclick="event.stopPropagation(); renameConversation('${conversation.id}')" title="Đổi tên">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="conversation-action" onclick="event.stopPropagation(); deleteConversation('${conversation.id}')" title="Xóa">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        `;
        
        container.appendChild(item);
    });
}

// Message handling
function sendMessage() {
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    
    if (!message || isStreaming) return;
    
    // Add user message
    addMessage('user', message);
    input.value = '';
    autoResize(input);
    
    // Update conversation title if it's the first message
    const conversation = conversations.find(c => c.id === currentConversationId);
    if (conversation && conversation.messages.length === 1) {
        conversation.title = message.length > 50 ? message.substring(0, 50) + '...' : message;
        saveConversations();
        renderConversations();
        const chatTitle = document.getElementById('chatTitle');
        if (chatTitle) {
            chatTitle.textContent = conversation.title;
        }
    }
    
    // Send to API
    streamResponse(message);
}

function addMessage(role, content, isStreaming = false) {
    const conversation = conversations.find(c => c.id === currentConversationId);
    if (!conversation) return;
    
    const message = {
        id: generateId(),
        role: role,
        content: content,
        timestamp: new Date().toISOString(),
        isStreaming: isStreaming
    };
    
    conversation.messages.push(message);
    saveConversations();
    renderMessages(conversation.messages);
    
    return message;
}

function updateMessage(messageId, content) {
    const conversation = conversations.find(c => c.id === currentConversationId);
    if (!conversation) return;
    
    const message = conversation.messages.find(m => m.id === messageId);
    if (message) {
        message.content = content;
        message.isStreaming = false;
        saveConversations();
        renderMessages(conversation.messages);
    }
}

function renderMessages(messages) {
    const container = document.getElementById('messagesContainer');
    const emptyState = document.getElementById('emptyState');
    const typingIndicator = document.getElementById('typingIndicator');
    
    console.log('Rendering messages:', messages.length, 'messages');
    
    if (!container) return;
    
    // Always clear container first
    container.innerHTML = '';
    
    if (messages.length === 0) {
        console.log('No messages, showing empty state');
        if (emptyState) {
            emptyState.style.display = 'flex';
            container.appendChild(emptyState);
        }
        // Hide typing indicator for empty state
        if (typingIndicator) {
            typingIndicator.style.display = 'none';
        }
        return;
    }
    
    // Hide empty state when there are messages
    if (emptyState) {
        emptyState.style.display = 'none';
    }
    
    messages.forEach(message => {
        const messageElement = createMessageElement(message);
        container.appendChild(messageElement);
    });
    
    // Add typing indicator back
    if (typingIndicator) {
        typingIndicator.style.display = 'flex';
        container.appendChild(typingIndicator);
    }
    
    scrollToBottom();
}

function createMessageElement(message) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${message.role}`;
    messageDiv.setAttribute('data-message-id', message.id);
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    
    if (message.role === 'user') {
        const userSettings = getUserSettings();
        avatar.textContent = userSettings.name.charAt(0).toUpperCase();
    } else {
        avatar.innerHTML = '<i class="fas fa-robot"></i>';
    }
    
    const content = document.createElement('div');
    content.className = 'message-content';
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    
    if (message.role === 'assistant') {
        bubble.innerHTML = marked.parse(message.content);
        // Highlight code blocks
        bubble.querySelectorAll('pre code').forEach(block => {
            Prism.highlightElement(block);
        });
    } else {
        bubble.textContent = message.content;
    }
    
    const time = document.createElement('div');
    time.className = 'message-time';
    time.textContent = formatTime(message.timestamp);
    
    content.appendChild(bubble);
    content.appendChild(time);
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    
    return messageDiv;
}

// Streaming functionality
async function streamResponse(message) {
    if (isStreaming) return;
    
    console.log('Before check - currentConversationId:', currentConversationId);
    console.log('Before check - currentSessionId:', currentSessionId);
    
    // Ensure we have a conversation
    if (!currentConversationId) {
        console.log('No currentConversationId, creating new conversation');
        createNewConversation();
    }
    
    isStreaming = true;
    showTypingIndicator();
    updateTypingIndicatorText("Lumir đang suy nghĩ để đưa câu trả lời tốt hơn");
    updateSendButton(true);
    
    try {
        const userSettings = getUserSettings();
        const requestBody = {
            message: message,
            session_id: currentSessionId,
            user_info: {
                name: userSettings.name,
                account_number: userSettings.account,
                date_of_birth: userSettings.birthday,
                language: userSettings.language
            }
        };
        
        console.log('Sending request with session_id:', currentSessionId);
        

        
        const response = await fetch(STREAM_ENDPOINT, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestBody)
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        
        let assistantMessage = addMessage('assistant', '', true);
        let fullContent = '';
        
        while (true) {
            const { done, value } = await reader.read();
            
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const data = line.slice(6);
                    
                    if (data === '[DONE]') {
                        continue;
                    }
                    
                    try {
                        const parsed = JSON.parse(data);
                        
                        if (parsed.type === 'metadata' && parsed.data && parsed.data.session_id) {
                            currentSessionId = parsed.data.session_id;
                            const conversation = conversations.find(c => c.id === currentConversationId);
                            if (conversation) {
                                conversation.sessionId = currentSessionId;
                                saveConversations();
                            }
                        } else if (parsed.type === 'status' && parsed.content) {
                            // Hiển thị status thinking
                            updateTypingIndicatorText(parsed.content);
                        } else if (parsed.type === 'content' && parsed.content) {
                            fullContent += parsed.content;
                            if (assistantMessage && assistantMessage.id) {
                                updateMessageContent(assistantMessage.id, fullContent);
                            }
                        }
                    } catch (e) {
                        console.warn('Failed to parse SSE data:', data);
                    }
                }
            }
        }
        
        // Finalize message
        if (assistantMessage && assistantMessage.id) {
            updateMessage(assistantMessage.id, fullContent);
        }
        
    } catch (error) {
        console.error('Streaming error:', error);
        showNotification('Có lỗi xảy ra khi gửi tin nhắn. Vui lòng thử lại.', 'error');
        
        // Remove the failed message
        const conversation = conversations.find(c => c.id === currentConversationId);
        if (conversation && conversation.messages.length > 0) {
            const lastMessage = conversation.messages[conversation.messages.length - 1];
            if (lastMessage.role === 'assistant' && lastMessage.isStreaming) {
                conversation.messages.pop();
                saveConversations();
                renderMessages(conversation.messages);
            }
        }
    } finally {
        isStreaming = false;
        hideTypingIndicator();
        updateSendButton(false);
    }
}

function updateMessageContent(messageId, content) {
    const messageElement = document.querySelector(`[data-message-id="${messageId}"]`);
    if (messageElement) {
        const bubble = messageElement.querySelector('.message-bubble');
        bubble.innerHTML = marked.parse(content);
        
        // Highlight code blocks
        bubble.querySelectorAll('pre code').forEach(block => {
            Prism.highlightElement(block);
        });
        
        scrollToBottom();
    }
}

function showTypingIndicator() {
    const typingIndicator = document.getElementById('typingIndicator');
    if (typingIndicator) {
        typingIndicator.style.display = 'flex';
        scrollToBottom();
    }
}

function hideTypingIndicator() {
    const typingIndicator = document.getElementById('typingIndicator');
    if (typingIndicator) {
        typingIndicator.style.display = 'none';
    }
}

function updateTypingIndicatorText(text) {
    const typingIndicator = document.getElementById('typingIndicator');
    if (typingIndicator) {
        const span = typingIndicator.querySelector('span');
        if (span) {
            span.textContent = text;
        }
        // Đảm bảo typing indicator đang hiển thị
        if (typingIndicator.style.display === 'none') {
            typingIndicator.style.display = 'flex';
        }
        scrollToBottom();
    }
}

function updateSendButton(disabled) {
    const sendBtn = document.getElementById('sendBtn');
    const sendIcon = document.getElementById('sendIcon');
    
    sendBtn.disabled = disabled;
    
    if (disabled) {
        sendIcon.className = 'fas fa-spinner fa-spin';
    } else {
        sendIcon.className = 'fas fa-paper-plane';
    }
}

// UI utilities
function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

function autoResize(textarea) {
    if (textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
    }
}

function scrollToBottom() {
    const container = document.getElementById('messagesContainer');
    container.scrollTop = container.scrollHeight;
}

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('open');
}

function toggleTheme() {
    const body = document.body;
    const themeIcon = document.getElementById('themeIcon');
    
    if (body.getAttribute('data-theme') === 'dark') {
        body.setAttribute('data-theme', 'light');
        themeIcon.className = 'fas fa-sun';
        localStorage.setItem('theme', 'light');
    } else {
        body.setAttribute('data-theme', 'dark');
        themeIcon.className = 'fas fa-moon';
        localStorage.setItem('theme', 'dark');
    }
}

function toggleSettings() {
    const panel = document.getElementById('settingsPanel');
    panel.classList.toggle('open');
}

// Settings management
function loadUserSettings() {
    const settings = getUserSettings();
    
    document.getElementById('userNameSetting').value = settings.name;
    document.getElementById('accountNumberSetting').value = settings.account;
    document.getElementById('birthdaySetting').value = settings.birthday;
    document.getElementById('languageSetting').value = settings.language;
    
    updateUserDisplay(settings);
    
    // Load theme
    const theme = localStorage.getItem('theme') || 'dark';
    document.body.setAttribute('data-theme', theme);
    document.getElementById('themeIcon').className = theme === 'dark' ? 'fas fa-moon' : 'fas fa-sun';
}

function getUserSettings() {
    // Use dynamic user info if available
    const defaultSettings = userInfo ? {
        name: userInfo.name,
        account: userInfo.account,
        birthday: formatDateForAPI(userInfo.birthday),
        language: 'vi'
    } : {
        name: 'Nguyễn Văn A',
        account: '123456789',
        birthday: '01/01/1990',
        language: 'vi'
    };
    
    const saved = localStorage.getItem('userSettings');
    console.log('getUserSettings - userInfo:', userInfo);
    console.log('getUserSettings - defaultSettings:', defaultSettings);
    console.log('getUserSettings - saved from localStorage:', saved);
    
    const result = saved ? { ...defaultSettings, ...JSON.parse(saved) } : defaultSettings;
    console.log('getUserSettings - final result:', result);
    
    return result;
}

function saveSettings() {
    alert('Function saveSettings được gọi!'); // Debug alert
    
    try {
        // Kiểm tra xem các element có tồn tại không
        const nameElement = document.getElementById('userNameSetting');
        const accountElement = document.getElementById('accountNumberSetting');
        const birthdayElement = document.getElementById('birthdaySetting');
        const languageElement = document.getElementById('languageSetting');
        
        console.log('Elements found:', {
            nameElement: !!nameElement,
            accountElement: !!accountElement,
            birthdayElement: !!birthdayElement,
            languageElement: !!languageElement
        });
        
        if (!nameElement || !accountElement || !birthdayElement || !languageElement) {
            console.error('Không tìm thấy một hoặc nhiều input field');
            alert('Lỗi: Không tìm thấy form cài đặt!');
            showNotification('Lỗi: Không tìm thấy form cài đặt!', 'error');
            return;
        }
        
        const settings = {
            name: nameElement.value,
            account: accountElement.value,
            birthday: birthdayElement.value,
            language: languageElement.value
        };
        
        console.log('Đang lưu cài đặt:', settings);
        alert('Đang lưu cài đặt: ' + JSON.stringify(settings));
        
        localStorage.setItem('userSettings', JSON.stringify(settings));
        updateUserDisplay(settings);
        toggleSettings();
        showNotification('Cài đặt đã được lưu thành công!', 'success');
        alert('Lưu thành công!');
    } catch (error) {
        console.error('Lỗi khi lưu cài đặt:', error);
        alert('Lỗi: ' + error.message);
        showNotification('Lỗi khi lưu cài đặt!', 'error');
    }
}

function updateUserDisplay(settings) {
    document.getElementById('userName').textContent = settings.name;
    document.getElementById('userAccount').textContent = settings.account;
    document.getElementById('userAvatar').textContent = settings.name.charAt(0).toUpperCase();
}

// Data persistence
function saveConversations() {
    localStorage.setItem('conversations', JSON.stringify(conversations));
    localStorage.setItem('currentConversationId', currentConversationId);
    localStorage.setItem('currentSessionId', currentSessionId);
}

function loadConversations(autoSelect = false) {
    const saved = localStorage.getItem('conversations');
    conversations = saved ? JSON.parse(saved) : [];
    
    // Load current conversation and session IDs
    const savedConversationId = localStorage.getItem('currentConversationId');
    const savedSessionId = localStorage.getItem('currentSessionId');
    
    if (savedConversationId && savedSessionId) {
        currentConversationId = savedConversationId;
        currentSessionId = savedSessionId;
        console.log('Loaded session from localStorage:', currentSessionId);
    }
    
    renderConversations();
    
    // Only auto-select first conversation when explicitly requested (e.g., on page load)
    if (autoSelect && conversations.length > 0 && !currentConversationId) {
        selectConversation(conversations[0].id);
    } else if (currentConversationId) {
        // Check if the saved conversation still exists
        const savedConversation = conversations.find(c => c.id === currentConversationId);
        if (savedConversation) {
            console.log('Selecting saved conversation:', currentConversationId);
            selectConversation(currentConversationId);
        } else {
            console.log('Saved conversation not found, clearing currentConversationId');
            currentConversationId = null;
            currentSessionId = null;
            localStorage.removeItem('currentConversationId');
            localStorage.removeItem('currentSessionId');
        }
    }
}

// Utility functions
function generateId() {
    return Date.now().toString(36) + Math.random().toString(36).substr(2);
}

function formatTime(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('vi-VN', { 
        hour: '2-digit', 
        minute: '2-digit' 
    });
}

function showNotification(message, type = 'success') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

// Close settings panel when clicking outside
document.addEventListener('click', function(event) {
    const settingsPanel = document.getElementById('settingsPanel');
    const settingsBtn = event.target.closest('.theme-toggle');
    
    if (settingsPanel.classList.contains('open') && 
        !settingsPanel.contains(event.target) && 
        !settingsBtn) {
        settingsPanel.classList.remove('open');
    }
});

// Close sidebar on mobile when clicking outside
document.addEventListener('click', function(event) {
    const sidebar = document.getElementById('sidebar');
    const menuBtn = event.target.closest('.mobile-menu-btn');
    
    if (window.innerWidth <= 768 && 
        sidebar.classList.contains('open') && 
        !sidebar.contains(event.target) && 
        !menuBtn) {
        sidebar.classList.remove('open');
    }
});