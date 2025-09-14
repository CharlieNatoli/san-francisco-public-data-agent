import React, { useEffect, useRef } from 'react';
import { useChatContext } from '../context/ChatContext';
import { streamChat } from '../services/api';
import HumanMessage from './HumanMessage';
import AIMessage from './AIMessage';
import ToolResult from './ToolResult';
import QuestionInput from './QuestionInput';

const ChatInterface = () => {
  const {
    messages,
    isLoading,
    error,
    threadId,
    addMessage,
    updateLastMessage,
    setIsLoading,
    setError,
    setThreadId
  } = useChatContext();

  const conversationEndRef = useRef(null);

  useEffect(() => {
    conversationEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleQuestionSubmit = async (question) => {
    setError(null);
    setIsLoading(true);

    addMessage({
      type: 'human',
      content: question,
      timestamp: new Date().toISOString()
    });

    try {
      await streamChat(
        question,
        threadId,
        (event) => {
          if (event.type === 'connection') {
            setThreadId(event.thread_id);
          } else if (event.type === 'ai_message') {
            if (event.final_answer) {
              addMessage({
                type: 'ai_summary',
                content: event.final_answer,
                timestamp: new Date().toISOString()
              });
            } else if (event.content) {
              addMessage({
                type: 'ai',
                content: event.content,
                timestamp: new Date().toISOString()
              });
            }
          } else if (event.type === 'tool_call') {
            addMessage({
              type: 'tool',
              content: event.result || event,
              toolName: event.tool_name || event.name,
              timestamp: new Date().toISOString()
            });
          } else if (event.type === 'complete') {
            setIsLoading(false);
          }
        },
        (error) => {
          setError(error.message);
          setIsLoading(false);
        }
      );
    } catch (err) {
      setError(err.message);
      setIsLoading(false);
    }
  };

  const renderMessage = (message, index) => {
    switch (message.type) {
      case 'human':
        return <HumanMessage key={index} content={message.content} />;
      case 'ai':
        return <AIMessage key={index} content={message.content} isFinal={false} />;
      case 'ai_summary':
        return <AIMessage key={index} content={message.content} isFinal={true} />;
      case 'tool':
        return <ToolResult key={index} content={message.content} toolName={message.toolName} />;
      default:
        return null;
    }
  };

  return (
    <div className="container">
      <div className="conversation-container">
        {messages.length === 0 && !isLoading && (
          <div style={{ 
            textAlign: 'center', 
            color: '#666', 
            marginTop: '20%',
            fontSize: '18px'
          }}>
            Ask a question about San Francisco public data to get started
          </div>
        )}
        
        {messages.map((message, index) => renderMessage(message, index))}
        
        {isLoading && (
          <div className="loading-indicator">
            Processing your request...
          </div>
        )}
        
        {error && (
          <div className="error-message">
            Error: {error}
          </div>
        )}
        
        <div ref={conversationEndRef} />
      </div>
      
      <QuestionInput 
        onSubmit={handleQuestionSubmit}
        disabled={isLoading}
      />
    </div>
  );
};

export default ChatInterface;