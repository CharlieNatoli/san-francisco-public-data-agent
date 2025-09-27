import React, { useEffect, useRef, useState } from 'react';
import { renderMessage } from '../utils/messageRenderer.jsx';
import QuestionInput from './QuestionInput';
import SFLoadingAnimation from './LoadingAnimation';
import ChatHeader from './ChatHeader';
import RateLimitError from './shared/RateLimitError';
import './ChatInterface.css';

const ChatInterface = ({ messages, isLoading, error, onQuestionSubmit }) => {
  const conversationEndRef = useRef(null);
  const [selectedQuestion, setSelectedQuestion] = useState('');

  useEffect(() => {
    conversationEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  return (
    <>
      {messages.length > 0 && <ChatHeader messages={messages} />}
      <div className={`container ${messages.length > 0 ? 'container--with-header' : ''}`}>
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
            <div className="sample-questions">
              <p className="sample-questions-title">Sample Questions</p>
              <button 
                className="sample-question-btn"
                onClick={() => setSelectedQuestion('Show me trends in the number of building permits issued in San Francisco over the past 20 years.')}
              >
                Show me trends in the number of building permits issued in San Francisco over the past 20 years.
              </button>
              <button 
                className="sample-question-btn"
                onClick={() => setSelectedQuestion('What are the most common 311 service requests in the city?')}
              >
                What are the most common 311 service requests in the city?
              </button>
              <button 
                className="sample-question-btn"
                onClick={() => setSelectedQuestion('What are the most highly visited parks in SF?')}
              >
                What are the most highly visited parks in SF?
              </button>
            </div>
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
        selectedQuestion={selectedQuestion}
        setSelectedQuestion={setSelectedQuestion}
      />
      </div>
    </>
  );
};

export default React.memo(ChatInterface);