import React, { useEffect, useRef } from 'react';
import Prism from 'prismjs';
import 'prismjs/themes/prism.css';
import 'prismjs/components/prism-sql';

const QueryDatabaseCall = ({ content, toolName }) => {
  const codeRef = useRef(null);

  useEffect(() => {
    if (codeRef.current) {
      Prism.highlightElement(codeRef.current);
    }
  }, [content]);

  // Extract SQL query from the content
  let sqlQuery = content;
  try {
    // Try to extract SQL from the arguments
    const match = content.match(/Arguments:\s*{\s*"query":\s*"((?:[^"\\]|\\.)*)"/);
    if (match) {
      sqlQuery = match[1].replace(/\\n/g, '\n').replace(/\\"/g, '"');
    } else {
      // Try to find query in JSON format
      const lines = content.split('\n');
      const argsLine = lines.find(line => line.includes('Arguments:'));
      if (argsLine) {
        const jsonStr = argsLine.replace('Arguments:', '').trim();
        const args = JSON.parse(jsonStr);
        sqlQuery = args.query || content;
      }
    }
  } catch (error) {
    // Use raw content if parsing fails
    sqlQuery = content;
  }

  return (
    <div>
      <div className="sql-query-header">
        <span>🔍</span>
        SQL QUERY
      </div>
      
      <div className="sql-query-container">
        <pre style={{ margin: 0 }}>
          <code 
            ref={codeRef} 
            className="language-sql sql-query-code"
          >
            {sqlQuery}
          </code>
        </pre>
      </div>
    </div>
  );
};

export default QueryDatabaseCall;