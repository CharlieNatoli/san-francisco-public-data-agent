import React, { useState, useEffect } from 'react';

const CollapsibleToolWrapper = ({ 
  title, 
  type = 'call', // 'call' or 'result'
  children 
}) => {
  const [isExpanded, setIsExpanded] = useState(false);

  useEffect(() => {
    const handleToggleAll = (event) => {
      setIsExpanded(event.detail.expand);
    };

    window.addEventListener('toggleAllCollapsible', handleToggleAll);
    return () => {
      window.removeEventListener('toggleAllCollapsible', handleToggleAll);
    };
  }, []);

  const handleToggle = () => {
    setIsExpanded(!isExpanded);
  };

  const handleAreaClick = (e) => {
    // Close if clicking anywhere that's not a button or interactive element
    if (!e.target.closest('button') && !e.target.closest('a') && !e.target.closest('input')) {
      if (isExpanded) {
        setIsExpanded(false);
      }
    }
  };

  const prefix = type === 'call' ? 'Tool call' : 'Tool result';
  const wrapperClass = `collapsible-tool-wrapper collapsible-tool-wrapper--${type}`;

  // Extract just the base title without preview details for expanded view
  const getBaseTitle = () => {
    if (type === 'call') {
      if (title.includes('Search Datasets')) return 'Search Datasets';
      if (title.includes('Download Dataset')) return 'Download Dataset';
      if (title.includes('Query Database')) return 'Query Database';
      return 'Tool Call';
    } else {
      if (title.includes('Found') && title.includes('dataset')) return 'Search Results';
      if (title.includes('Query Results')) return 'Query Results';
      if (title.includes('rows)')) {
        // Extract dataset name before row count
        const match = title.match(/^([^(]+)/);
        return match ? match[1].trim() : 'Download Results';
      }
      return 'Tool Result';
    }
  };

  return (
    <div className={wrapperClass}>
      {!isExpanded ? (
        <div 
          className="collapsible-tool-collapsed"
          onClick={handleToggle}
        >
          <span className="collapsible-tool-prefix">{prefix}:</span>
          <span className="collapsible-tool-title">{title}</span>
        </div>
      ) : (
        <div 
          className="collapsible-tool-expanded"
          onClick={handleAreaClick}
        >
          <div className="collapsible-tool-header">
            <span 
              className="collapsible-tool-toggle"
              onClick={handleToggle}
            >
              <span className="collapsible-tool-prefix">{prefix}:</span>
              <span className="collapsible-tool-title">{getBaseTitle()}</span>
            </span>
          </div>
          <div className="collapsible-tool-content">
            {children}
          </div>
        </div>
      )}
    </div>
  );
};

export default CollapsibleToolWrapper;