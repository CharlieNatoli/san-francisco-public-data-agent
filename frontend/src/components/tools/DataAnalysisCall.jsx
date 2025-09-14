import React, { useEffect, useRef } from 'react';
import Prism from 'prismjs';
import 'prismjs/themes/prism.css';
import 'prismjs/components/prism-python';

const DataAnalysisCall = ({ content, toolName }) => {
  const codeRef = useRef(null);

  useEffect(() => {
    if (codeRef.current) {
      Prism.highlightElement(codeRef.current);
    }
  }, [content]);

  // Extract code from the content
  let code = content;
  try {
    // Try to extract Python code from the arguments
    const match = content.match(/Arguments:\s*{\s*"code":\s*"([^"]+)"/);
    if (match) {
      code = match[1].replace(/\\n/g, '\n').replace(/\\"/g, '"');
    } else {
      // Try to find code in JSON format
      const lines = content.split('\n');
      const argsLine = lines.find(line => line.includes('Arguments:'));
      if (argsLine) {
        const jsonStr = argsLine.replace('Arguments:', '').trim();
        const args = JSON.parse(jsonStr);
        code = args.code || content;
      }
    }
  } catch (error) {
    // Use raw content if parsing fails
    code = content;
  }

  return (
    <div className="message-element tool-result">
      <div style={{ 
        fontWeight: 'bold', 
        marginBottom: '12px', 
        color: '#666',
        display: 'flex',
        alignItems: 'center',
        gap: '8px'
      }}>
        <span>⚙️</span>
        Running Code Analysis
      </div>
      
      <div style={{
        backgroundColor: '#f8f8f8',
        border: '1px solid #e1e4e8',
        borderRadius: '8px',
        padding: '16px',
        fontFamily: 'Monaco, Menlo, "Ubuntu Mono", monospace',
        fontSize: '14px',
        lineHeight: '1.5',
        overflow: 'auto'
      }}>
        <pre style={{ margin: 0 }}>
          <code 
            ref={codeRef} 
            className="language-python"
            style={{
              background: 'transparent',
              padding: 0,
              fontSize: 'inherit',
              fontFamily: 'inherit'
            }}
          >
            {code}
          </code>
        </pre>
      </div>
    </div>
  );
};

export default DataAnalysisCall;