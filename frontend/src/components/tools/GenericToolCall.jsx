import React, { useState } from 'react';

const GenericToolCall = ({ content, toolName }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  
  let displayContent;
  try {
    displayContent = typeof content === 'string' 
      ? JSON.stringify(JSON.parse(content), null, 2)
      : JSON.stringify(content, null, 2);
  } catch {
    displayContent = content;
  }

  const preview = displayContent.slice(0, 200);
  const needsExpansion = displayContent.length > 200;

  return (
    <div className="message-element tool-result">
      <div style={{ fontWeight: 'bold', marginBottom: '8px', color: '#666' }}>
        Calling Tool: {toolName || 'Unknown Tool'}
      </div>
      <div>
        {needsExpansion && !isExpanded ? (
          <>
            {preview}...
            <button 
              onClick={() => setIsExpanded(true)}
              style={{
                marginLeft: '8px',
                background: 'none',
                border: '1px solid #666',
                borderRadius: '4px',
                padding: '2px 8px',
                cursor: 'pointer',
                fontSize: '12px'
              }}
            >
              Show more
            </button>
          </>
        ) : (
          <>
            {displayContent}
            {needsExpansion && (
              <button 
                onClick={() => setIsExpanded(false)}
                style={{
                  display: 'block',
                  marginTop: '8px',
                  background: 'none',
                  border: '1px solid #666',
                  borderRadius: '4px',
                  padding: '2px 8px',
                  cursor: 'pointer',
                  fontSize: '12px'
                }}
              >
                Show less
              </button>
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default GenericToolCall;