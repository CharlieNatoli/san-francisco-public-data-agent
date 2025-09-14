import React from 'react';

const AIMessage = ({ content, isFinal }) => {
  // Function to sanitize HTML - only allow b, br, and i tags
  const sanitizeHTML = (html) => {
    if (!html) return '';
    
    // Remove all HTML tags except b, br, and i
    // This regex matches any HTML tag that isn't b, br, or i
    return html.replace(/<(?!\/?(?:b|br|i)\b)[^>]*>/gi, '');
  };

  const sanitizedContent = sanitizeHTML(content);

  if (isFinal) {
    return (
      <div className="message-element ai-summary">
        <div 
          dangerouslySetInnerHTML={{ __html: sanitizedContent }}
          style={{
            lineHeight: '1.6'
          }}
        />
      </div>
    );
  }

  return (
    <div className="message-element ai-message">
      <div 
        dangerouslySetInnerHTML={{ __html: sanitizedContent }}
        style={{
          lineHeight: '1.6'
        }}
      />
    </div>
  );
};

export default AIMessage;