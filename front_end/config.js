// ===========================
// API Configuration
// ===========================

// IMPORTANT: Update this configuration based on your environment
// For production, use environment variables or a build process to inject the API URL

const API_CONFIG = {
    // Backend API Base URL
    // Using Cloudflare tunnel for backend API
    baseUrl: 'https://composition-moon-recognized-five.trycloudflare.com',
    
    // API Endpoints
    endpoints: {
        health: '/api/v1/health',
        createSession: '/api/v1/sessions/create',
        deleteSession: '/api/v1/sessions/delete',
        agentCall: '/api/v1/agent/call',
        agentCallStream: '/api/v1/agent/call/stream'
    },
    
    // Request timeout (ms)
    timeout: 30000,
    
    // Retry configuration
    retry: {
        maxAttempts: 3,
        delay: 1000
    },
    
           // LLM Model Configuration
           llm: {
               modelName: 'gpt-4.1-nano-2025-04-14',
               apiKey: 'sk-RdTlN8Jxq0b5hmRloOpZ3qOdU7nlWhxp7upQNYnwh9GJJL1V',
               baseUrl: 'https://composition-moon-recognized-five.trycloudflare.com',
               temperature: 0.5,
               maxTokens: 4096
           }
};

// ===========================
// Environment Detection
// ===========================
const ENV = {
    isDevelopment: window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1',
    isProduction: window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1'
};

// Log configuration in development
if (ENV.isDevelopment) {
    console.log('🔧 Development Mode');
    console.log('📡 API Base URL:', API_CONFIG.baseUrl);
}

// ===========================
// API Helper Functions
// ===========================
const API = {
    // Get full endpoint URL
    getEndpoint(endpoint) {
        return `${API_CONFIG.baseUrl}${API_CONFIG.endpoints[endpoint]}`;
    },
    
    // Health check
    async healthCheck() {
        try {
            const response = await fetch(this.getEndpoint('health'), {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                }
            });
            
            if (!response.ok) {
                throw new Error(`Health check failed: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('Health check error:', error);
            throw error;
        }
    },
    
    // Create session
    async createSession(userId) {
        try {
            const response = await fetch(this.getEndpoint('createSession'), {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ user_id: userId })
            });
            
            if (!response.ok) {
                throw new Error(`Create session failed: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('Create session error:', error);
            throw error;
        }
    },
    
    // Delete session
    async deleteSession(userId, sessionId) {
        try {
            const response = await fetch(this.getEndpoint('deleteSession'), {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ 
                    user_id: userId,
                    session_id: sessionId 
                })
            });
            
            if (!response.ok) {
                throw new Error(`Delete session failed: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('Delete session error:', error);
            throw error;
        }
    }
};

// Export for use in other files
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { API_CONFIG, ENV, API };
}

