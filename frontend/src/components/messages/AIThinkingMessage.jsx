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

  const getPreview = () => {
    if (!content) return '';
    
    // Clean up the content first
    const cleanContent = content.trim();
    if (!cleanContent) return '';
    
    // Get first line and remove any markdown formatting
    const firstLine = cleanContent.split('\n')[0].replace(/[#*`]/g, '').trim();
    if (!firstLine) return '';
    
    // Try to get first sentence, but ensure it's meaningful
    const sentences = firstLine.split('.');
    const firstSentence = sentences[0].trim();
    
    // Use first sentence if it's reasonable length, otherwise truncate first line
    if (firstSentence.length > 10 && firstSentence.length <= 100) {
      return firstSentence + (sentences.length > 1 ? '...' : '');
    } else {
      // Fallback to truncated first line
      const truncated = firstLine.substring(0, 80).trim();
      return truncated + (firstLine.length > 80 ? '...' : '');
    }
  };

  return (
    <div className="ai-thinking-container">
      {!isExpanded ? (
        <div className="ai-thinking-collapsed" onClick={toggleExpanded}>
          <span style={{ fontWeight: '600', marginRight: '8px' }}>AI thinking</span>
          <span style={{ color: '#64748b', fontWeight: '400' }}>{getPreview()}</span>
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