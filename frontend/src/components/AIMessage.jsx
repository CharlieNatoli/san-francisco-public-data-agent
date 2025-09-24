import React from 'react';
import ReactMarkdown from 'react-markdown';

const AIMessage = ({ content }) => {
  if (!content) return null;

  const className = "message-element ai-summary";

  return (
    <div className={className}>
      <div style={{ lineHeight: '1.6' }}>
        <ReactMarkdown>{content}</ReactMarkdown>
      </div>
    </div>
  );
};

export default AIMessage;