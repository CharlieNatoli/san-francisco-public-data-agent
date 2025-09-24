import React from 'react';
import ReactMarkdown from 'react-markdown';

const AIMessage = ({ content, isFinal }) => {
  if (!content) return null;

  const className = isFinal ? "message-element ai-summary" : "message-element ai-message";

  return (
    <div className={className}>
      <div style={{ lineHeight: '1.6' }}>
        <ReactMarkdown>{content}</ReactMarkdown>
      </div>
    </div>
  );
};

export default AIMessage;