import React from 'react';

const AIMessage = ({ content, isFinal }) => {
  // Simple regex-based sanitizer with an allowed-tags list
  const sanitizeHTML = (html) => {
    if (!html) return '';
    const allowed = '(?:b|strong|i|em|br|h3|p|ul|ol|li|table|thead|tbody|tr|th|td)';
    return html.replace(new RegExp(`<(?!\\/?${allowed}\\b)[^>]*>`, 'gi'), '');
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