import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const AIMessage = ({ content }) => {
  if (!content) return null;

  const className = "message-element ai-summary";

  return (
    <div className={className}>
      <div style={{ lineHeight: '1.6' }}>
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
      </div>
    </div>
  );
};

export default React.memo(AIMessage);