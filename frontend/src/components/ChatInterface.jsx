import React, { useEffect, useRef } from 'react';
import { useChatContext } from '../context/ChatContext';
import { streamChat } from '../services/api';
import HumanMessage from './HumanMessage';
import AIMessage from './AIMessage';
import ToolResult from './ToolResult';
import ToolCall from './ToolCall';
import QuestionInput from './QuestionInput';

const ChatInterface = () => {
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

  const conversationEndRef = useRef(null);

  useEffect(() => {
    conversationEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleQuestionSubmit = async (question) => {
    setError(null);
    setIsLoading(true);

    // Add the human message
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
          // Simple switch on event type - flat structure
          switch (event.type) {
            case 'connection':
              setThreadId(event.thread_id);
              break;
              
            case 'human':
              addMessage({
                type: 'human',
                content: event.content,
                timestamp: new Date().toISOString()
              });
              break;
              
            case 'ai_thinking':
              addMessage({
                type: 'ai',
                content: event.content,
                timestamp: new Date().toISOString()
              });
              break;
              
            case 'tool_call':
              addMessage({
                type: 'tool_call',
                content: event.content,
                metadata: event.metadata,
                timestamp: new Date().toISOString()
              });
              break;
              
            case 'tool_result':
              addMessage({
                type: 'tool_result',
                content: event.content,
                metadata: event.metadata,
                timestamp: new Date().toISOString()
              });
              break;
              
            case 'ai_summary':
              addMessage({
                type: 'ai_summary',
                content: event.content,
                timestamp: new Date().toISOString()
              });
              break;
              
            case 'complete':
              setIsLoading(false);
              break;
              
            case 'error':
              setError(event.message);
              setIsLoading(false);
              break;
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
    // Simple switch for rendering based on message type
    switch (message.type) {
      case 'human':
        return <HumanMessage key={index} content={message.content} />;
        
      case 'ai':
      case 'ai_thinking':
        return <AIMessage key={index} content={message.content} isFinal={false} />;
        
      case 'ai_summary':
        return <AIMessage key={index} content={message.content} isFinal={true} />;
        
      case 'tool_call':
        return (
          <ToolCall 
            key={index} 
            content={`Calling: ${message.metadata?.tool_name || 'Tool'}\nArguments: ${JSON.stringify(message.metadata?.tool_args || {}, null, 2)}`}
            toolName={message.metadata?.tool_name || 'Tool Call'}
          />
        );
        
      case 'tool_result':
      case 'tool':
        return (
          <ToolResult 
            key={index} 
            content={message.content} 
            toolName={message.metadata?.tool_name || message.toolName || 'Tool Result'}
          />
        );
        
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