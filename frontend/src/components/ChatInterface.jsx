import React, { useEffect, useRef } from 'react';
import { renderMessage } from '../utils/messageRenderer.jsx';
import QuestionInput from './QuestionInput';
import SFLoadingAnimation from './LoadingAnimation';
import CollapseExpandAllButton from './CollapseExpandAllButton';

const ChatInterface = ({ messages, isLoading, error, onQuestionSubmit }) => {
  const conversationEndRef = useRef(null);

  useEffect(() => {
    conversationEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  return (
    <div className="container">
      <CollapseExpandAllButton messages={messages} />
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
            <SFLoadingAnimation />  
        )}
        
        {error && (
          <div className="error-message">
            Error: {error}
          </div>
        )}
        
        <div ref={conversationEndRef} />
      </div>
      
      <QuestionInput 
        onSubmit={onQuestionSubmit}
        disabled={isLoading}
      />
    </div>
  );
};

export default React.memo(ChatInterface);