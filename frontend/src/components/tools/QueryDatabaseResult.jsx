import React from 'react';
import TableResultView from '../shared/TableResultView';

const QueryDatabaseResult = ({ content, toolName }) => {
  // Check if content has toolDisplayQuery (new format from updated tool)
  let toolDisplayQuery = null;
  let isError = false;
  let displayContent = content;
  let resultCount = null;

  try {
    // Try to parse content as JSON to look for new format
    if (typeof content === 'string') {
      if (content.trim().startsWith('{')) {
        const parsed = JSON.parse(content);
        if (parsed.toolDisplayQuery) {
          toolDisplayQuery = parsed.toolDisplayQuery;
          resultCount = parsed.row_count;
          // If we have toolDisplayQuery, use TableResultView
          if (toolDisplayQuery) {
            return (
              <TableResultView 
                toolDisplayQuery={toolDisplayQuery}
                title={`Query Results${resultCount !== null ? ` (${resultCount} rows)` : ''}`}
                icon="📊"
              />
            );
          }
        }
      }
      
      // Check for error conditions
      if (content.toLowerCase().includes('error') || 
          content.toLowerCase().includes('failed')) {
        isError = true;
      }
      
      // Try to parse if it's a JSON array (old format)
      if (content.trim().startsWith('[')) {
        const parsed = JSON.parse(content);
        if (Array.isArray(parsed)) {
          resultCount = parsed.length;
          if (parsed.length === 0) {
            displayContent = "No results found.";
          } else {
            displayContent = JSON.stringify(parsed, null, 2);
          }
        }
      }
    }
  } catch (error) {
    // If parsing fails, use content as is
    displayContent = content;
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