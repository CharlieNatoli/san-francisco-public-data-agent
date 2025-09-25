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
            marginTop: '15%',
            padding: '0 20px'
          }}>
            <h1 style={{ 
              fontSize: '36px',
              fontWeight: '600',
              color: '#333',
              marginBottom: '8px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '12px'
            }}>
              <span>🌁</span>
              San Francisco Public Data Agent
            </h1>
            <p style={{ 
              fontSize: '16px',
              color: '#666',
              marginTop: '20px',
              marginBottom: '16px',
              lineHeight: '1.5'
            }}>
              Query and analyze public datasets from the City of San Francisco.
              <br />
              Powered by{' '}
              <a 
                href="https://data.sfgov.org/developers" 
                target="_blank" 
                rel="noopener noreferrer"
                style={{ 
                  color: '#1976d2',
                  textDecoration: 'none',
                  fontWeight: '500'
                }}
              >
                DataSF
              </a>
              , the city's open data portal.
            </p>
            <p style={{ 
              fontSize: '14px',
              color: '#999',
              marginTop: '40px'
            }}>
              Ask a question about San Francisco public data to get started
            </p>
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