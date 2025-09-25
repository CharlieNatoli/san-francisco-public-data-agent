import React, { useState } from 'react';

const GenericToolResult = ({ content, toolName }) => {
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
      <div className="tool-title">
        Tool: {toolName || 'Unknown Tool'}
      </div>
      <div className="message-content--code">
        {needsExpansion && !isExpanded ? (
          <>
            {preview}...
            <button 
              onClick={() => setIsExpanded(true)}
              className="btn--expand"
              style={{ marginLeft: 'var(--spacing-sm)' }}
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
                className="btn--expand"
                style={{ display: 'block', marginTop: 'var(--spacing-sm)' }}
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

export default GenericToolResult;