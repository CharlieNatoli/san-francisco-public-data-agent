import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';

const AIThinkingMessage = ({ content }) => {
  const [isExpanded, setIsExpanded] = useState(false);

  useEffect(() => {
    const handleToggleAll = (event) => {
      setIsExpanded(event.detail.expand);
    };

    window.addEventListener('toggleAllCollapsible', handleToggleAll);
    return () => {
      window.removeEventListener('toggleAllCollapsible', handleToggleAll);
    };
  }, []);

  if (!content) return null;

  const toggleExpanded = () => {
    setIsExpanded(!isExpanded);
  };

  const handleContentClick = (e) => {
    // Close when clicking anywhere in the expanded content area
    if (isExpanded) {
      setIsExpanded(false);
    }
  };

  return (
    <div className="ai-thinking-container">
      {!isExpanded ? (
        <div className="ai-thinking-collapsed" onClick={toggleExpanded}>
          AI thinking
        </div>
      ) : (
        <div className="ai-thinking-expanded" onClick={handleContentClick}>
          <div className="ai-thinking-header">
            <span className="ai-thinking-toggle" onClick={(e) => { e.stopPropagation(); toggleExpanded(); }}>
              AI thinking
            </span>
          </div>
          <div className="ai-thinking-content">
            <ReactMarkdown>{content}</ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
};

export default React.memo(AIThinkingMessage);