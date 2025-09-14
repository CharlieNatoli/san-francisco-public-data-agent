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
          console.log("=== RECEIVED EVENT ===");
          console.log("Event type:", event.type);
          console.log("Full event:", JSON.stringify(event, null, 2));
          
          // Track what we're receiving
          if (event.type === 'ai_message') {
            console.log("📝 AI MESSAGE RECEIVED");
            console.log("Has message field:", !!event.message);
            console.log("Message content:", event.message?.content?.substring(0, 100));
          } else if (event.type === 'tool_call') {
            console.log("🔧 TOOL CALL RECEIVED");
            console.log("Tool name:", event.tool_call?.name);
          } else if (event.type === 'tool_output') {
            console.log("📊 TOOL OUTPUT RECEIVED");
          }
          
          if (event.type === 'connection') {
            console.log("Connection established with thread_id:", event.thread_id);
            setThreadId(event.thread_id);
          } else if (event.type === 'ai_message') {
            console.log("AI Message event received");
            console.log("Has message field:", !!event.message);
            console.log("Has final_answer field:", !!event.final_answer);
            
            // Check if this is from the backend's actual structure
            if (event.message) {
              const messageContent = event.message.content || '';
              console.log("AI Message content length:", messageContent.length);
              console.log("AI Message content preview:", messageContent.substring(0, 100));
              
              // Check if this message contains the final answer
              if (event.final_answer) {
                console.log("✅ Adding as AI summary (final answer from field)");
                addMessage({
                  type: 'ai_summary',
                  content: event.final_answer,
                  timestamp: new Date().toISOString()
                });
              } else if (messageContent && messageContent.trim()) {
                console.log("✅ Adding as regular AI message with content:", messageContent.substring(0, 50));
                addMessage({
                  type: 'ai',
                  content: messageContent,
                  timestamp: new Date().toISOString()
                });
              } else {
                console.log("⚠️ AI message has no content, skipping");
              }
            } else if (event.content) {
              // Fallback for different format
              console.log("Using event.content directly:", event.content);
              addMessage({
                type: 'ai',
                content: event.content,
                timestamp: new Date().toISOString()
              });
            }
          } else if (event.type === 'tool_call') {
            console.log("Tool call event received");
            console.log("Tool call data:", event.tool_call);
            
            addMessage({
              type: 'tool',
              content: event.tool_call || event,
              toolName: event.tool_call?.name || event.tool_name || 'Unknown Tool',
              timestamp: new Date().toISOString()
            });
          } else if (event.type === 'tool_output') {
            console.log("Tool output event received");
            console.log("Tool output message:", event.message);
            
            addMessage({
              type: 'tool',
              content: event.message?.content || event.message || event,
              toolName: event.message?.name || 'Tool Output',
              timestamp: new Date().toISOString()
            });
          } else if (event.type === 'complete') {
            console.log("Stream complete");
            setIsLoading(false);
          } else {
            console.log("Unknown event type:", event.type);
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