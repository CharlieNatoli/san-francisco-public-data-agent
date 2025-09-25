import React, { useEffect, useRef } from 'react';
import { renderMessage } from '../utils/messageRenderer.jsx';
import QuestionInput from './QuestionInput';
import SFLoadingAnimation from './LoadingAnimation';
import CollapseExpandAllButton from './CollapseExpandAllButton';
import RateLimitError from './shared/RateLimitError';
import './ChatInterface.css';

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
          <div className="welcome-container">
            <h1 className="welcome-title">
              <span>🌁</span>
              San Francisco Public Data Agent
            </h1>
            <p className="welcome-description">
              Query and analyze public datasets from the City of San Francisco.
              <br />
              Powered by{' '}
              <a 
                href="https://data.sfgov.org/developers" 
                target="_blank" 
                rel="noopener noreferrer"
                className="datasf-link"
              >
                DataSF
              </a>
              , the city's open data portal.
            </p>
            <p className="welcome-hint">
              Ask a question about San Francisco public data to get started
            </p>
          </div>
        )}
        
        {messages.map((message, index) => renderMessage(message, index))}
        
        {isLoading && ( 
            <SFLoadingAnimation />  
        )}
        
        {error && (
          error.isRateLimit ? (
            <RateLimitError rateLimitData={error.rateLimitData} />
          ) : (
            <div className="error-message">
              Error: {error.message || error}
            </div>
          )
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