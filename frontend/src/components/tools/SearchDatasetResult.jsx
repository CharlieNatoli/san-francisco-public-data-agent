import React from 'react';

const SearchDatasetResult = ({ content, toolName }) => {
  // Parse the content to extract datasets
  let datasets = [];
  try {
    // Try to parse as JSON first
    const parsed = typeof content === 'string' ? JSON.parse(content) : content;
    if (parsed && parsed.datasets && Array.isArray(parsed.datasets)) {
      datasets = parsed.datasets;
    }
  } catch (error) {
    // If parsing fails, show fallback
    console.error('Failed to parse datasets:', error);
  }

  const handleDatasetClick = (landingPage) => {
    window.open(landingPage, '_blank', 'noopener,noreferrer');
  };

  return (
    <div className="message-element tool-result">
      <div style={{ fontWeight: 'bold', marginBottom: '12px', color: '#666' }}>
        Found {datasets.length} dataset{datasets.length !== 1 ? 's' : ''}
      </div>
      
      {datasets.length > 0 ? (
        <div style={{
          display: 'flex',
          flexDirection: 'column',
          gap: '8px'
        }}>
          {datasets.map((dataset, index) => (
            <button
              key={dataset.id || index}
              onClick={() => handleDatasetClick(dataset.landingPage)}
              style={{
                padding: '12px 16px',
                backgroundColor: '#fff',
                border: '2px solid #e9ecef',
                borderRadius: '8px',
                cursor: 'pointer',
                textAlign: 'left',
                fontSize: '14px',
                fontWeight: '500',
                color: '#495057',
                transition: 'all 0.2s ease',
                ':hover': {
                  backgroundColor: '#f8f9fa',
                  borderColor: '#007bff'
                }
              }}
              onMouseEnter={(e) => {
                e.target.style.backgroundColor = '#f8f9fa';
                e.target.style.borderColor = '#007bff';
              }}
              onMouseLeave={(e) => {
                e.target.style.backgroundColor = '#fff';
                e.target.style.borderColor = '#e9ecef';
              }}
            >
              {dataset.title}
              <div style={{
                fontSize: '12px',
                color: '#6c757d',
                marginTop: '4px'
              }}>
                ID: {dataset.id}
              </div>
            </button>
          ))}
        </div>
      ) : (
        <div style={{
          padding: '16px',
          backgroundColor: '#f8f9fa',
          borderRadius: '8px',
          color: '#6c757d',
          textAlign: 'center',
          fontSize: '14px'
        }}>
          No datasets found
        </div>
      )}
    </div>
  );
};

export default SearchDatasetResult;