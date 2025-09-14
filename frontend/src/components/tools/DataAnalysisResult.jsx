import React from 'react';

const DataAnalysisResult = ({ content, toolName }) => {
  // Parse the content to extract output and error
  let output = null;
  let error = null;
  let hasResult = false;

  try {
    const parsed = typeof content === 'string' ? JSON.parse(content) : content;
    if (parsed && typeof parsed === 'object') {
      output = parsed.output || parsed.result || null;
      error = parsed.error || null;
      hasResult = output !== null || error !== null;
    }
  } catch (parseError) {
    // If parsing fails, treat the entire content as output
    output = content;
    hasResult = true;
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
        <span>✅</span>
        Code Analysis Complete
      </div>

      {/* Error box */}
      {error && (
        <div style={{
          backgroundColor: '#ffeaea',
          border: '1px solid #ffcdd2',
          borderRadius: '8px',
          padding: '12px',
          marginBottom: hasResult && output ? '12px' : 0,
          display: 'flex',
          alignItems: 'flex-start',
          gap: '10px'
        }}>
          <div style={{
            color: '#d32f2f',
            fontSize: '16px',
            flexShrink: 0,
            marginTop: '2px'
          }}>
            ❌
          </div>
          <div>
            <div style={{
              fontWeight: '600',
              color: '#d32f2f',
              marginBottom: '6px',
              fontSize: '14px'
            }}>
              Error
            </div>
            <pre style={{
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-word',
              fontSize: '13px',
              lineHeight: '1.4',
              margin: 0,
              color: '#d32f2f',
              fontFamily: 'Monaco, Menlo, "Ubuntu Mono", monospace'
            }}>
              {error}
            </pre>
          </div>
        </div>
      )}

      {/* Output box */}
      {output && (
        <div style={{
          backgroundColor: '#f8f9fa',
          border: '1px solid #e9ecef',
          borderRadius: '8px',
          padding: '12px',
          display: 'flex',
          alignItems: 'flex-start',
          gap: '10px'
        }}>
          <div style={{
            color: '#495057',
            fontSize: '16px',
            flexShrink: 0,
            marginTop: '2px'
          }}>
            💻
          </div>
          <div style={{ flex: 1 }}>
            <div style={{
              fontWeight: '600',
              color: '#495057',
              marginBottom: '6px',
              fontSize: '14px'
            }}>
              Code Output
            </div>
            <pre style={{
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-word',
              fontSize: '13px',
              lineHeight: '1.4',
              margin: 0,
              color: '#495057',
              fontFamily: 'Monaco, Menlo, "Ubuntu Mono", monospace'
            }}>
              {typeof output === 'string' ? output : JSON.stringify(output, null, 2)}
            </pre>
          </div>
        </div>
      )}

      {/* No result message */}
      {!hasResult && (
        <div style={{
          padding: '16px',
          backgroundColor: '#f8f9fa',
          borderRadius: '8px',
          color: '#6c757d',
          textAlign: 'center',
          fontSize: '14px'
        }}>
          No output or errors to display
        </div>
      )}
    </div>
  );
};

export default DataAnalysisResult;