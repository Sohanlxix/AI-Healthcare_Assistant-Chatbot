document.addEventListener('DOMContentLoaded', () => {
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const chatWindow = document.getElementById('chat-window');
    const newChatBtn = document.getElementById('new-chat-btn');
    const clearChatBtn = document.getElementById('clear-chat-btn');
    const analyzeBtn = document.getElementById('analyze-btn');
    const fileInput = document.getElementById('file-input');
    const mobileMenuToggle = document.getElementById('mobile-menu-toggle');
    const sidebar = document.getElementById('sidebar');
    const fileUpload = document.querySelector('.file-upload');
    const specializationInput = document.getElementById('specialization-input');
    const searchDoctorsBtn = document.getElementById('search-doctors-btn');

    const addMessage = (message, sender) => {
        const messageElement = document.createElement('div');
        messageElement.classList.add('chat-message', `${sender}-message`);
        
        // Format message with line breaks and basic markdown-like formatting
        const formattedMessage = formatMessage(message);
        messageElement.innerHTML = formattedMessage;
        
        chatWindow.appendChild(messageElement);
        chatWindow.scrollTop = chatWindow.scrollHeight;
    };

    const formatMessage = (message) => {
        return message
            .replace(/\n/g, '<br>')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`(.*?)`/g, '<code>$1</code>')
            .replace(/👨‍⚕️/g, '👨‍⚕️')
            .replace(/📍/g, '📍')
            .replace(/⭐/g, '⭐')
            .replace(/⚠️/g, '⚠️');
    };

    const showTypingIndicator = () => {
        const typingElement = document.createElement('div');
        typingElement.classList.add('typing-indicator');
        typingElement.id = 'typing-indicator';
        typingElement.innerHTML = `
            <div class="typing-dots">
                <span></span>
                <span></span>
                <span></span>
            </div>
        `;
        chatWindow.appendChild(typingElement);
        chatWindow.scrollTop = chatWindow.scrollHeight;
    };

    const hideTypingIndicator = () => {
        const typingElement = document.getElementById('typing-indicator');
        if (typingElement) {
            typingElement.remove();
        }
    };

    const sendMessage = async () => {
        const message = userInput.value.trim();
        if (message) {
            addMessage(message, 'user');
            userInput.value = '';
            
            // Disable input and show typing indicator
            userInput.disabled = true;
            sendBtn.disabled = true;
            showTypingIndicator();

            try {
                const response = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message }),
                });
                
                hideTypingIndicator();
                
                if (response.ok) {
                    const data = await response.json();
                    addMessage(data.response, 'assistant');
                } else {
                    addMessage('Sorry, I encountered an error. Please try again.', 'assistant');
                }
            } catch (error) {
                console.error('Error:', error);
                hideTypingIndicator();
                addMessage('Sorry, something went wrong. Please check your connection and try again.', 'assistant');
            } finally {
                // Re-enable input
                userInput.disabled = false;
                sendBtn.disabled = false;
                userInput.focus();
                
                // Update memory status
                updateMemoryStatus();
            }
        }
    };

    const analyzeFile = async () => {
        const file = fileInput.files[0];
        if (file) {
            // Validate file type
            const allowedTypes = ['application/pdf', 'image/jpeg', 'image/jpg', 'image/png'];
            if (!allowedTypes.includes(file.type)) {
                addMessage('Please upload a valid PDF, JPG, or PNG file.', 'assistant');
                return;
            }

            // Validate file size (10MB limit)
            if (file.size > 10 * 1024 * 1024) {
                addMessage('File size too large. Please upload a file smaller than 10MB.', 'assistant');
                return;
            }

            const formData = new FormData();
            formData.append('file', file);

            addMessage(`📄 Analyzing ${file.name}...`, 'user');
            
            // Disable analyze button and show loading
            analyzeBtn.disabled = true;
            analyzeBtn.textContent = '⏳ Analyzing...';
            showTypingIndicator();

            try {
                const response = await fetch('/analyze', {
                    method: 'POST',
                    body: formData,
                });
                
                hideTypingIndicator();
                
                if (response.ok) {
                    const data = await response.json();
                    if (data.analysis) {
                        addMessage(data.analysis, 'assistant');
                    } else {
                        addMessage('Analysis completed but no results were returned.', 'assistant');
                    }
                } else {
                    const errorData = await response.json();
                    addMessage(`Analysis failed: ${errorData.error || 'Unknown error'}`, 'assistant');
                }
            } catch (error) {
                console.error('Error:', error);
                hideTypingIndicator();
                addMessage('Sorry, something went wrong with the analysis. Please try again.', 'assistant');
            } finally {
                // Re-enable analyze button
                analyzeBtn.disabled = false;
                analyzeBtn.textContent = '🔍 Analyze Report';
                fileInput.value = ''; // Clear the file input
            }
        } else {
            addMessage('Please select a file to analyze.', 'assistant');
        }
    };

    const clearChat = async () => {
        if (confirm('Are you sure you want to clear the chat history?')) {
            try {
                await fetch('/clear', { method: 'POST' });
                chatWindow.innerHTML = '';
                addMessage('Hello! How can I assist you with your health today?', 'assistant');
                
                // Update memory status after clearing
                updateMemoryStatus();
            } catch (error) {
                console.error('Error:', error);
                addMessage('Failed to clear chat. Please try again.', 'assistant');
            }
        }
    };

    // Mobile menu toggle functionality
    const toggleMobileMenu = () => {
        sidebar.classList.toggle('open');
    };

    // Close mobile menu when clicking outside
    const closeMobileMenu = (event) => {
        if (window.innerWidth <= 768 && !sidebar.contains(event.target) && !mobileMenuToggle.contains(event.target)) {
            sidebar.classList.remove('open');
        }
    };

    // Drag and drop functionality for file upload
    const handleDragOver = (e) => {
        e.preventDefault();
        fileUpload.classList.add('dragover');
    };

    const handleDragLeave = (e) => {
        e.preventDefault();
        fileUpload.classList.remove('dragover');
    };

    const handleDrop = (e) => {
        e.preventDefault();
        fileUpload.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            fileInput.files = files;
            // Trigger file analysis
            analyzeFile();
        }
    };

    const searchDoctors = async () => {
        const specialization = specializationInput.value.trim();
        if (!specialization) {
            addMessage('Please enter a specialization to search for doctors.', 'assistant');
            return;
        }

        addMessage(`🔍 Searching for ${specialization} doctors in Aurangabad...`, 'user');
        
        // Disable search button and show loading
        searchDoctorsBtn.disabled = true;
        searchDoctorsBtn.textContent = '⏳ Searching...';
        showTypingIndicator();

        try {
            const response = await fetch('/search-doctors', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ specialization }),
            });
            
            hideTypingIndicator();
            
            if (response.ok) {
                const data = await response.json();
                if (data.doctors && data.doctors.length > 0) {
                    let doctorList = `**Found ${data.doctors.length} ${specialization} doctors in Aurangabad:**\n\n`;
                    
                    data.doctors.forEach((doctor, index) => {
                        doctorList += `${index + 1}. 👨‍⚕️ **${doctor.name}**\n`;
                        doctorList += `   🏥 ${doctor.clinic || 'Private Practice'}\n`;
                        doctorList += `   📍 ${doctor.location}\n`;
                        doctorList += `   ⭐ ${doctor.rating} (${doctor.experience} years exp)\n`;
                        doctorList += `   📞 ${doctor.phone || 'Contact clinic'}\n`;
                        doctorList += `   💰 ${doctor.fee || 'Contact for fees'}\n`;
                        doctorList += `   🕒 ${doctor.availability}\n\n`;
                    });
                    
                    addMessage(doctorList, 'assistant');
                } else {
                    addMessage(`No ${specialization} doctors found in Aurangabad. Try searching for a different specialization.`, 'assistant');
                }
            } else {
                addMessage('Failed to search for doctors. Please try again.', 'assistant');
            }
        } catch (error) {
            console.error('Error:', error);
            hideTypingIndicator();
            addMessage('Sorry, something went wrong while searching for doctors.', 'assistant');
        } finally {
            // Re-enable search button
            searchDoctorsBtn.disabled = false;
            searchDoctorsBtn.textContent = '🔍 Find Doctors';
            specializationInput.value = ''; // Clear the input
        }
    };

    // Event listeners
    sendBtn.addEventListener('click', sendMessage);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    newChatBtn.addEventListener('click', () => {
        chatWindow.innerHTML = '';
        addMessage('Hello! How can I assist you with your health today?', 'assistant');
        // Close mobile menu if open
        if (window.innerWidth <= 768) {
            sidebar.classList.remove('open');
        }
    });

    clearChatBtn.addEventListener('click', clearChat);
    analyzeBtn.addEventListener('click', analyzeFile);
    searchDoctorsBtn.addEventListener('click', searchDoctors);
    
    // Specialization input enter key
    specializationInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            searchDoctors();
        }
    });
    
    // Mobile menu events
    mobileMenuToggle.addEventListener('click', toggleMobileMenu);
    document.addEventListener('click', closeMobileMenu);
    
    // File upload drag and drop events
    fileUpload.addEventListener('dragover', handleDragOver);
    fileUpload.addEventListener('dragleave', handleDragLeave);
    fileUpload.addEventListener('drop', handleDrop);
    
    // File input change event
    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            analyzeFile();
        }
    });

    // Auto-resize textarea (if we add one later)
    const autoResize = (textarea) => {
        textarea.style.height = 'auto';
        textarea.style.height = textarea.scrollHeight + 'px';
    };

    // Handle window resize for mobile menu
    window.addEventListener('resize', () => {
        if (window.innerWidth > 768) {
            sidebar.classList.remove('open');
        }
    });

    // Load available specializations
    const loadSpecializations = async () => {
        try {
            const response = await fetch('/get-specializations');
            if (response.ok) {
                const data = await response.json();
                const specializationList = document.querySelector('.specialization-list small');
                if (data.specializations && data.specializations.length > 0) {
                    const topSpecs = data.specializations.slice(0, 8).join(', ');
                    specializationList.textContent = `Available: ${topSpecs}${data.specializations.length > 8 ? '...' : ''}`;
                }
            }
        } catch (error) {
            console.error('Error loading specializations:', error);
        }
    };

    // Update memory status indicator
    const updateMemoryStatus = async () => {
        try {
            const response = await fetch('/memory-status');
            if (response.ok) {
                const data = await response.json();
                const memoryIndicator = document.getElementById('memory-indicator');
                if (memoryIndicator) {
                    memoryIndicator.textContent = `💾 Memory: ${data.total_messages}/10 chats`;
                }
            }
        } catch (error) {
            console.error('Error updating memory status:', error);
        }
    };

    // Focus input on load
    userInput.focus();

    // Load specializations and memory status on page load
    loadSpecializations();
    updateMemoryStatus();

    // Initial message
    addMessage('Hello! 👋 I\'m your AI healthcare assistant. I can help you with health questions and analyze medical reports. How can I assist you today?', 'assistant');
});