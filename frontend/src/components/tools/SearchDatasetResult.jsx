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
      <div className="message-header message-header--neutral">
        Found {datasets.length} dataset{datasets.length !== 1 ? 's' : ''}
      </div>
      
      {datasets.length > 0 ? (
        <div className="dataset-list">
          {datasets.map((dataset, index) => (
            <button
              key={dataset.id || index}
              onClick={() => handleDatasetClick(dataset.landingPage)}
              className="dataset-item"
            >
              {dataset.title}
              <div className="dataset-item__id">
                ID: {dataset.id}
              </div>
            </button>
          ))}
        </div>
      ) : (
        <div className="state-container">
          No datasets found
        </div>
      )}
    </div>
  );
};

export default SearchDatasetResult;