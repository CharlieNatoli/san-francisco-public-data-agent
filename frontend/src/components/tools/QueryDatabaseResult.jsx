import React from 'react';

const QueryDatabaseResult = ({ content, toolName }) => {
  // Parse the content to extract the actual data
  let displayContent = content;
  let resultCount = null;
  let isError = false;

  try {
    // Try to parse if it's JSON
    if (typeof content === 'string' && content.trim().startsWith('[')) {
      const parsed = JSON.parse(content);
      if (Array.isArray(parsed)) {
        resultCount = parsed.length;
        // Format as readable text
        if (parsed.length === 0) {
          displayContent = "No results found.";
        } else {
          // Display as formatted JSON for readability
          displayContent = JSON.stringify(parsed, null, 2);
        }
      }
    } else if (typeof content === 'string' && content.includes('error')) {
      isError = true;
    }
  } catch (error) {
    // If parsing fails, use content as is
    displayContent = content;
  }

  // Check if content indicates an error
  if (typeof content === 'string' && 
      (content.toLowerCase().includes('error') || 
       content.toLowerCase().includes('failed'))) {
    isError = true;
  }

  return (
    <div className="message-element tool-result">
      <div style={{ 
        fontWeight: 'bold', 
        marginBottom: '12px', 
        color: isError ? '#d73a49' : '#28a745',
        display: 'flex',
        alignItems: 'center',
        gap: '8px'
      }}>
        <span>{isError ? '❌' : '📊'}</span>
        {isError ? 'Query Error' : `Query Results${resultCount !== null ? ` (${resultCount} rows)` : ''}`}
      </div>
      
      <div style={{
        backgroundColor: isError ? '#fdf2f2' : '#f6f8fa',
        border: `1px solid ${isError ? '#f5c6cb' : '#e1e4e8'}`,
        borderRadius: '8px',
        padding: '16px',
        fontFamily: 'Monaco, Menlo, "Ubuntu Mono", monospace',
        fontSize: '13px',
        lineHeight: '1.4',
        overflow: 'auto',
        maxHeight: '400px',
        whiteSpace: 'pre-wrap',
        wordBreak: 'break-word'
      }}>
        {displayContent}
      </div>
    </div>
  );
};

export default QueryDatabaseResult;