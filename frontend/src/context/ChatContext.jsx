import React, { createContext, useContext, useState, useCallback } from 'react';
import { v4 as uuidv4 } from 'uuid';

const ChatContext = createContext();

export const useChatContext = () => {
  const context = useContext(ChatContext);
  if (!context) {
    throw new Error('useChatContext must be used within a ChatProvider');
  }
  return context;
};

export const ChatProvider = ({ children }) => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [threadId, setThreadId] = useState(uuidv4());

  const addMessage = useCallback((message) => {
    setMessages(prev => [...prev, message]);
  }, []);

  const updateLastMessage = useCallback((update) => {
    setMessages(prev => {
      const newMessages = [...prev];
      if (newMessages.length > 0) {
        const lastMessage = { ...newMessages[newMessages.length - 1] };
        if (typeof update === 'function') {
          newMessages[newMessages.length - 1] = update(lastMessage);
        } else {
          newMessages[newMessages.length - 1] = { ...lastMessage, ...update };
        }
      }
      return newMessages;
    });
  }, []);

  const clearMessages = useCallback(() => {
    setMessages([]);
    setThreadId(null);
    setError(null);
  }, []);

  const startNewConversation = useCallback(() => {
    clearMessages();
  }, [clearMessages]);

  const value = {
    messages,
    isLoading,
    error,
    threadId,
    addMessage,
    updateLastMessage,
    clearMessages,
    startNewConversation,
    setIsLoading,
    setError,
    setThreadId
  };

  return (
    <ChatContext.Provider value={value}>
      {children}
    </ChatContext.Provider>
  );
};