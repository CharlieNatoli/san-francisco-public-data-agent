import React, { useCallback } from 'react';
import { useChatContext } from '../context/ChatContext';
import { streamChat } from '../services/api';
import ChatInterface from './ChatInterface';

const EVENT_HANDLERS = {
  connection: (event, { setThreadId }) => {
    setThreadId(event.thread_id);
  },
  
  human: (event, { addMessage }) => {
    addMessage({
      type: 'human',
      content: event.content,
      timestamp: new Date().toISOString()
    });
  },
  
  ai_thinking: (event, { addMessage }) => {
    addMessage({
      type: 'ai',
      content: event.content,
      timestamp: new Date().toISOString()
    });
  },
  
  tool_call: (event, { addMessage }) => {
    addMessage({
      type: 'tool_call',
      content: event.content,
      metadata: event.metadata,
      timestamp: new Date().toISOString()
    });
  },
  
  tool_result: (event, { addMessage }) => {
    addMessage({
      type: 'tool_result',
      content: event.content,
      metadata: event.metadata,
      timestamp: new Date().toISOString()
    });
  },
  
  ai_summary: (event, { addMessage }) => {
    addMessage({
      type: 'ai_summary',
      content: event.content,
      timestamp: new Date().toISOString()
    });
  },
  
  complete: (event, { setIsLoading }) => {
    setIsLoading(false);
  },
  
  error: (event, { setError, setIsLoading }) => {
    const errorObj = new Error(event.message);
    setError(errorObj);
    setIsLoading(false);
  }
};

const ChatContainer = () => {
  const {
    messages,
    isLoading,
    error,
    threadId,
    addMessage,
    setIsLoading,
    setError,
    setThreadId
  } = useChatContext();

  const handleQuestionSubmit = useCallback(async (question) => {
    setError(null);
    setIsLoading(true);

    addMessage({
      type: 'human',
      content: question,
      timestamp: new Date().toISOString()
    });

    const contextActions = {
      addMessage,
      setIsLoading,
      setError,
      setThreadId
    };

    try {
      await streamChat(
        question,
        threadId,
        (event) => {
          const handler = EVENT_HANDLERS[event.type];
          if (handler) {
            handler(event, contextActions);
          }
        },
        (error) => {
          setError(error);
          setIsLoading(false);
        }
      );
    } catch (err) {
      setError(err);
      setIsLoading(false);
    }
  }, [threadId, addMessage, setIsLoading, setError, setThreadId]);

  return (
    <ChatInterface
      messages={messages}
      isLoading={isLoading}
      error={error}
      onQuestionSubmit={handleQuestionSubmit}
    />
  );
};

export default ChatContainer;